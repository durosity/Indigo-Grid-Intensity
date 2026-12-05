# Changelog

Versions follow the Indigo Plugin Store format (max 8 characters), e.g. `1.00.0`.

## 1.00.1

- The postcode field is now blank by default instead of a preset area
- With no postcode set, the device uses national intensity and forecast data, without logging a warning on each update
- The Get Forecast action now falls back to the national forecast when regional data is unavailable

## 1.00.0 - Initial release

First public release of Grid Intensity. See [RELEASE_NOTES.md](RELEASE_NOTES.md) for the full feature list.

- Regional and national carbon intensity from the Carbon Intensity API
- Generation mix with renewables and fossil totals
- 48-hour forecast and next low-intensity period
- Elexon system price, demand, generation and interconnector flows
- Triggers for intensity, index, price and renewables thresholds
- Force Update and Get Forecast actions
