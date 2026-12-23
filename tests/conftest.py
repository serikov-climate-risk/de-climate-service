import gzip

import numpy as np
import pytest

X0, Y0 = 3500000.0, 5600000.0  # a small grid near Kassel, on the original projection


@pytest.fixture(scope="session")
def archives(tmp_path_factory):
    """Sixty synthetic years on a 12 x 9 grid in the original file format, with cells outside the country."""
    d = tmp_path_factory.mktemp("grids")
    g = np.random.default_rng(0)
    for part, base, slope in (("hot_days", 5, 0.1), ("air_temp_mean", 85, 0.3)):
        for i, y in enumerate(range(1961, 2021)):
            v = np.maximum(0, np.round(base + slope * i + g.normal(0, 2, (12, 9)))).astype(int)
            v[0, :3] = -999
            head = f"NCOLS 9\nNROWS 12\nXLLCORNER {X0}\nYLLCORNER {Y0}\nCELLSIZE 1000\nNODATA_VALUE -999\n"
            name = f"grids_germany_annual_{part}_{y}" + ("_17" if part == "hot_days" else "17") + ".asc.gz"
            with gzip.open(d / name, "wt") as f:
                f.write(head + "\n".join(" ".join(map(str, r)) for r in v) + "\n")
    return d


@pytest.fixture(scope="session")
def processed(archives, tmp_path_factory):
    from klima.build import one

    out = tmp_path_factory.mktemp("processed")
    for k in ("hot_days", "air_temperature_mean"):
        one(k, archives, out, 1961, 2020)
    return out
