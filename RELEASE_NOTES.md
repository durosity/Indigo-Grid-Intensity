## Grid Intensity 1.00.0

First public release. Grid Intensity brings live GB grid data into Indigo so you can run things when electricity is cleanest or cheapest. No API keys are needed.

### Features

- **Carbon intensity** for your region (from your postcode's outward code), with the national figure as a fallback, plus a very low to very high index
- **Generation mix**: biomass, coal, imports, gas, nuclear, hydro, solar, wind and other, with `currentRenewables` and `currentFossil` totals
- **Forecast**: 48 hours ahead, including the next low-intensity period
- **Elexon data**: system price (£/MWh), demand, generation, net transfers, each interconnector (Belgium, Denmark, France, Ireland, Netherlands, Norway) and pumped/battery storage
- **24-hour averages** for intensity, price and demand
- **Triggers**: intensity below/above, index change, price below, renewables above
- **Actions**: Force Update, and Get Forecast into a variable

### Requirements

- Indigo 2022.1 or later (Server API 3.0, Python 3)
- A GB postcode

### Install

1. Download `GridIntensity.indigoPlugin.zip` below and unzip it
2. Double-click `GridIntensity.indigoPlugin` to install it in Indigo
3. Create a Grid Intensity Monitor device and enter your outward postcode

### Known limitations

- Threshold triggers fire on every update while their condition is true, not only when it first becomes true
- The Carbon Intensity API covers Great Britain only
