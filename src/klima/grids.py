"""DWD annual grids: ESRI ASCII to CF NetCDF and Zarr on the original grid (Gauss-Krueger zone 3, EPSG:31467)."""

from __future__ import annotations

import gzip
import re
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from pyproj import CRS

from .catalogue import Indicator

EPSG = 31467
YEAR = re.compile(r"_((?:18|19|20)\d\d)_?17\.asc\.gz$")


class GridError(ValueError):
    pass


def read_asc(path: Path) -> tuple[np.ndarray, dict]:
    """Values (north to south, missing as NaN) and header of one archive."""
    with gzip.open(path, "rt") as f:
        head = {k.upper(): float(v) for k, v in (f.readline().split() for _ in range(6))}
        values = np.fromstring(f.read(), dtype="float32", sep=" ")
    shape = int(head["NROWS"]), int(head["NCOLS"])
    if values.size != shape[0] * shape[1]:
        raise GridError(f"{path.name}: {values.size} values, header announces {shape[0] * shape[1]}")
    values = values.reshape(shape)
    values[values == head["NODATA_VALUE"]] = np.nan
    return values, head


def axes(head: dict) -> tuple[np.ndarray, np.ndarray]:
    """Cell centres in metres: easting west to east, northing north to south."""
    n, m, d = int(head["NROWS"]), int(head["NCOLS"]), head["CELLSIZE"]
    return head["XLLCORNER"] + d * (np.arange(m) + 0.5), head["YLLCORNER"] + d * (n - np.arange(n) - 0.5)


def load(folder: Path, ind: Indicator, first: int, last: int) -> xr.Dataset:
    files = sorted((int(m[1]), p) for p in folder.glob(f"grids_germany_annual_{ind.file_part}_*.asc.gz") if (m := YEAR.search(p.name)))
    files = [(y, p) for y, p in files if first <= y <= last]
    years = [y for y, _ in files]
    if years != list(range(first, last + 1)):
        raise GridError(f"{ind.key}: years missing or double: {sorted(set(range(first, last + 1)) ^ set(years))}")
    data: list[np.ndarray] = []
    head0: dict = {}
    for _, p in files:
        v, head = read_asc(p)
        if head0 and head != head0:
            raise GridError(f"{p.name}: grid differs from the first file")
        head0 = head
        data.append(v * np.float32(ind.scale))
    x, y = axes(head0)
    bounds = np.stack([pd.to_datetime([f"{a}-01-01" for a in years]), pd.to_datetime([f"{a + 1}-01-01" for a in years])], 1)
    ds = xr.Dataset(
        {
            ind.key: (
                ("time", "y", "x"),
                np.stack(data),
                {"long_name": ind.name_en, "units": {"days": "1", "°C": "degC"}.get(ind.unit, ind.unit), "grid_mapping": "crs"},
            ),
            "crs": ((), 0, CRS.from_epsg(EPSG).to_cf()),
            "time_bnds": (("time", "bnds"), bounds),
        },
        coords={
            "time": ("time", pd.to_datetime([f"{a}-07-01" for a in years]), {"standard_name": "time", "bounds": "time_bnds"}),
            "x": ("x", x, {"standard_name": "projection_x_coordinate", "units": "m"}),
            "y": ("y", y, {"standard_name": "projection_y_coordinate", "units": "m"}),
        },
        attrs={
            "Conventions": "CF-1.11",
            "title": f"{ind.name_en}, annual, Germany, 1 km",
            "institution": "Source: Deutscher Wetterdienst (data converted)",
            "source": "DWD Climate Data Center, grids_germany/annual",
            "history": "converted from ESRI ASCII by de-climate-service",
        },
    )
    return ds


def write(ds: xr.Dataset, key: str, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    enc = {
        "time": {"units": "days since 1950-01-01", "calendar": "standard", "dtype": "float64"},
        "time_bnds": {"units": "days since 1950-01-01", "dtype": "float64"},
    }
    n = ds.sizes
    ds.to_netcdf(
        folder / f"{key}.nc",
        encoding={
            **enc,
            key: {"zlib": True, "complevel": 4, "shuffle": True, "_FillValue": np.float32(-999), "chunksizes": (1, n["y"], n["x"])},
        },
    )
    # Zarr with long chunks in time: one point over all years is a single small read
    ds.to_zarr(
        folder / f"{key}.zarr",
        mode="w",
        consolidated=True,
        zarr_format=2,
        encoding={key: {"chunks": (n["time"], 64, 64), "_FillValue": np.float32(-999)}},
    )
