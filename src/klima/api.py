"""REST API of the service. Run: uvicorn klima.api:app"""

from __future__ import annotations

import io
import json
import os
from functools import lru_cache
from pathlib import Path
from typing import cast

import matplotlib
import numpy as np
import rioxarray  # noqa: F401  (registers .rio)
import xarray as xr
from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from PIL import Image
from pyproj import Transformer
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from rasterio.warp import transform_geom

from .catalogue import INDICATORS, PERIODS
from .grids import EPSG

ROOT = Path(__file__).resolve().parents[2]
DATA = Path(os.environ.get("KLIMA_DATA", ROOT / "data/processed"))
STATES = Path(os.environ.get("KLIMA_STATES", ROOT / "data/regions/states.geojson"))
LAYERS = {
    "ref": "Mean 1961-1990",
    "new": "Mean 1991-2020",
    "diff": "Change between the two periods",
    "trend": "Linear trend per decade, all years",
}
TO_GRID = Transformer.from_crs(4326, EPSG, always_xy=True)

app = FastAPI(
    title="Climate indicators for Germany", version="0.1.0", description="Annual DWD grids, 1 km. Source: Deutscher Wetterdienst."
)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"])


def available() -> list[str]:
    return [k for k in INDICATORS if (DATA / f"{k}.zarr").exists() and (DATA / f"{k}_layers.nc").exists()]


def known(indicator: str, layer: str | None = None) -> None:
    if indicator not in available():
        raise HTTPException(404, f"unknown indicator, choose one of {available()}")
    if layer is not None and layer not in LAYERS:
        raise HTTPException(404, f"unknown layer, choose one of {list(LAYERS)}")


@lru_cache
def series(key: str) -> xr.DataArray:
    return xr.open_zarr(DATA / f"{key}.zarr")[key]


@lru_cache
def layer_data(key: str) -> xr.Dataset:
    with xr.open_dataset(DATA / f"{key}_layers.nc") as d:
        return d.load()


def value_range(key: str, layer: str) -> tuple[float, float]:
    i = INDICATORS[key]
    if layer in ("ref", "new"):
        return i.mean_range
    c = i.change_range if layer == "diff" else i.change_range / 4
    return -c, c


def palette(key: str, layer: str):
    diverging = "BrBG" if key == "precipitation" else "RdBu" if key == "frost_days" else "RdBu_r"
    return matplotlib.colormaps[INDICATORS[key].colours if layer in ("ref", "new") else diverging]


@app.get("/health")
def health() -> dict:
    return {"status": "ok" if available() else "no data", "indicators": available()}


@app.get("/indicators")
def indicators() -> list[dict]:
    out = []
    for k in available():
        i, t = INDICATORS[k], series(k).time.dt.year.values
        legend = {}
        for lay in LAYERS:
            lo, hi = value_range(k, lay)
            legend[lay] = {"min": lo, "max": hi, "colours": [matplotlib.colors.to_hex(palette(k, lay)(x)) for x in np.linspace(0, 1, 9)]}
        out.append(
            {
                "key": k,
                "unit": i.unit,
                "name_en": i.name_en,
                "name_de": i.name_de,
                "first_year": int(t[0]),
                "last_year": int(t[-1]),
                "periods": PERIODS,
                "layers": LAYERS,
                "legend": legend,
                "corners": render(k, "ref")[1],
            }
        )
    return out


@app.get("/timeseries")
def timeseries(indicator: str, lat: float = Query(ge=47, le=55.5), lon: float = Query(ge=5.5, le=15.6)) -> dict:
    known(indicator)
    a = series(indicator)
    x, y = TO_GRID.transform(lon, lat)
    if not (a.x[0] - 500 <= x <= a.x[-1] + 500 and a.y[-1] - 500 <= y <= a.y[0] + 500):
        raise HTTPException(404, "outside the grid")
    p = a.sel(x=x, y=y, method="nearest").load()
    if not np.isfinite(p).all():
        raise HTTPException(404, "no data here (outside Germany)")
    lay = layer_data(indicator).sel(x=p.x, y=p.y)
    return {
        "indicator": indicator,
        "unit": INDICATORS[indicator].unit,
        "lat": lat,
        "lon": lon,
        "years": p.time.dt.year.values.tolist(),
        "values": [round(float(v), 2) for v in p.values],
        **{k: round(float(lay[k]), 2) for k in LAYERS},
    }


@lru_cache
def state_masks() -> tuple[dict, dict[str, np.ndarray]]:
    g = json.loads(STATES.read_text(encoding="utf8"))
    a = series(available()[0])
    d = float(a.x[1] - a.x[0])
    tr = from_origin(float(a.x[0]) - d / 2, float(a.y[0]) + d / 2, d, d)
    return g, {
        f["properties"]["iso"]: geometry_mask(
            [transform_geom("EPSG:4326", f"EPSG:{EPSG}", f["geometry"])], (a.sizes["y"], a.sizes["x"]), tr, invert=True
        )
        for f in g["features"]
    }


@app.get("/regions")
def regions(indicator: str, layer: str = "diff") -> dict:
    """Federal states as GeoJSON with the mean of the layer."""
    known(indicator, layer)
    g, masks = state_masks()
    v = layer_data(indicator)[layer].values
    out = []
    for f in g["features"]:
        x = v[masks[f["properties"]["iso"]]]
        mean = float(np.nanmean(x)) if np.isfinite(x).any() else None
        out.append(
            {**f, "properties": {**f["properties"], "value": None if mean is None else round(mean, 2), "cells": int(np.isfinite(x).sum())}}
        )
    return {"type": "FeatureCollection", "features": out}


@lru_cache
def render(key: str, layer: str) -> tuple[bytes, list[list[float]]]:
    """PNG in Web Mercator and its corner coordinates (longitude, latitude), starting at the top left."""
    a = cast(xr.DataArray, layer_data(key)[layer].rio.set_spatial_dims("x", "y").rio.write_crs(EPSG)).rio.write_nodata(np.nan)
    m = a.rio.reproject(3857, resolution=1500)
    lo, hi = value_range(key, layer)
    rgba = (palette(key, layer)(np.clip((m.values - lo) / (hi - lo), 0, 1)) * 255).astype("uint8")
    rgba[~np.isfinite(m.values), 3] = 0
    b = io.BytesIO()
    Image.fromarray(rgba).save(b, "PNG", optimize=True)
    w, s, e, n = m.rio.bounds()
    back = Transformer.from_crs(3857, 4326, always_xy=True)
    return b.getvalue(), [[round(c, 5) for c in back.transform(*q)] for q in ((w, n), (e, n), (e, s), (w, s))]


@app.get("/maps/{indicator}/{layer}.png")
def map_image(indicator: str, layer: str) -> Response:
    known(indicator, layer)
    return Response(render(indicator, layer)[0], media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})


WEB = Path(os.environ.get("KLIMA_WEB", ROOT / "web/dist"))
if WEB.exists():
    app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
