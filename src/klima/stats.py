"""Climate statistics on the grid: period means, their difference and the linear trend per decade."""

from __future__ import annotations

import xarray as xr

from .catalogue import PERIODS


def period_mean(a: xr.DataArray, first: int, last: int) -> xr.DataArray:
    s = a.sel(time=slice(str(first), str(last)))
    if s.sizes["time"] != last - first + 1:
        raise ValueError(f"period {first}-{last} is not complete")
    return s.astype("float64").mean("time", skipna=False)


def trend(a: xr.DataArray) -> xr.DataArray:
    """Least squares slope per ten years."""
    x = a.time.dt.year.astype("float64")
    x = x - x.mean()
    b = a.astype("float64")
    return (x * (b - b.mean("time", skipna=False))).sum("time", skipna=False) / (x**2).sum() * 10


def layers(a: xr.DataArray) -> dict[str, xr.DataArray]:
    ref, new = (period_mean(a, *PERIODS[k]) for k in ("ref", "new"))
    return {"ref": ref, "new": new, "diff": new - ref, "trend": trend(a)}


def area_mean(a: xr.DataArray) -> xr.DataArray:
    return a.mean(("x", "y"))
