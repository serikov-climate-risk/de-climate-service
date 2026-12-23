# Climate indicators for Germany: from DWD grids to a REST API and a web map

A small climate service on open data: the annual 1 km grids of the German weather service (DWD), 1951 to 2025, are downloaded with checks, converted to CF NetCDF and Zarr, condensed to climate statistics and served by a REST API to a map in the browser.

![Change in hot days between 1961-1990 and 1991-2020](docs/screenshot.png)

## Result in short

| Mean over Germany | 1961-1990 | 1991-2020 | Change | Trend per decade, 1951-2025 |
|---|---|---|---|---|
| Hot days (maximum of 30 °C or more) | 4.2 | 8.9 | +4.7 | +1.2 |
| Mean air temperature, °C | 8.25 | 9.31 | +1.06 | +0.31 |

The mean temperature rose in every grid cell, by 0.10 to 1.96 °C. Hot days fell in no cell and stayed the same in five of 358,303. The mean change of hot days per federal state is served by `/regions` and shown in the map.

## Parts

| Part | Where |
|---|---|
| Download in the shell: only missing files, SHA-256 of every archive, retries, log. A second run downloaded 0 of 375 files | `scripts/download.sh` |
| ESRI ASCII to CF NetCDF and Zarr on the original projection (EPSG:31467); checks for missing years, damaged files and a changed grid | `src/klima/grids.py` |
| Period means, difference, linear trend | `src/klima/stats.py`, `python -m klima.build` |
| REST API (FastAPI): `/indicators`, `/timeseries?indicator&lat&lon`, `/regions` (GeoJSON), `/maps/{indicator}/{layer}.png`, `/health` | `src/klima/api.py` |
| Web map (Vue 3, TypeScript, MapLibre GL): two indicators, four layers, time series on click, values per state | `web/` |

The processing began as one flat script. It is kept in `legacy/flat_script.py` and serves as the reference: a regression test runs both versions on the same input and requires equal output (tolerance 2e-6).

## How the results were checked

- **Second tool.** CDO recomputes both period means, the difference and the trend from the NetCDF files. The largest difference in any cell is below 1e-6 (`results/cdo_check.csv`, `scripts/cdo_check.sh`).
- **Stations.** The temperature of the grid cell was compared with the annual values of ten DWD stations, 1991 to 2025 (`results/station_check.csv`). The correlation is 0.990 to 0.999. At the six stations below 600 m the mean absolute error is at most 0.14 °C.
- **Projection.** Reading the grid 5 km away from the right place raises the mean error at all ten stations. At Frankfurt, in flat terrain, the difference is small (0.03 instead of 0.00 °C).
- **Limits of a 1 km grid.** On summits the cell is warmer than the station, because the cell holds the mean height of its area: 0.7 °C on the Brocken, 1.1 °C on the Feldberg, 3.0 °C on the Zugspitze. The stations are most likely among those used by the DWD to make the grids, so this comparison checks the conversion and the position, not the quality of the grids.

## Run

```bash
pip install -e ".[dev]"
scripts/download.sh                       # about 105 MB
python -m klima.build hot_days air_temperature_mean
cd web && npm ci && npm run build && cd ..
uvicorn klima.api:app                     # http://127.0.0.1:8000, documentation under /docs
```

Tests: `pytest`, `ruff check .`, `mypy`, and in `web/` `npm run check` and `npm test`. They need no network and no downloaded data. `.github/workflows/tests.yml` runs them on GitHub Actions; `.gitlab-ci.yml` holds the same steps as a GitLab CI configuration and has not been run on a GitLab server.

## Data and licences

- Grids and station data: Deutscher Wetterdienst, Climate Data Center, CC BY 4.0, converted.
- State borders: geoBoundaries (DEU ADM1, simplified), source Bundesamt für Kartographie und Geodäsie, Data licence Germany Attribution 2.0.
- Code: MIT.

This is an independent study project and not a product of the DWD.
