#!/usr/bin/env bash
# Re-encode videos the Roku can't play (MPEG-4 Part 2, HEVC, VP9 video; Opus/Vorbis/DTS audio) to
# H.264 + AAC MP4, in place. H.264 video is copied untouched, so an audio-only fix loses no picture quality.
# Usage: tools/reencode.sh LIBRARY_ROOT FILE [FILE ...]   (FILE paths relative to LIBRARY_ROOT)
#
# Each file: encode to a hidden temp copy beside it, check it is H.264 and the same length,
# then move the original to LIBRARY_ROOT/_replaced-originals/<same path> and put the new
# file in its place under the same name. Audio is copied unless the Roku can't play it.
set -uo pipefail
root=${1:?usage: reencode.sh LIBRARY_ROOT FILE...}; shift
hold="$root/_replaced-originals"
ok=0; fail=0
for rel in "$@"; do
  src="$root/$rel"
  dir=$(dirname "$src"); base=$(basename "$src")
  tmp="$dir/.${base%.*}.h264-encoding.mp4"
  echo "== $(date +%H:%M) $rel"
  [ -f "$src" ] || { echo "   missing, skipped"; fail=$((fail+1)); continue; }
  acodec=$(ffprobe -v error -select_streams a:0 -show_entries stream=codec_name -of csv=p=0 "$src")
  vcodec=$(ffprobe -v error -select_streams v:0 -show_entries stream=codec_name -of csv=p=0 "$src")
  if [ "$vcodec" = h264 ]; then
    vopt=(-c:v copy)
  else
    vopt=(-c:v libx264 -preset fast -crf 20 -pix_fmt yuv420p -profile:v high)
  fi
  case "$acodec" in aac|ac3|eac3|mp3) aopt=(-c:a copy) ;; *) aopt=(-c:a aac -b:a 192k) ;; esac
  if ! nice -n 10 ffmpeg -nostdin -loglevel error -stats -y -i "$src" -map 0:v:0 -map 0:a? \
        "${vopt[@]}" "${aopt[@]}" \
        -movflags +faststart "$tmp"; then
    echo "   encode FAILED; original untouched"; rm -f "$tmp"; fail=$((fail+1)); continue
  fi
  d_src=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$src")
  d_new=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$tmp")
  v_new=$(ffprobe -v error -select_streams v:0 -show_entries stream=codec_name -of csv=p=0 "$tmp")
  if [ "$v_new" != "h264" ] || ! awk -v a="$d_src" -v b="$d_new" 'BEGIN{d=a-b; if(d<0)d=-d; exit !(d<=2)}'; then
    echo "   CHECK FAILED (codec=$v_new, length $d_src vs $d_new); original untouched, temp kept: $tmp"
    fail=$((fail+1)); continue
  fi
  mkdir -p "$hold/$(dirname "$rel")"
  mv -n "$src" "$hold/$rel" && mv "$tmp" "$src"
  echo "   done: $(du -h "$hold/$rel" | cut -f1) -> $(du -h "$src" | cut -f1), original kept in _replaced-originals"
  ok=$((ok+1))
done
echo "== $(date +%H:%M) finished: $ok replaced, $fail failed"
