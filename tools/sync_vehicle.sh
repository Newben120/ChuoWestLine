#!/bin/sh
# Copies the 211 series (set K20) from its own repository. Never edit the copy: change it there and run this again.
# usage: tools/sync_vehicle.sh <folder of the 211-5000-Tokai checkout>
set -e
from=$1
to=$(dirname "$0")/..
rm -rf "$to/vendor/k20" "$to/public/k20"
mkdir -p "$to/vendor/k20/data" "$to/public/k20"
cp -r "$from/src/vehicle" "$to/vendor/k20/vehicle"
cp "$from"/data/*.json "$to/vendor/k20/data/"
cp -r "$from/assets/web/interior" "$from"/assets/web/*.glb "$to/public/k20/"
cp -r "$from/assets/sound" "$to/public/k20/sound"
git -C "$from" rev-parse HEAD > "$to/vendor/k20/COMMIT"
