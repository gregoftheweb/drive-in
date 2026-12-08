#!/usr/bin/env python3
"""Build Drive-In's built-in demo library (roku/demo/) from tools/demo/films.json.

The demo is what the app offers when no drive is plugged in: a few public-domain films streamed from
the Internet Archive, so Roku's reviewers (and anyone curious) can see Drive-In work. It reuses
prep's code: frames are grabbed over HTTP, posters use the family-video style, and assemble() writes
library.json. The video paths are full https URLs; the app plays those as they are.

Usage: python3 tools/demo/build.py        (needs ffmpeg, Pillow, numpy and internet)
"""
import json
import shutil
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "prep"))
import drivein_prep as prep  # noqa: E402

OUT = ROOT / "roku" / "demo"


def runtime(archive: str, file: str) -> int:
    with urllib.request.urlopen(f"https://archive.org/metadata/{archive}", timeout=30) as r:
        meta = json.load(r)
    for f in meta.get("files", []):
        if f["name"] == file:
            return int(float(f.get("length", 0)))
    raise SystemExit(f"{archive}: no file {file!r}")


def best_frame(url: str, duration: int, at: float | None):
    """The sharpest of 10 frames from 15–60% of the film, or the one at `at` seconds."""
    if at is not None:
        return prep._grab(url, float(at), prep.DEINT + ",hqdn3d=3:2:4:3")
    best, bt = -2.0, None
    for i in range(10):
        t = duration * (0.15 + 0.05 * i)
        im = prep._grab(url, t)
        if im is not None and (sc := prep.frame_score(im)) > best:
            best, bt = sc, t
    print(f"    frame at {bt:.0f}s")
    return prep._grab(url, bt, prep.DEINT + ",hqdn3d=3:2:4:3") if bt is not None else None


def main() -> int:
    spec = json.loads((Path(__file__).parent / "films.json").read_text())
    vocab = prep.load_vocab()
    if OUT.exists():
        shutil.rmtree(OUT)
    art_dir = OUT / "art"
    movies = []
    for f in spec["films"]:
        print(f["title"])
        bad = [t for t in f["tags"] if t not in vocab]
        if bad:
            raise SystemExit(f"{f['title']}: tags not in prep/tag-vocab.json: {bad}")
        url = f"https://archive.org/download/{f['archive']}/{urllib.parse.quote(f['file'])}"
        k = prep.key_for(f"demo/{f['archive']}")
        dur = runtime(f["archive"], f["file"])
        frame = best_frame(url, dur, f.get("frame"))
        if frame is None:
            raise SystemExit(f"{f['title']}: couldn't grab a frame from {url}")
        poster, _ = prep.home_art(frame, f["title"], str(f["year"]), "public domain", f["year"])
        back = prep.io.BytesIO()
        frame.save(back, "JPEG", quality=88)
        manifest: dict = {}
        art = {kind: prep.save_art(blob, kind, k, art_dir, "demo", manifest).removeprefix(prep.PKG + "/")
               for kind, blob in (("t", poster), ("p", poster), ("b", back.getvalue()))}
        movies.append({
            "k": k, "type": "movie", "title": f["title"], "year": f["year"], "path": url,
            "overview": f["overview"], "tagline": f["tagline"], "runtime": dur, "genres": f["genres"],
            "rating": "", "score": 0, "cast": f["cast"], "director": f["director"],
            "added": int(time.time()), "hd": "", "playable": True, "why": "", "tmdb": 0,
            "thumb": art["t"], "poster": art["p"], "backdrop": art["b"],
            "sort": prep.sort_key(f["title"]), "ft": prep.fold(f["title"]),
            "search": prep.tokens(f["title"], f["year"], f["director"], f["cast"], f["genres"], f["tags"]),
            "tags": f["tags"],
        })
    lib = prep.assemble(movies, [], [], vocab)
    lib["demo"] = True
    (OUT / "library.json").write_text(json.dumps(lib, ensure_ascii=False, separators=(",", ":")))
    size = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    print(f"wrote {OUT.relative_to(ROOT)}: {len(movies)} films, {size // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
