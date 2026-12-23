#!/usr/bin/env bash
# Annual DWD climate grids (1 km, Germany): downloads only what is missing, verifies every archive, retries and writes a log.
# Usage: scripts/download.sh [FIRST_YEAR] [LAST_YEAR]
set -euo pipefail
cd "$(dirname "$0")/.."
FIRST=${1:-1951}; LAST=${2:-2025}
BASE=https://opendata.dwd.de/climate_environment/CDC/grids_germany/annual
DEST=data/raw/grids; SUMS=data/raw/SHA256SUMS; LOG=data/raw/download.log
mkdir -p "$DEST"; touch "$SUMS"
log() { printf '%s %s\n' "$(date -u +%FT%TZ)" "$*" | tee -a "$LOG"; }
new=0; kept=0; failed=0
for indicator in hot_days summer_days frost_days air_temperature_mean precipitation; do
  curl -sf --retry 3 --max-time 60 "$BASE/$indicator/" | grep -oE 'href="[^"]+\.asc\.gz"' | cut -d'"' -f2 | sort -u > data/raw/list.tmp
  while read -r file; do
    year=$(sed -E 's/.*_((18|19|20)[0-9]{2})_?17\.asc\.gz/\1/' <<< "$file")
    if (( year < FIRST || year > LAST )); then continue; fi
    if [[ -f "$DEST/$file" ]] && grep -q "  $file\$" "$SUMS" && (cd "$DEST" && grep "  $file\$" "../SHA256SUMS" | sha256sum -c --status); then kept=$((kept+1)); continue; fi
    if [[ ! -f "$DEST/$file" ]] || ! gzip -t "$DEST/$file" 2>/dev/null; then
      if ! curl -sf --retry 3 --retry-delay 5 --max-time 120 -o "$DEST/$file.part" "$BASE/$indicator/$file" || ! gzip -t "$DEST/$file.part"; then
        log "FAILED $file"; rm -f "$DEST/$file.part"; failed=$((failed+1)); continue
      fi
      mv "$DEST/$file.part" "$DEST/$file"; new=$((new+1)); log "new $file"
    fi
    sed -i "/  $file\$/d" "$SUMS"; (cd "$DEST" && sha256sum --text "$file") >> "$SUMS"
  done < data/raw/list.tmp
done
rm -f data/raw/list.tmp
log "downloaded $new, already complete $kept, failed $failed"
[[ $failed -eq 0 ]]
