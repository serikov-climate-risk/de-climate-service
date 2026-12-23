"""Command line: python -m klima.build [INDICATOR ...] converts the archives and writes NetCDF, Zarr and the map layers."""

from __future__ import annotations

import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import xarray as xr

from . import grids, stats
from .catalogue import INDICATORS

ROOT = Path(__file__).resolve().parents[2]


def one(key: str, raw=ROOT / "data/raw/grids", out=ROOT / "data/processed", first=1951, last=2025) -> str:
    t = time.time()
    ds = grids.load(raw, INDICATORS[key], first, last)
    grids.write(ds, key, out)
    lay = xr.Dataset({k: v.astype("float32") for k, v in stats.layers(ds[key]).items()})
    lay["crs"] = ds.crs
    for k in ("ref", "new", "diff", "trend"):
        lay[k].attrs = {"grid_mapping": "crs"}
    lay.to_netcdf(out / f"{key}_layers.nc", encoding={k: {"zlib": True} for k in ("ref", "new", "diff", "trend")})
    return f"{key}: {ds.sizes['time']} years, {int(np.isfinite(lay.ref).sum())} cells, {time.time() - t:.0f} s"


if __name__ == "__main__":
    keys = sys.argv[1:] or list(INDICATORS)
    with ProcessPoolExecutor(2) as ex:
        for m in ex.map(one, keys):
            print(m, flush=True)
