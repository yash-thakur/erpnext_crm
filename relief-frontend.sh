#!/bin/sh
# The sites volume shadows the image's sites/assets, so recreate the
# per-app asset symlinks (relief_events, crm, frappe, erpnext, ...) and
# refresh assets.json from the image copy on every frontend start.
# This makes workspace/CRM icons survive redeploys.
BENCH=/home/frappe/frappe-bench
mkdir -p "$BENCH/sites/assets"
for d in "$BENCH"/apps/*/; do
  app=$(basename "$d")
  if [ -d "$d$app/public" ]; then
    ln -sfn "$d$app/public" "$BENCH/sites/assets/$app"
  fi
done
if [ -f "$BENCH/assets.json.image" ]; then
  cp -f "$BENCH/assets.json.image" "$BENCH/sites/assets/assets.json" || true
fi
exec /usr/local/bin/nginx-entrypoint-orig.sh "$@"
