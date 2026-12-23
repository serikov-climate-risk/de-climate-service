# First version of the processing in one flat script, kept as the reference for the refactored package (see tests/test_regression.py).
import gzip, glob, re, sys
import numpy as np
src, out, first, last = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
res = {}
for ind, scale in [("hot_days", 1), ("air_temp_mean", 0.1)]:
    arr = []; yrs = []
    for f in sorted(glob.glob(src + "/grids_germany_annual_" + ind + "_*.asc.gz")):
        y = int(re.search(r"_((?:18|19|20)\d\d)_?17\.asc", f).group(1))
        if y < first or y > last: continue
        t = gzip.open(f, "rt").read().split()
        h = dict((t[i].upper(), float(t[i + 1])) for i in range(0, 12, 2))
        a = np.array(t[12:], dtype=float).reshape(int(h["NROWS"]), int(h["NCOLS"]))
        a[a == h["NODATA_VALUE"]] = np.nan
        arr.append(a * scale); yrs.append(y)
    arr = np.array(arr); yrs = np.array(yrs)
    a = arr[(yrs >= 1961) & (yrs <= 1990)].mean(axis=0); b = arr[(yrs >= 1991) & (yrs <= 2020)].mean(axis=0)
    x = yrs - yrs.mean()
    tr = (x[:, None, None] * (arr - arr.mean(axis=0))).sum(axis=0) / (x ** 2).sum()
    res[ind + "_ref"] = a; res[ind + "_new"] = b; res[ind + "_diff"] = b - a; res[ind + "_trend"] = tr * 10
np.savez_compressed(out, **{k: v.astype("float32") for k, v in res.items()})
