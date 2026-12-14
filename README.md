# Grid Intensity - Indigo plugin

> **This plugin has been replaced by [UK Gas & Power Grid](https://github.com/durosity/Indigo-UKGasPowerGrid).** UK Power Grid includes the same Grid Intensity Monitor device with identical state names. It fixes regional intensity (which always showed 0 here), the 48-hour forecast and the Elexon price, demand and interconnector data (which never populated), and adds power cut alerts. Grid Intensity won't receive further updates.

Brings live GB electricity grid data into [Indigo](https://www.indigodomo.com): regional carbon intensity, the generation mix, forecasts, and Elexon price, demand and interconnector data. Use it to run appliances, EV charging or heating when the grid is cleanest or cheapest.

Data comes from two free public APIs, neither of which needs an API key:

- [Carbon Intensity API](https://carbonintensity.org.uk) (National Grid ESO): regional and national intensity, generation mix and 48-hour forecast
- [Elexon Insights (BMRS)](https://bmrs.elexon.co.uk): system price, demand, generation and interconnector flows

## What you get

One device type, **Grid Intensity Monitor**, with these states:

| Group | States |
| --- | --- |
| Intensity | `currentIntensity` (gCO2/kWh), `currentIntensityIndex` (very low to very high), `currentRegion` |
| Generation mix (%) | `currentBiomass`, `currentCoal`, `currentImports`, `currentGas`, `currentNuclear`, `currentOther`, `currentHydro`, `currentSolar`, `currentWind`, `currentRenewables` (solar + wind + hydro), `currentFossil` (gas + coal) |
| Elexon | `currentPrice` (£/MWh), `currentDemand`, `currentGeneration`, `currentTransfers` (GW) |
| Interconnectors (GW) | `currentBelgium`, `currentDenmark`, `currentFrance`, `currentIreland`, `currentNetherlands`, `currentNorway`, `currentPumpedStorage`, `currentBatteryStorage` |
| Forecast | `forecastNextLowIntensity`, `forecastData` |
| Daily averages | `today24hAvgIntensity`, `today24hAvgPrice`, `today24hAvgDemand` |
| Status | `lastUpdate`, `elexonEnabled` |

### Triggers

- Intensity below a threshold (gCO2/kWh)
- Intensity above a threshold (gCO2/kWh)
- Intensity index is or changes to a given level (or any)
- Price below a threshold (£/MWh)
- Renewables above a threshold (%)

### Actions

- **Force Update**: refresh a device now
- **Get Forecast**: write the forecast for the next N hours into an Indigo variable

## Requirements

- Indigo 2022.1 or later (Server API 3.0, Python 3)
- Internet access to `api.carbonintensity.org.uk` and `data.elexon.co.uk`
- Optionally, a GB postcode for regional data (the Carbon Intensity API covers England, Scotland and Wales)

## Install

1. Download `GridIntensity.indigoPlugin.zip` from the [latest release](../../releases/latest) and unzip it
2. Double-click `GridIntensity.indigoPlugin` to install it. Indigo installs `requests` from `requirements.txt` on first start
3. Create a **Grid Intensity Monitor** device and, for regional data, enter your outward postcode

## Device settings

| Setting | Notes |
| --- | --- |
| Postcode | Outward code only, e.g. `SW1` or `M1`, not the full postcode. Blank by default; leave it blank to use national data |
| Update frequency | 5, 10, 15, 30 or 60 minutes (default 15). Intensity data changes every 30 minutes |
| Enable forecast data | Fetch the 48-hour forecast |
| Enable generation mix | Fetch the fuel breakdown |
| Enable Elexon data | Fetch price, demand, generation and interconnector data |

## Intensity index bands

| Index | gCO2/kWh |
| --- | --- |
| Very low | 0-100 |
| Low | 101-150 |
| Moderate | 151-200 |
| High | 201-250 |
| Very high | 251+ |

## Notes

Triggers are checked after every update and fire whenever their condition is true, so a threshold trigger can fire on each update while the condition holds. Pair them with a condition or a variable if you only want one run per period.

## Licence

MIT. See [LICENSE](LICENSE).
