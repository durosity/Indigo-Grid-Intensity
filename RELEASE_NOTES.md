## Grid Intensity 1.00.1

### Changes

- **Postcode is now blank by default.** Previously new devices were preset to a specific area. Enter your outward code (e.g. `SW1`) for regional data
- **No postcode means national data.** Devices without a postcode use national intensity and forecast data, and no longer log a "regional data unavailable" warning on every update
- **Get Forecast falls back to national data** when regional data is unavailable, instead of returning nothing

Existing devices keep whatever postcode they already have.

### Install

1. Download `GridIntensity.indigoPlugin.zip` below and unzip it
2. Double-click `GridIntensity.indigoPlugin` to install it in Indigo

### Known limitations

- Threshold triggers fire on every update while their condition is true, not only when it first becomes true
- The Carbon Intensity API covers Great Britain only

See [CHANGELOG.md](CHANGELOG.md) for earlier releases.
