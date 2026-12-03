#!/usr/bin/env bash
# Build a fake USB drive of tiny videos in Plex layout, for testing prep and the app.
# Usage: tests/make_fake_drive.sh OUTDIR
set -euo pipefail
out=${1:?usage: make_fake_drive.sh OUTDIR}
rm -rf "$out"; mkdir -p "$out"
src=$(mktemp -d)
trap 'rm -rf "$src"' EXIT

ff() { ffmpeg -loglevel error -y "$@"; }
ff -f lavfi -i testsrc2=size=1280x720:rate=24 -f lavfi -i sine=f=440 -t 3 -c:v libx264 -pix_fmt yuv420p -c:a aac "$src/ok.mp4"
ff -i "$src/ok.mp4" -c copy "$src/ok.mkv"
ff -f lavfi -i testsrc2=size=640x360:rate=24 -f lavfi -i sine=f=330 -t 3 -c:v mpeg4 -c:a mp3 "$src/old.avi"
ff -f lavfi -i testsrc2=size=1280x720:rate=24 -f lavfi -i sine=f=220 -t 3 -c:v libx264 -pix_fmt yuv420p -c:a dca -strict -2 "$src/dts.mkv"

put() { mkdir -p "$(dirname "$out/$2")"; cp "$src/$1" "$out/$2"; }

put ok.mkv "Movies/Heat (1995)/Heat (1995).mkv"
put ok.mp4 "Movies/The Big Lebowski (1998)/The Big Lebowski (1998).mp4"
put ok.mkv "Movies/Amélie (2001)/Amélie (2001).mkv"
put ok.mkv "Movies/Spider-Man (2002)/Spider-Man (2002).mkv"
put ok.mkv "Movies/Spider-Man (2002)/Featurettes/Making Of.mkv"
put ok.mkv "Movies/Spider-Man (2002)/Spider-Man (2002)-trailer.mkv"
put ok.mp4 "Movies/2001 A Space Odyssey (1968).mp4"
put ok.mp4 "Movies/Jaws (1975) {tmdb-578}/Jaws (1975) {tmdb-578}.mp4"
put ok.mkv "Movies/Casablanca/Casablanca.mkv"
put old.avi "Movies/Old Home Movie (1987)/Old Home Movie (1987).avi"
put dts.mkv "Movies/Master and Commander (2003)/Master and Commander (2003).mkv"
put ok.mkv "Movies/Zzyzx Totally Made Up Film (2019)/Zzyzx Totally Made Up Film (2019).mkv"
put ok.mkv "Movies/Alien (1979)/Alien (1979).mkv"
put ok.mkv "Movies/Aliens (1986)/Aliens (1986).mkv"

for e in 01 02 03; do
  put ok.mkv "TV Shows/Firefly (2002)/Season 01/Firefly - S01E$e - Episode.mkv"
done
put ok.mkv "TV Shows/Firefly (2002)/Season 01/Firefly - S01E03 - Duplicate.mkv"
for e in 01 02; do
  put ok.mkv "TV Shows/Ted Lasso (2020)/Season 01/Ted Lasso - S01E$e.mkv"
  put ok.mkv "TV Shows/Ted Lasso (2020)/Season 02/Ted Lasso - S02E$e.mkv"
done
put ok.mkv "TV Shows/Ted Lasso (2020)/Season 02/bonus clip.mkv"
put ok.mkv "TV Shows/Ted Lasso (2020)/Specials/Ted Lasso - S00E01 - The Missing Christmas Mustache.mkv"
echo "fake drive: $out"
