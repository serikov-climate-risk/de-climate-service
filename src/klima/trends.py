"""Annual means of the federal states and their robust trends: Theil-Sen slope and Mann-Kendall test.

Command line: python -m klima.trends  (needs data/processed and data/regions/states.geojson)
The same numbers are computed by r/trend.R, written independently in base R.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from rasterio.features import geometry_mask
from rasterio.transform import from_bounds
from rasterio.warp import transform_geom

from .grids import EPSG

ROOT = Path(__file__).resolve().parents[2]


def theil_sen(years: np.ndarray, y: np.ndarray) -> float:
    """Median of the slopes of all pairs, per ten years."""
    i, j = np.triu_indices(len(y), 1)
    return float(np.median((y[j] - y[i]) / (years[j] - years[i])) * 10)


def mann_kendall(y: np.ndarray) -> tuple[float, float]:
    """(z, two-sided p) of the test for a monotonic trend, with the correction for ties. Years are taken as independent."""
    n = len(y)
    i, j = np.triu_indices(n, 1)
    s = float(np.sign(y[j] - y[i]).sum())
    t = np.unique(y, return_counts=True)[1]
    var = (n * (n - 1) * (2 * n + 5) - float((t * (t - 1) * (2 * t + 5)).sum())) / 18
    z = 0.0 if s == 0 else (s - math.copysign(1, s)) / math.sqrt(var)
    return z, math.erfc(abs(z) / math.sqrt(2))


def state_series(da: xr.DataArray, states: dict) -> pd.DataFrame:
    """Mean over the grid cells whose centre lies in a state; one column per state."""
    x, y = da.x.to_numpy(), da.y.to_numpy()
    dx, dy = abs(x[1] - x[0]) / 2, abs(y[1] - y[0]) / 2
    if y[0] < y[-1]:
        da = da.isel(y=slice(None, None, -1))
    grid = from_bounds(x.min() - dx, y.min() - dy, x.max() + dx, y.max() + dy, len(x), len(y))
    values = da.to_numpy().reshape(da.sizes["time"], -1)
    out = {}
    for f in states["features"]:
        inside = ~geometry_mask([transform_geom("EPSG:4326", f"EPSG:{EPSG}", f["geometry"])], (len(y), len(x)), grid)
        cells = np.flatnonzero(inside.ravel() & np.isfinite(values).all(0))
        out[f["properties"]["name"]] = values[:, cells].astype(float).mean(1)
    return pd.DataFrame(out, index=pd.Index(da.time.dt.year.to_numpy(), name="year"))


def table(series: pd.DataFrame) -> pd.DataFrame:
    years = series.index.to_numpy(float)
    rows = [(c, theil_sen(years, v), *mann_kendall(v)) for c, v in ((c, series[c].to_numpy()) for c in series)]
    return pd.DataFrame(rows, columns=["state", "slope_per_decade", "z", "p"])


if __name__ == "__main__":
    states = json.loads((ROOT / "data/regions/states.geojson").read_text(encoding="utf8"))
    for key in ("hot_days", "air_temperature_mean"):
        s = state_series(xr.open_dataset(ROOT / f"data/processed/{key}.nc")[key], states)
        s.to_csv(ROOT / f"results/states_{key}.csv", float_format="%.10f")
        s = pd.read_csv(ROOT / f"results/states_{key}.csv", index_col="year")
        table(s).to_csv(ROOT / f"results/trend_python_{key}.csv", index=False, float_format="%.12g")
        print(key, table(s).round(4).to_string(), sep="\n")
