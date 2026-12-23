"""Independent check of values and projection: grid cell against the DWD station series at ten places."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from pyproj import Transformer

from .grids import EPSG

TO_GRID = Transformer.from_crs(4326, EPSG, always_xy=True)


def read_station(path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Annual temperature and precipitation, and the position history."""
    with zipfile.ZipFile(path) as z:

        def table(prefix):
            n = next(n for n in z.namelist() if n.startswith(prefix) and n.endswith("txt"))
            t = pd.read_csv(io.BytesIO(z.read(n)), sep=";", encoding="latin1", skipinitialspace=True)
            return t.rename(columns=str.strip)

        d, g = table("produkt"), table("Metadaten_Geographie")
    d = (
        pd.DataFrame({"air_temperature_mean": d.JA_TT, "precipitation": d.JA_RR})
        .set_index(d.MESS_DATUM_BEGINN // 10000)
        .replace(-999, np.nan)
    )
    return d, g


def cell(ds: xr.Dataset, lon: float, lat: float) -> xr.Dataset:
    x, y = TO_GRID.transform(lon, lat)
    return ds.sel(x=x, y=y, method="nearest", tolerance=1000)


def compare(folder: Path, processed: Path, key="air_temperature_mean", first=1991, last=2025) -> pd.DataFrame:
    """Error of the right cell, and of the same grid read with a shift of 5 km in each direction: a wrong projection would show up."""
    ds = xr.open_zarr(processed / f"{key}.zarr")[key]
    rows = []
    for p in sorted(folder.glob("jahreswerte_KL_*.zip")):
        d, g = read_station(p)
        s = d[key].loc[first:last].dropna()
        last_pos = g.iloc[-1]
        x, y = TO_GRID.transform(float(last_pos["Geogr.Laenge"]), float(last_pos["Geogr.Breite"]))

        def at(dx: float = 0, dy: float = 0, x: float = x, y: float = y, years: pd.Index = s.index) -> pd.Series:
            a = ds.sel(x=x + dx, y=y + dy, method="nearest").sel(time=slice(str(first), str(last)))
            return pd.Series(a.values, index=a.time.dt.year.values).reindex(years)

        e = at() - s
        shifted = [abs(float((at(a, b) - s).mean())) for a, b in ((5000, 0), (-5000, 0), (0, 5000), (0, -5000))]
        rows.append(
            {
                "station": int(g.iloc[-1].iloc[0]),
                "name": str(last_pos["Stationsname"]).strip(),
                "height_m": float(last_pos["Stationshoehe"]),
                "years": int(e.notna().sum()),
                "bias": e.mean(),
                "mae": e.abs().mean(),
                "correlation": at().corr(s),
                "bias_abs_shifted_5km": np.nanmean(shifted) if np.isfinite(shifted).any() else np.nan,
            }
        )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    r = compare(root / "data/raw/stations", root / "data/processed")
    r.round(3).to_csv(root / "results/station_check.csv", index=False)
    print(r.round(3).to_string())
