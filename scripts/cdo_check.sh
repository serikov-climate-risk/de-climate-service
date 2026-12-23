#!/usr/bin/env bash
# Recomputes the map layers with CDO and compares them with the Python results (largest absolute difference over all cells).
set -euo pipefail
cd "$(dirname "$0")/.."
D=data/processed; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
OUT=${OUT:-results/cdo_check.csv}
echo "indicator,layer,max_abs_difference" > "$OUT"
for k in "${@:-hot_days}"; do
  cdo -s -b F64 selname,"$k" $D/$k.nc "$T/a.nc"
  cdo -s -b F64 timmean -selyear,1961/1990 "$T/a.nc" "$T/ref.nc"
  cdo -s -b F64 timmean -selyear,1991/2020 "$T/a.nc" "$T/new.nc"
  cdo -s -b F64 sub "$T/new.nc" "$T/ref.nc" "$T/diff.nc"
  # cdo trend works per time step; the steps are one year apart, so ten steps are a decade
  cdo -s -b F64 trend,equal=true "$T/a.nc" "$T/icpt.nc" "$T/slope.nc"
  cdo -s -b F64 mulc,10 "$T/slope.nc" "$T/trend.nc"
  for l in ref new diff trend; do
    m=$(cdo -s outputf,%.3e,1 -fldmax -abs -sub "$T/$l.nc" -selname,$l $D/${k}_layers.nc)
    echo "$k,$l,$(echo $m)" | tee -a "$OUT"
  done
done
