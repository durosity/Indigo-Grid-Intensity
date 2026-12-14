#! /usr/bin/env python
# -*- coding: utf-8 -*-
# Grid Intensity Plugin
# Author: Durosity

import indigo
import requests
from datetime import datetime, timedelta, timezone
import time
from urllib.parse import quote

# API Configuration
CARBON_API_BASE          = "https://api.carbonintensity.org.uk"
ELEXON_API_BASE          = "https://data.elexon.co.uk/bmrs/api/v1"
INTENSITY_ENDPOINT       = "/intensity"
REGIONAL_ENDPOINT        = "/regional/postcode"
GENERATION_ENDPOINT      = "/generation"

# Elexon Endpoints
ELEXON_GENERATION        = "/generation/outturn/summary"
ELEXON_DEMAND            = "/demand/outturn/stream"
ELEXON_PRICING           = "/balancing/settlement/system-prices/all"
ELEXON_INTERCONNECTOR    = "/interconnector/physical/all"

# Intensity Index Thresholds
INTENSITY_THRESHOLDS = {
    "very low":  (0, 100),
    "low":       (101, 150),
    "moderate":  (151, 200),
    "high":      (201, 250),
    "very high": (251, 999999)
}

def log(message, level="INFO"):
    """Custom logging function with timestamp"""
    indigo.server.log(f"[{datetime.now().strftime('%H:%M:%S')}] {message}", level=level)

class Plugin(indigo.PluginBase):
    
    def __init__(self, plugin_id, plugin_display_name, plugin_version, plugin_prefs):
        super(Plugin, self).__init__(plugin_id, plugin_display_name, plugin_version, plugin_prefs)
        self.update_frequency = 900  # Default 15 minutes
        self.devices          = {}
        
    def startup(self):
        log("Grid Intensity plugin starting up")
        log("Grid Intensity has been replaced by UK Power Grid, which fixes regional intensity, the "
            "48-hour forecast and Elexon data, and adds power cut alerts. Get it from "
            "https://github.com/durosity/Indigo-UKPowerGrid", level="WARNING")
        self.update_frequency = int(self.pluginPrefs.get("updateFrequency", 900))
        
    def shutdown(self):
        log("Grid Intensity plugin shutting down")
        
    def deviceStartComm(self, dev):
        log(f"Starting device: {dev.name}")
        self.devices[dev.id] = dev
        
        # Initialize device states
        dev.updateStateOnServer("currentIntensity", value=0)
        dev.updateStateOnServer("currentIntensityIndex", value="unknown")
        dev.updateStateOnServer("lastUpdate", value="Never")
        dev.updateStateOnServer("elexonEnabled", value=False)
        
        # Perform initial update
        self.update_device(dev)
        
    def deviceStopComm(self, dev):
        log(f"Stopping device: {dev.name}")
        if dev.id in self.devices:
            del self.devices[dev.id]
            
    def runConcurrentThread(self):
        try:
            while True:
                for dev_id, dev in list(self.devices.items()):
                    if dev.enabled:
                        update_freq = int(dev.pluginProps.get("updateFrequency", 900))
                        last_update = dev.states.get("lastUpdate", "Never")
                        
                        if last_update == "Never":
                            self.update_device(dev)
                        else:
                            try:
                                last_time = datetime.strptime(last_update, "%Y-%m-%d %H:%M:%S")
                                if (datetime.now() - last_time).total_seconds() >= update_freq:
                                    self.update_device(dev)
                            except Exception as e:
                                log(f"Error parsing last update time: {str(e)}", level="ERROR")
                                self.update_device(dev)
                                
                self.sleep(60)  # Check every minute
                
        except self.StopThread:
            pass
            
    def update_device(self, dev):
        """Update device states with current grid intensity data"""
        try:
            postcode          = str(dev.pluginProps.get("postcode", "")).strip()
            enable_forecast   = dev.pluginProps.get("enableForecast", True)
            enable_generation = dev.pluginProps.get("enableGeneration", True)
            enable_elexon     = dev.pluginProps.get("enableElexon", True)
            
            dev.updateStateOnServer("elexonEnabled", value=enable_elexon)
            
            # Regional data needs a postcode; with none set, use national data.
            # If a postcode is set but the regional lookup fails, fall back to national.
            regional_data = self.get_regional_intensity(postcode) if postcode else None
            if not regional_data:
                if postcode:
                    log("Regional data unavailable, using national data", level="WARNING")
                regional_data = self.get_national_intensity()
                
            if regional_data:
                self.update_intensity_states(dev, regional_data)
                
            # Get generation mix if enabled
            if enable_generation:
                generation_data = self.get_generation_mix()
                if generation_data:
                    self.update_generation_states(dev, generation_data)
                    
            # Get forecast data if enabled
            if enable_forecast:
                forecast_data = self.get_forecast_data(postcode) if postcode else None
                if not forecast_data:
                    forecast_data = self.get_national_forecast()
                if forecast_data:
                    self.update_forecast_states(dev, forecast_data)
                    
            # Get Elexon data if enabled
            if enable_elexon:
                self.update_elexon_data(dev)
                    
            # Update last update time
            dev.updateStateOnServer("lastUpdate", value=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            
            # Check triggers
            self.check_triggers(dev)
            
        except Exception as e:
            log(f"Error updating device {dev.name}: {str(e)}", level="ERROR")
            
    def get_regional_intensity(self, postcode):
        """Fetch regional intensity data from API"""
        try:
            # URL encode the postcode to handle spaces properly
            encoded_postcode = quote(str(postcode).strip())
            url              = f"{CARBON_API_BASE}{REGIONAL_ENDPOINT}/{encoded_postcode}"
            
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "data" in data and len(data["data"]) > 0:
                    return data["data"][0]
            else:
                log(f"Regional API returned status code: {response.status_code}", level="WARNING")
                
        except Exception as e:
            log(f"Error fetching regional intensity: {str(e)}", level="WARNING")
            
        return None
        
    def get_national_intensity(self):
        """Fetch national intensity data from API as fallback"""
        try:
            url      = f"{CARBON_API_BASE}{INTENSITY_ENDPOINT}"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "data" in data and len(data["data"]) > 0:
                    # Reformat to match regional structure
                    national_data = {
                        "shortname": "National",
                        "data": data["data"]
                    }
                    return national_data
            else:
                log(f"National API returned status code: {response.status_code}", level="WARNING")
                
        except Exception as e:
            log(f"Error fetching national intensity: {str(e)}", level="ERROR")
            
        return None
        
    def get_generation_mix(self):
        """Fetch current generation mix from API"""
        try:
            url      = f"{CARBON_API_BASE}{GENERATION_ENDPOINT}"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "data" in data:
                    return data["data"]
            else:
                log(f"Generation API returned status code: {response.status_code}", level="WARNING")
                
        except Exception as e:
            log(f"Error fetching generation mix: {str(e)}", level="ERROR")
            
        return None
        
    def get_forecast_data(self, postcode):
        """Fetch forecast data from API"""
        try:
            # URL encode the postcode to handle spaces properly
            encoded_postcode = quote(str(postcode).strip())
            url              = f"{CARBON_API_BASE}{REGIONAL_ENDPOINT}/{encoded_postcode}"
            response         = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "data" in data and len(data["data"]) > 0:
                    return data["data"][0].get("data", [])
            else:
                log(f"Regional forecast API returned status code: {response.status_code}", level="WARNING")
                
        except Exception as e:
            log(f"Error fetching regional forecast data: {str(e)}", level="WARNING")
            
        return None
        
    def get_national_forecast(self):
        """Fetch national forecast data as fallback"""
        try:
            url      = f"{CARBON_API_BASE}{INTENSITY_ENDPOINT}"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "data" in data:
                    return data["data"]
            else:
                log(f"National forecast API returned status code: {response.status_code}", level="WARNING")
                
        except Exception as e:
            log(f"Error fetching national forecast: {str(e)}", level="ERROR")
            
        return None
        
    def update_intensity_states(self, dev, data):
        """Update device states with intensity data"""
        try:
            region_data = data.get("data", [{}])[0]
            intensity   = str(region_data.get("intensity", {}).get("actual", 0))
            index       = str(region_data.get("intensity", {}).get("index", "unknown"))
            region      = str(data.get("shortname", "Unknown"))
            
            dev.updateStateOnServer("currentIntensity", value=intensity)
            dev.updateStateOnServer("currentIntensityIndex", value=index)
            dev.updateStateOnServer("currentRegion", value=region)
            
        except Exception as e:
            log(f"Error updating intensity states: {str(e)}", level="ERROR")
            
    def update_generation_states(self, dev, data):
        """Update device states with generation mix data"""
        try:
            generation_mix = data.get("generationmix", [])
            
            solar      = 0.0
            wind       = 0.0
            hydro      = 0.0
            gas        = 0.0
            coal       = 0.0
            
            for fuel in generation_mix:
                fuel_type = str(fuel.get("fuel", "")).lower()
                perc      = float(fuel.get("perc", 0))
                perc_str  = str(round(perc, 1))
                
                if fuel_type == "biomass":
                    dev.updateStateOnServer("currentBiomass", value=perc_str)
                elif fuel_type == "coal":
                    dev.updateStateOnServer("currentCoal", value=perc_str)
                    coal = perc
                elif fuel_type == "imports":
                    dev.updateStateOnServer("currentImports", value=perc_str)
                elif fuel_type == "gas":
                    dev.updateStateOnServer("currentGas", value=perc_str)
                    gas = perc
                elif fuel_type == "nuclear":
                    dev.updateStateOnServer("currentNuclear", value=perc_str)
                elif fuel_type == "other":
                    dev.updateStateOnServer("currentOther", value=perc_str)
                elif fuel_type == "hydro":
                    dev.updateStateOnServer("currentHydro", value=perc_str)
                    hydro = perc
                elif fuel_type == "solar":
                    dev.updateStateOnServer("currentSolar", value=perc_str)
                    solar = perc
                elif fuel_type == "wind":
                    dev.updateStateOnServer("currentWind", value=perc_str)
                    wind = perc
                    
            # Calculate totals
            renewables = solar + wind + hydro
            fossil     = gas + coal
            
            dev.updateStateOnServer("currentRenewables", value=str(round(renewables, 1)))
            dev.updateStateOnServer("currentFossil", value=str(round(fossil, 1)))
            
        except Exception as e:
            log(f"Error updating generation states: {str(e)}", level="ERROR")
            
    def update_forecast_states(self, dev, forecast_data):
        """Update device states with forecast data"""
        try:
            if not forecast_data or len(forecast_data) == 0:
                return
                
            # Find next low intensity period
            now                = datetime.now(timezone.utc)
            next_low_period    = None
            low_threshold      = 100  # Default threshold for "low"
            intensity_values   = []
            
            for period in forecast_data:
                from_str = str(period.get("from", ""))
                if not from_str:
                    continue
                    
                # Parse ISO format datetime with timezone
                period_from = datetime.fromisoformat(from_str.replace("Z", "+00:00"))
                intensity   = int(period.get("intensity", {}).get("forecast", 999))
                
                # Collect intensities for averaging
                if period_from <= now + timedelta(hours=24):
                    intensity_values.append(intensity)
                
                if period_from > now and intensity < low_threshold and not next_low_period:
                    next_low_period = period_from.strftime("%Y-%m-%d %H:%M")
                    
            if next_low_period:
                dev.updateStateOnServer("forecastNextLowIntensity", value=str(next_low_period))
            else:
                dev.updateStateOnServer("forecastNextLowIntensity", value="None in next 48h")
                
            # Calculate 24h average intensity
            if intensity_values:
                avg_intensity = sum(intensity_values) / len(intensity_values)
                dev.updateStateOnServer("today24hAvgIntensity", value=str(round(avg_intensity, 1)))
                
            # Store full forecast as JSON string
            forecast_json = str(forecast_data)
            dev.updateStateOnServer("forecastData", value=forecast_json[:255])  # Truncate if needed
            
        except Exception as e:
            log(f"Error updating forecast states: {str(e)}", level="ERROR")
            
    def update_elexon_data(self, dev):
        """Update device states with Elexon data"""
        try:
            # Get current settlement period
            now             = datetime.now(timezone.utc)
            settlement_date = now.strftime("%Y-%m-%d")
            settlement_period = ((now.hour * 60 + now.minute) // 30) + 1
            
            headers = {
                "Accept": "application/json"
            }
            
            # Get demand data
            demand_url = f"{ELEXON_API_BASE}{ELEXON_DEMAND}?settlementDate={settlement_date}&settlementPeriod={settlement_period}"
            try:
                response = requests.get(demand_url, headers=headers, timeout=10)
                if response.status_code == 200:
                    demand_data = response.json()
                    self.update_demand_states(dev, demand_data)
            except Exception as e:
                log(f"Error fetching Elexon demand: {str(e)}", level="WARNING")
                
            # Get pricing data
            pricing_url = f"{ELEXON_API_BASE}{ELEXON_PRICING}?settlementDate={settlement_date}&settlementPeriod={settlement_period}"
            try:
                response = requests.get(pricing_url, headers=headers, timeout=10)
                if response.status_code == 200:
                    pricing_data = response.json()
                    self.update_pricing_states(dev, pricing_data)
            except Exception as e:
                log(f"Error fetching Elexon pricing: {str(e)}", level="WARNING")
                
            # Get interconnector data
            interconnector_url = f"{ELEXON_API_BASE}{ELEXON_INTERCONNECTOR}?settlementDate={settlement_date}&settlementPeriod={settlement_period}"
            try:
                response = requests.get(interconnector_url, headers=headers, timeout=10)
                if response.status_code == 200:
                    interconnector_data = response.json()
                    self.update_interconnector_states(dev, interconnector_data)
            except Exception as e:
                log(f"Error fetching Elexon interconnectors: {str(e)}", level="WARNING")
                
        except Exception as e:
            log(f"Error updating Elexon data: {str(e)}", level="ERROR")
            
    def update_demand_states(self, dev, data):
        """Update device states with demand data"""
        try:
            if "data" in data and len(data["data"]) > 0:
                latest      = data["data"][0]
                demand_mw   = float(latest.get("nationalDemand", 0))
                demand_gw   = demand_mw / 1000.0
                
                dev.updateStateOnServer("currentDemand", value=str(round(demand_gw, 2)))
                
        except Exception as e:
            log(f"Error updating demand states: {str(e)}", level="ERROR")
            
    def update_pricing_states(self, dev, data):
        """Update device states with pricing data"""
        try:
            if "data" in data and len(data["data"]) > 0:
                latest = data["data"][0]
                price  = float(latest.get("imbalancePriceAmountGBP", 0))
                
                dev.updateStateOnServer("currentPrice", value=str(round(price, 2)))
                
        except Exception as e:
            log(f"Error updating pricing states: {str(e)}", level="ERROR")
            
    def update_interconnector_states(self, dev, data):
        """Update device states with interconnector data"""
        try:
            if "data" not in data:
                return
                
            total_transfers = 0.0
            
            for item in data["data"]:
                interconnector = str(item.get("interconnectorName", "")).lower()
                flow_mw        = float(item.get("flow", 0))
                flow_gw        = flow_mw / 1000.0
                
                total_transfers += flow_gw
                
                if "belgium" in interconnector or "nemo" in interconnector:
                    dev.updateStateOnServer("currentBelgium", value=str(round(flow_gw, 2)))
                elif "denmark" in interconnector or "viking" in interconnector:
                    dev.updateStateOnServer("currentDenmark", value=str(round(flow_gw, 2)))
                elif "france" in interconnector or "ifa" in interconnector or "elec" in interconnector:
                    dev.updateStateOnServer("currentFrance", value=str(round(flow_gw, 2)))
                elif "ireland" in interconnector or "moyle" in interconnector or "ewic" in interconnector:
                    dev.updateStateOnServer("currentIreland", value=str(round(flow_gw, 2)))
                elif "netherlands" in interconnector or "britned" in interconnector:
                    dev.updateStateOnServer("currentNetherlands", value=str(round(flow_gw, 2)))
                elif "norway" in interconnector or "nsl" in interconnector or "north sea" in interconnector:
                    dev.updateStateOnServer("currentNorway", value=str(round(flow_gw, 2)))
                    
            dev.updateStateOnServer("currentTransfers", value=str(round(total_transfers, 2)))
            
        except Exception as e:
            log(f"Error updating interconnector states: {str(e)}", level="ERROR")
            
    def check_triggers(self, dev):
        """Check if any triggers should fire"""
        try:
            intensity  = float(dev.states.get("currentIntensity", 0))
            index      = str(dev.states.get("currentIntensityIndex", "unknown"))
            price      = float(dev.states.get("currentPrice", 0))
            renewables = float(dev.states.get("currentRenewables", 0))
            
            # Check all active triggers
            for trigger in indigo.triggers.iter("self"):
                if not trigger.enabled:
                    continue
                    
                if trigger.pluginTypeId == "intensityBelowThreshold":
                    if str(trigger.pluginProps.get("deviceId", "")) == str(dev.id):
                        threshold = float(trigger.pluginProps.get("threshold", 100))
                        if intensity < threshold:
                            indigo.trigger.execute(trigger)
                            
                elif trigger.pluginTypeId == "intensityAboveThreshold":
                    if str(trigger.pluginProps.get("deviceId", "")) == str(dev.id):
                        threshold = float(trigger.pluginProps.get("threshold", 200))
                        if intensity > threshold:
                            indigo.trigger.execute(trigger)
                            
                elif trigger.pluginTypeId == "intensityIndexChanged":
                    if str(trigger.pluginProps.get("deviceId", "")) == str(dev.id):
                        target_index = str(trigger.pluginProps.get("targetIndex", "any"))
                        if target_index == "any" or target_index == index:
                            indigo.trigger.execute(trigger)
                            
                elif trigger.pluginTypeId == "priceBelowThreshold":
                    if str(trigger.pluginProps.get("deviceId", "")) == str(dev.id):
                        threshold = float(trigger.pluginProps.get("threshold", 50))
                        if price > 0 and price < threshold:
                            indigo.trigger.execute(trigger)
                            
                elif trigger.pluginTypeId == "renewablesAboveThreshold":
                    if str(trigger.pluginProps.get("deviceId", "")) == str(dev.id):
                        threshold = float(trigger.pluginProps.get("threshold", 50))
                        if renewables > threshold:
                            indigo.trigger.execute(trigger)
                            
        except Exception as e:
            log(f"Error checking triggers: {str(e)}", level="ERROR")
            
    # Action callbacks
    def forceUpdate(self, action):
        """Force update a specific device"""
        try:
            device_id = int(action.props.get("deviceId", 0))
            if device_id in self.devices:
                dev = self.devices[device_id]
                log(f"Forcing update for device: {dev.name}")
                self.update_device(dev)
            else:
                log(f"Device ID {device_id} not found", level="ERROR")
                
        except Exception as e:
            log(f"Error in forceUpdate action: {str(e)}", level="ERROR")
            
    def getForecast(self, action):
        """Get forecast data and store in variable"""
        try:
            device_id   = int(action.props.get("deviceId", 0))
            hours_ahead = int(action.props.get("hoursAhead", 24))
            variable_id = int(action.props.get("variableId", 0))
            
            if device_id not in self.devices:
                log(f"Device ID {device_id} not found", level="ERROR")
                return
                
            dev      = self.devices[device_id]
            postcode = str(dev.pluginProps.get("postcode", "")).strip()
            
            forecast_data = self.get_forecast_data(postcode) if postcode else None
            if not forecast_data:
                forecast_data = self.get_national_forecast()
            if forecast_data:
                # Filter to requested hours
                now        = datetime.now(timezone.utc)
                end_time   = now + timedelta(hours=hours_ahead)
                filtered   = []
                
                for period in forecast_data:
                    from_str = str(period.get("from", ""))
                    if not from_str:
                        continue
                    period_from = datetime.fromisoformat(from_str.replace("Z", "+00:00"))
                    if now <= period_from <= end_time:
                        filtered.append({
                            "time":      period_from.strftime("%Y-%m-%d %H:%M"),
                            "intensity": str(period.get("intensity", {}).get("forecast", 0))
                        })
                        
                # Store in variable
                if variable_id > 0:
                    var   = indigo.variables[variable_id]
                    value = str(filtered)
                    indigo.variable.updateValue(var, value=value)
                    log(f"Stored forecast in variable: {var.name}")
                    
        except Exception as e:
            log(f"Error in getForecast action: {str(e)}", level="ERROR")
            
    # UI callbacks
    def getDeviceList(self, filter="", valuesDict=None, typeId="", targetId=0):
        """Return list of plugin devices for UI menus"""
        return [(str(dev.id), dev.name) for dev in indigo.devices.iter("self")]
