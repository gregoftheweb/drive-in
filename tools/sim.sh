#!/usr/bin/env bash
# Run Drive-In in the brs-engine browser simulator against a prepared drive.
# Usage: tools/sim.sh DRIVE [PORT]   (DRIVE must already have .drivein from prep)
# Only .drivein and videos under SIM_MAX_MB (default 50) go into the simulated drive, to keep it light.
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
(cd "$drive" && find . -path ./.drivein/cache -prune -o -type f \( -path "./.drivein/*" -o -size -${SIM_MAX_MB:-50}M \) -print | grep -v "^./.drivein/cache" | zip -q "$OLDPWD/$out/drive.zip" -@)
echo "simulator: http://127.0.0.1:$port/   (Ctrl+C to stop)"
exec python3 tools/sim/serve.py "$out" "$port"
