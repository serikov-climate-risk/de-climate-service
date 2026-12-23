import gzip
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import xarray as xr
from pyproj import Transformer

from klima import grids, stats, trends
from klima.catalogue import INDICATORS

ROOT = Path(__file__).resolve().parents[1]


def test_package_gives_the_same_output_as_the_flat_script(archives, processed, tmp_path):
    subprocess.run(
        [sys.executable, str(ROOT / "legacy/flat_script.py"), str(archives), str(tmp_path / "ref.npz"), "1961", "2020"], check=True
    )
    ref = np.load(tmp_path / "ref.npz")
    for key, old in (("hot_days", "hot_days"), ("air_temperature_mean", "air_temp_mean")):
        with xr.open_dataset(processed / f"{key}_layers.nc") as d:
            for lay in ("ref", "new", "diff", "trend"):
                np.testing.assert_allclose(d[lay].values, ref[f"{old}_{lay}"], atol=2e-6)


def test_missing_cells_stay_missing(processed):
    with xr.open_dataset(processed / "hot_days.nc") as d:
        assert np.isnan(d.hot_days[:, 0, :3]).all() and np.isfinite(d.hot_days[:, 1:, :]).all()
        assert d.hot_days.attrs["grid_mapping"] == "crs" and d.crs.attrs["grid_mapping_name"] == "transverse_mercator"


def test_axes_are_cell_centres_from_north_to_south(archives):
    x, y = grids.axes(grids.read_asc(next(archives.glob("*hot_days_1961*")))[1])
    assert x[0] == 3500500 and y[-1] == 5600500 and y[0] > y[-1] and len(y) == 12


def test_a_missing_year_and_a_damaged_file_are_reported(archives, tmp_path):
    with pytest.raises(grids.GridError, match="1955"):
        grids.load(archives, INDICATORS["hot_days"], 1955, 2020)
    p = tmp_path / "grids_germany_annual_hot_days_1961_17.asc.gz"
    with gzip.open(p, "wt") as f:
        f.write("NCOLS 9\nNROWS 12\nXLLCORNER 0\nYLLCORNER 0\nCELLSIZE 1000\nNODATA_VALUE -999\n1 2 3\n")
    with pytest.raises(grids.GridError, match="3 values"):
        grids.read_asc(p)


def test_trend_of_a_straight_line():
    t = xr.date_range("1961-07-01", periods=60, freq="YS-JUL")
    a = xr.DataArray(np.arange(60.0)[:, None, None] * 0.2 + 3, dims=("time", "y", "x"), coords={"time": t})
    assert float(stats.trend(a)[0, 0]) == pytest.approx(2.0)


@pytest.fixture(scope="module")
def client(processed):
    from fastapi.testclient import TestClient

    from klima import api

    api.DATA = processed
    return TestClient(api.app)


def test_api(client, processed):
    k = client.get("/indicators").json()
    assert [i["key"] for i in k] == ["hot_days", "air_temperature_mean"] and k[0]["first_year"] == 1961
    lon, lat = Transformer.from_crs(31467, 4326, always_xy=True).transform(3504500, 5605500)
    r = client.get("/timeseries", params={"indicator": "hot_days", "lat": lat, "lon": lon}).json()
    with xr.open_dataset(processed / "hot_days.nc") as d:
        want = d.hot_days.sel(x=3504500, y=5605500).values
    np.testing.assert_allclose(r["values"], want, atol=0.01)
    assert client.get("/timeseries", params={"indicator": "hot_days", "lat": 48, "lon": 11}).status_code == 404
    assert client.get("/timeseries", params={"indicator": "hot_days", "lat": 70, "lon": 11}).status_code == 422
    assert client.get("/maps/nothing/ref.png").status_code == 404
    assert client.get("/maps/hot_days/trend.png").content[:4] == b"\x89PNG"
    g = client.get("/regions", params={"indicator": "hot_days"}).json()
    assert len(g["features"]) == 16 and sum(f["properties"]["cells"] for f in g["features"]) == 12 * 9 - 3


def test_theil_sen_and_mann_kendall_against_hand_results():
    years = np.arange(2000.0, 2005.0)
    assert trends.theil_sen(years, np.array([1.0, 2.0, 3.0, 4.0, 50.0])) == pytest.approx(10.0)  # one outlier does not matter
    z, p = trends.mann_kendall(np.array([1.0, 2.0, 3.0, 4.0, 5.0]))
    assert z == pytest.approx(9 / np.sqrt(5 * 4 * 15 / 18)) and 0.02 < p < 0.03
    assert trends.mann_kendall(np.ones(5)[:4])[0] == 0
    # two equal values: s = 9, variance less by 2 * 1 * 9 / 18
    assert trends.mann_kendall(np.array([1.0, 1.0, 3.0, 4.0, 5.0]))[0] == pytest.approx(8 / np.sqrt(5 * 4 * 15 / 18 - 1))


def test_r_and_python_give_the_same_trends():
    root = Path(__file__).resolve().parents[1] / "results"
    for key in ("hot_days", "air_temperature_mean"):
        own = trends.table(pd.read_csv(root / f"states_{key}.csv", index_col="year")).set_index("state")
        r = pd.read_csv(root / f"trend_r_{key}.csv").set_index("state")
        assert list(own.index) == list(r.index) and len(r) == 16
        np.testing.assert_allclose(own.to_numpy(), r.to_numpy(), atol=1e-6)
