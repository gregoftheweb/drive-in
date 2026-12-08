#!/usr/bin/env bash
# Run Drive-In in the brs-engine browser simulator against a prepared drive.
# Usage: tools/sim.sh DRIVE [PORT]   (an unprepared DRIVE shows the app's "not prepared" screen)
# The simulator takes at most 32 MB of drive, so tools/sim/slim.py copies library.json with the art
# re-encoded small. Videos under SIM_MAX_MB (default 0 = none) are added if they still fit.
# SIM_SHOTS=60 builds a smaller library at full art quality instead, for store screenshots (see slim.py).
set -euo pipefail
cd "$(dirname "$0")/.."
drive=${1:?usage: tools/sim.sh DRIVE [PORT]}
port=${2:-8099}
out=build/sim
npx bsc >/dev/null
rm -rf "$out"; mkdir -p "$out/assets"
cp node_modules/brs-engine/lib/brs.api.js node_modules/brs-engine/lib/brs.worker.js node_modules/brs-scenegraph/lib/brs-sg.js "$out/"
tmp=$(mktemp -d); (cd "$tmp" && unzip -qo "$OLDPWD/node_modules/brs-engine/assets/common.zip" && unzip -qo "$OLDPWD/node_modules/brs-scenegraph/assets/common.zip" && zip -qr "$OLDPWD/$out/assets/common.zip" .); rm -rf "$tmp"
cp tools/sim/index.html "$out/"
(cd build/staging && zip -qr "../../$out/app.zip" .)
slim=build/sim-drive; rm -rf "$slim"
python3 tools/sim/slim.py "$drive" "$slim" "${SIM_MAX_MB:-0}"
(cd "$slim" && zip -qr "$OLDPWD/$out/drive.zip" .)
size=$(stat -c %s "$out/drive.zip")
if [ "$size" -gt 33554432 ]; then
  echo "drive.zip is $((size / 1048576)) MB; the simulator takes 32 MB at most. Lower SIM_MAX_MB." >&2; exit 1
fi
echo "simulator: http://127.0.0.1:$port/   (Ctrl+C to stop)"
exec python3 tools/sim/serve.py "$out" "$port"
