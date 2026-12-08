#!/usr/bin/env python3
"""Build a light copy of a drive's package for the browser simulator.

brs-engine hands the mounted drive to the app through a shared buffer of 32 MB, and a drop larger than
that is silently dropped, so the app shows "plug in the movie drive". A full library's art is hundreds
of MB, so this copies library.json and re-encodes the art at simulator quality (same file names, so the
paths in library.json still work; the Poster nodes scale the smaller images up).

Usage: slim.py DRIVE OUT [MAX_VIDEO_MB]

SIM_SHOTS=N (store screenshots) instead keeps N of the best-rated movies and a few shows, with no family
videos (they're private), at full art quality, and rebuilds library.json for just those.
"""
import json
import os
import shutil
import sys

from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "prep"))
import drivein_prep as prep  # noqa: E402

# art folder -> (max width, max height, jpeg quality)
SIZES = {"t": (200, 300, 55), "p": (200, 300, 55), "b": (480, 270, 45), "e": (240, 135, 45)}


def shots(drive: str, out: str, n: int) -> None:
    """A screenshot library: n top-rated movies + 6 shows with full art; no family videos."""
    pkg = os.path.join(drive, ".drivein")
    lib = json.load(open(os.path.join(pkg, "library.json")))
    def full(it):
        return all(it.get(k) and os.path.exists(os.path.join(drive, it[k])) for k in ("thumb", "poster", "backdrop"))
    movies = sorted((m for m in lib["movies"] if full(m) and m.get("tmdb")), key=lambda m: -m.get("score", 0))[:n]
    shows = sorted((s for s in lib["shows"] if full(s)), key=lambda s: -s.get("score", 0))[:6]
    new = prep.assemble(movies, shows, [], prep.load_vocab())
    os.makedirs(os.path.join(out, ".drivein"), exist_ok=True)
    json.dump(new, open(os.path.join(out, ".drivein", "library.json"), "w"), ensure_ascii=False)
    arts = [it[k] for it in movies + shows for k in ("thumb", "poster", "backdrop")]
    arts += [ep["still"] for s in shows for se in s["seasons"] for ep in se["episodes"] if ep.get("still")]
    for rel in arts:
        if os.path.exists(os.path.join(drive, rel)):
            os.makedirs(os.path.dirname(os.path.join(out, rel)), exist_ok=True)
            shutil.copy2(os.path.join(drive, rel), os.path.join(out, rel))


def main():
    drive, out = sys.argv[1], sys.argv[2]
    if os.environ.get("SIM_SHOTS"):
        shots(drive, out, int(os.environ["SIM_SHOTS"]))
        return
    max_video = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    pkg = os.path.join(drive, ".drivein")
    dst = os.path.join(out, ".drivein")
    os.makedirs(out, exist_ok=True)
    if not os.path.exists(os.path.join(pkg, "library.json")):
        # an unprepared drive: the app should say so (and show where to get prep)
        open(os.path.join(out, "README.txt"), "w").write("unprepared drive for the simulator\n")
        return
    os.makedirs(dst, exist_ok=True)
    shutil.copy2(os.path.join(pkg, "library.json"), dst)
    for sub in sorted(os.listdir(os.path.join(pkg, "art"))):
        w, h, q = SIZES.get(sub, (240, 360, 50))
        src_dir, dst_dir = os.path.join(pkg, "art", sub), os.path.join(dst, "art", sub)
        os.makedirs(dst_dir, exist_ok=True)
        for name in os.listdir(src_dir):
            with Image.open(os.path.join(src_dir, name)) as im:
                im = im.convert("RGB")
                im.thumbnail((w, h))
                im.save(os.path.join(dst_dir, name), "JPEG", quality=q, optimize=True)
    # Small videos (trailers, extras) let playback be tried; 0 = none.
    if max_video:
        for root, dirs, files in os.walk(drive):
            dirs[:] = [d for d in dirs if d != ".drivein"]
            for f in files:
                p = os.path.join(root, f)
                if os.path.getsize(p) < max_video * 1024 * 1024:
                    rel = os.path.relpath(p, drive)
                    os.makedirs(os.path.join(out, os.path.dirname(rel)), exist_ok=True)
                    shutil.copy2(p, os.path.join(out, rel))


if __name__ == "__main__":
    main()
