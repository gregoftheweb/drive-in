#!/usr/bin/env bash
# Run Roku's Static Analysis tool (the one certification uses) on the built app.
# Needs Java 25+ (Arch: sudo pacman -S jre25-openjdk-headless; the default Java can stay as it is) and Roku's command-line utility (sca-cmd), from
# https://developer.roku.com/dev/docs/command-line-utility, unzipped so that sca-cmd/bin/sca-cmd exists
# under ~/.local/share/roku-sca (or set SCA_CMD to the launcher).
set -euo pipefail
cd "$(dirname "$0")/.."
sca=${SCA_CMD:-$HOME/.local/share/roku-sca/sca-cmd/bin/sca-cmd}
if [ ! -x "$sca" ]; then
  echo "Roku's static analysis tool isn't installed (looked for $sca)." >&2
  echo "Download it from https://developer.roku.com/dev/docs/command-line-utility and unzip it into ~/.local/share/roku-sca" >&2
  exit 2
fi
# use a Java new enough for the tool (25+) without changing the system default
if [ -z "${JAVA_HOME:-}" ]; then
  for j in /usr/lib/jvm/java-2[5-9]-openjdk /usr/lib/jvm/java-[3-9][0-9]-openjdk; do
    [ -x "$j/bin/java" ] && { export JAVA_HOME=$j; break; }
  done
fi
npx bsc >/dev/null
mkdir -p build/cert
rm -f build/cert/drive-in.zip
(cd build/staging && zip -qr ../cert/drive-in.zip .)
"$sca" build/cert/drive-in.zip --exit error "$@"   # exits 1 on any error-level finding
