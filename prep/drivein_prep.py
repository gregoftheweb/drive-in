#!/usr/bin/env python3
"""Drive-In prep: build the .drivein package on a movie/TV USB drive.

Usage:
    drivein_prep.py /run/media/$USER/MOVIES            # scan, fetch, build, report
    drivein_prep.py DRIVE --offline                   # no TMDB: names from files only
    drivein_prep.py DRIVE --report                    # just reprint the last report
    drivein_prep.py DRIVE --convert-home --originals DIR   # convert family videos first

Reads Plex-style folders:
    Movies/Title (Year)/Title (Year).mkv   or   Movies/Title (Year).mkv
    TV Shows/Show (Year)/Season 01/Show - S01E01 - Name.mkv
    Home Videos/2001.06 - Summer at the lake.mp4      (shown as "Family Videos")

Writes DRIVE/.drivein/ (library.json, art/, cache/, report.txt). It never renames, moves or
deletes videos; the one exception is --convert-home, which replaces family videos the Roku can't
play and moves each original to --originals. Fixes go in DRIVE/.drivein/overrides.json (see README).

This script is the deterministic engine. Fixing names, matching episodes and choosing overrides is
done with the drive's owner, ideally with a local AI assistant following AI-PREP-BRIEF.md.

TMDB key: env TMDB_API_KEY, or the file ~/.config/drivein/tmdb_key (v3 key or v4 token).
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

SCHEMA = 3                       # 2: + home (family videos); 3: + tags (item "tags", "tagfam", "tagindex")
PKG = ".drivein"
VIDEO_EXT = {".mp4", ".m4v", ".mov", ".mkv", ".avi", ".wmv", ".mpg", ".mpeg", ".ts", ".m2ts", ".webm", ".flv"}
MOVIE_DIRS = {"movies", "films", "movie"}
TV_DIRS = {"tv shows", "tv", "shows", "series", "tv series", "television"}
EXTRA_DIRS = {"extras", "featurettes", "behind the scenes", "deleted scenes", "interviews", "scenes",
              "shorts", "trailers", "other", "samples", "sample"}
EXTRA_SUFFIX = re.compile(r"-(trailer|sample|featurette|behindthescenes|deleted|interview|scene|short|other)$", re.I)
HOME_DIRS = {"home videos", "home movies", "family videos", "family movies"}

# Art sizes (w, h). Grid thumbs are small so a grid of hundreds scrolls smoothly on the box.
ART = {"t": (200, 300), "p": (400, 600), "b": (1280, 720), "e": (400, 225)}
TMDB_IMG = {"t": "w342", "p": "w500", "b": "w1280", "e": "w300"}

# Roku playback support (see Docs/01-design.md).
OK_CONTAINERS = {"mov,mp4,m4a,3gp,3g2,mj2", "matroska,webm"}
OK_VIDEO = {"h264", "hevc", "vp9", "av1"}
NEWER_VIDEO = {"hevc": "HEVC needs a 4K-capable Roku", "av1": "AV1 needs a recent Roku", "vp9": "VP9 needs a 4K-capable Roku"}
OK_AUDIO = {"aac", "ac3", "eac3", "mp3", "flac", "alac", "opus", "vorbis", "pcm_s16le", "mp2"}
MP4 = "mov,mp4,m4a,3gp,3g2,mj2"
# Seen on a Roku Ultra (2026-12): Opus audio in an MP4 is silent/doesn't play. Vorbis in MP4 is non-standard too.
NOT_IN_MP4_AUDIO = {"opus", "vorbis"}
PASSTHRU_AUDIO = {"dts": "DTS audio only plays through a receiver", "truehd": "TrueHD audio only plays through a receiver"}

YEAR_PAREN = re.compile(r"^(?P<title>.*?)\s*\((?P<year>(?:19|20)\d{2})\)")
YEAR_LOOSE = re.compile(r"^(?P<title>.*?)[\s._\-\[(]+(?P<year>(?:19|20)\d{2})(?:[\s._\-\])]|$)")
ID_TAG = re.compile(r"[\[{](?P<kind>tmdb|tmdbid|imdb|tvdb)[-=](?P<id>[\w]+)[\]}]", re.I)
SXXEXX = re.compile(r"[Ss](?P<s>\d{1,2})[\s._-]*[Ee](?P<e>\d{1,3})(?:[\s._-]*-?[Ee]?(?P<e2>\d{1,3}))?")
NXNN = re.compile(r"\b(?P<s>\d{1,2})x(?P<e>\d{2,3})\b")
SEASON_DIR = re.compile(r"^(?:season|series|s)[\s._-]*(?P<n>\d{1,2})$", re.I)
LEADING_ARTICLE = re.compile(r"^(the|a|an)\s+", re.I)


# ---------------------------------------------------------------- text helpers

def fold(s: str) -> str:
    """Lowercase, strip accents and punctuation: 'Amélie' -> 'amelie', 'Spider-Man' -> 'spiderman'."""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = s.replace("&", " and ")
    s = re.sub(r"['’.\-]", "", s)          # spider-man -> spiderman, o'brien -> obrien
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def tidy(s: str | None) -> str:
    """Collapse runs of whitespace (TMDB text has double spaces and stray newlines)."""
    return re.sub(r"\s+", " ", s or "").strip()


def sort_key(title: str) -> str:
    return fold(LEADING_ARTICLE.sub("", title.strip()))


def letter_of(sk: str) -> str:
    c = sk[:1].upper()
    return c if "A" <= c <= "Z" else "#"


def clean_name(s: str) -> str:
    s = ID_TAG.sub("", s)
    if " " not in s.strip():                 # scene style: The.Big.Lebowski
        s = s.replace(".", " ").replace("_", " ")
    return re.sub(r"\s+", " ", s).strip(" -._")


def parse_title_year(name: str) -> tuple[str, int | None, str | None]:
    """'Heat (1995) {tmdb-949}' -> ('Heat', 1995, '949')."""
    tag = ID_TAG.search(name)
    tmdb = tag.group("id") if tag and tag.group("kind").lower().startswith("tmdb") else None
    base = ID_TAG.sub("", name).strip()
    m = YEAR_PAREN.match(base) or YEAR_LOOSE.match(base.replace(".", " ").replace("_", " "))
    if m and m.group("title").strip():
        return clean_name(m.group("title")), int(m.group("year")), tmdb
    return clean_name(base), None, tmdb


def key_for(rel: str) -> str:
    return hashlib.sha1(rel.encode()).hexdigest()[:12]


def fmt_rel(p: Path, root: Path) -> str:
    return p.relative_to(root).as_posix()


# ---------------------------------------------------------------- scanning

@dataclass
class MovieFile:
    rel: str
    title: str
    year: int | None
    tmdb_hint: str | None
    size: int
    mtime: float


@dataclass
class EpisodeFile:
    rel: str
    season: int
    episode: int
    episode_end: int | None
    size: int
    mtime: float


@dataclass
class ShowDir:
    rel: str
    title: str
    year: int | None
    tmdb_hint: str | None
    episodes: list[EpisodeFile] = field(default_factory=list)
    unnamed: list[str] = field(default_factory=list)   # files with no SxxEyy


def is_video(p: Path) -> bool:
    return p.is_file() and p.suffix.lower() in VIDEO_EXT and not p.name.startswith(".")


def is_extra(p: Path, top: Path) -> bool:
    parts = [x.lower() for x in p.relative_to(top).parts[:-1]]
    return any(x in EXTRA_DIRS for x in parts) or bool(EXTRA_SUFFIX.search(p.stem))


def find_roots(drive: Path) -> tuple[list[Path], list[Path]]:
    movies, tv = [], []
    for d in sorted(drive.iterdir()):
        if not d.is_dir() or d.name.startswith("."):
            continue
        n = d.name.lower()
        if n in MOVIE_DIRS:
            movies.append(d)
        elif n in TV_DIRS:
            tv.append(d)
    return movies, tv


def find_home_roots(drive: Path) -> list[Path]:
    return [d for d in sorted(drive.iterdir())
            if d.is_dir() and not d.name.startswith(".") and d.name.lower() in HOME_DIRS]


def scan_movies(root: Path, drive: Path, problems: list) -> list[MovieFile]:
    out = []
    for p in sorted(root.rglob("*")):
        if any(x.startswith(".") for x in p.relative_to(root).parts) or not is_video(p) or is_extra(p, root):
            continue
        title, year, hint = parse_title_year(p.stem)
        if p.parent != root:                       # Movies/Title (Year)/file: folder name wins
            ft, fy, fh = parse_title_year(p.parent.name)
            if fy or not year:
                title, year = ft, fy or year
            hint = hint or fh
        st = p.stat()
        out.append(MovieFile(fmt_rel(p, drive), title, year, hint, st.st_size, st.st_mtime))
    return out


def scan_tv(root: Path, drive: Path, problems: list) -> list[ShowDir]:
    shows = []
    for sd in sorted(d for d in root.iterdir() if d.is_dir() and not d.name.startswith(".")):
        title, year, hint = parse_title_year(sd.name)
        show = ShowDir(fmt_rel(sd, drive), title, year, hint)
        for p in sorted(sd.rglob("*")):
            if any(x.startswith(".") for x in p.relative_to(sd).parts) or not is_video(p) or is_extra(p, sd):
                continue
            st = p.stat()
            m = SXXEXX.search(p.stem) or NXNN.search(p.stem)
            season = None
            for part in p.relative_to(sd).parts[:-1]:
                sm = SEASON_DIR.match(part.strip())
                if sm:
                    season = int(sm.group("n"))
                elif part.strip().lower() == "specials":
                    season = 0
            if not m:
                show.unnamed.append(fmt_rel(p, drive))
                problems.append(("naming", fmt_rel(p, drive), "no S01E02 episode number; left out"))
                continue
            s = int(m.group("s"))
            if season is not None and season != s:
                problems.append(("naming", fmt_rel(p, drive), f"in Season {season} folder but named S{s:02d}"))
            e2 = m.groupdict().get("e2")
            show.episodes.append(EpisodeFile(fmt_rel(p, drive), s, int(m.group("e")),
                                             int(e2) if e2 else None, st.st_size, st.st_mtime))
        seen, keep = {}, []
        for ep in show.episodes:
            k = (ep.season, ep.episode)
            if k in seen:
                problems.append(("duplicate", ep.rel, f"same S{k[0]:02d}E{k[1]:02d} as {seen[k]}; left out"))
                continue
            seen[k] = ep.rel
            keep.append(ep)
        show.episodes = keep
        if show.episodes:
            shows.append(show)
        elif not show.unnamed:
            problems.append(("naming", show.rel, "show folder has no video files"))
    return shows


# ---------------------------------------------------------------- home videos: names and dates
# Home videos are named by people, not by a scene convention. Prep reads a date and a title
# from the name and never renames anything (rules in README, "Family Videos").

MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
_D = r"(?P<y{n}>(?:19|20)\d{{2}})(?:\s?\.(?P<m{n}>\d{{1,2}})(?:\.(?P<d{n}>\d{{1,2}}))?|-(?P<mon{n}>[A-Za-z]{{3,9}})(?=[\s._-]))?"
HOME_LEAD = re.compile(r"^\s*" + _D.format(n=1) + r"(?:\s*-\s*" + _D.format(n=2) + r")?(?![\d])")
HOME_TAIL_YY = re.compile(r"-(?P<yy>\d{1,2})$")           # "Wedding Dancing-15" -> 2015
HOME_ANY_YEAR = re.compile(r"(?<!\d)((?:19|20)\d{2})(?!\d)")
HOME_JUNK = re.compile(r"\s*\(\d\)\s*$|\s*-?\s*\bconverted\b\s*$", re.I)


def _date_parts(m: re.Match, n: int) -> tuple[int, int, int] | None:
    y = m.group(f"y{n}")
    if not y:
        return None
    mo = m.group(f"m{n}")
    mon = m.group(f"mon{n}")
    month = int(mo) if mo else MONTHS.get((mon or "")[:3].lower(), 0)
    if not 1 <= month <= 12:
        month = 0
    day = int(m.group(f"d{n}") or 0) if month else 0
    if not 1 <= day <= 31:
        day = 0
    return int(y), month, day


def fmt_date(t: tuple[int, int, int] | None) -> str:
    if not t:
        return ""
    y, mo, d = t
    return f"{y}" + (f".{mo:02d}" if mo else "") + (f".{d:02d}" if mo and d else "")


def short_range(start, end) -> str:
    """Poster-width date: '2001.08–11' for a range inside one year, else 'start–end'."""
    a = fmt_date(start)
    if not end:
        return a
    b = fmt_date(end)
    if start and end[0] == start[0] and end[1] and start[1]:
        b = b[5:]
    return f"{a}–{b}"


def parse_home_name(stem: str) -> dict:
    """'2001.06-2001.07  Family Summer' -> title "Family Summer", date (2001,6,0), end (2001,7,0).
    Leading date wins; a trailing -NN on a dated name is a disc/chapter number and is dropped; on an undated
    name a trailing -N/-NN means 20NN; otherwise any full year in the name."""
    name = HOME_JUNK.sub("", stem.strip())
    start = end = None
    m = HOME_LEAD.match(name)
    if m:
        start, end = _date_parts(m, 1), _date_parts(m, 2)
        rest = name[m.end():]
        rest = HOME_TAIL_YY.sub("", rest.rstrip())
    else:
        rest = name
        t = HOME_TAIL_YY.search(rest.rstrip())
        if t:
            start = (2000 + int(t.group("yy")), 0, 0)
            rest = rest.rstrip()[:t.start()]
            rest = re.sub(rf"[\s\-_.]*\b{start[0]}\s*$", "", rest)      # "Interview  2017-17"
        else:
            y = HOME_ANY_YEAR.search(rest)
            if y:
                start = (int(y.group(1)), 0, 0)
    if end and start and end <= start:
        end = None
    title = re.sub(r"\s+", " ", HOME_JUNK.sub("", rest)).strip(" -._,")
    return {"title": title, "start": start, "end": end}


@dataclass
class HomeFile:
    rel: str
    title: str
    start: tuple[int, int, int] | None
    end: tuple[int, int, int] | None
    collection: str
    size: int
    mtime: float


def scan_home(root: Path, drive: Path) -> list[HomeFile]:
    out = []
    for p in sorted(root.rglob("*")):
        if any(x.startswith(".") for x in p.relative_to(root).parts) or not is_video(p):
            continue
        parts = p.relative_to(root).parts
        info = parse_home_name(p.stem)
        st = p.stat()
        out.append(HomeFile(fmt_rel(p, drive), info["title"] or p.stem, info["start"], info["end"],
                            parts[0] if len(parts) > 1 else "", st.st_size, st.st_mtime))
    return out


def same_file_prefix(a: Path, b: Path, n: int = 1 << 20) -> bool:
    """Cheap duplicate test for equal-size files: first and last MB match."""
    with a.open("rb") as fa, b.open("rb") as fb:
        if fa.read(n) != fb.read(n):
            return False
        size = a.stat().st_size
        fa.seek(max(0, size - n))
        fb.seek(max(0, size - n))
        return fa.read(n) == fb.read(n)


# ---------------------------------------------------------------- home videos: line-art posters

HOME_ART_STYLE = "colour-ink1"    # bump to regenerate every home-video poster
DECADE_ACCENTS = [(0x23, 0xC8, 0xFF), (0xFF, 0x87, 0x00), (0xFF, 0x32, 0x45), (0x68, 0xDC, 0x45)]   # tron, mclaren, ferrari, lambo
MIDNIGHT, ICE, STEEL = (10, 13, 18), (233, 238, 245), (134, 146, 163)
FONT_DIR = Path(__file__).resolve().parent.parent / "roku" / "fonts"
DEINT = "yadif=0:-1:0,scale=trunc(iw*sar/2)*2:ih,setsar=1"


def _grab(path: Path, t: float, vf: str = DEINT):
    from PIL import Image
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(path), "-frames:v", "1", "-vf", vf,
                        "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True, timeout=120)
    try:
        return Image.open(io.BytesIO(r.stdout)).convert("RGB") if r.stdout else None
    except Exception:
        return None


def frame_score(im) -> float:
    """Sharp, well-exposed frames score high; black, blown-out and blurry ones low."""
    import numpy as np
    g = np.asarray(im.convert("L").resize((320, max(1, 320 * im.height // im.width))), np.float32)
    if g.mean() < 35 or g.mean() > 225:
        return -1.0
    lap = g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
    return float(lap.var() ** 0.5 * min(1.0, g.std() / 40))


def grab_frame(path: Path, duration: float, at: float | None = None):
    """The sharpest of 12 frames spread from 0:20 to 4:00 (15–85% for clips under 2 min), lightly denoised.
    `at` (seconds, from the "frame" override) skips the search."""
    import numpy as np
    if at is not None:
        return _grab(path, float(at), DEINT + ",hqdn3d=3:2:4:3")
    lo, hi = (20.0, min(duration * 0.6, 240.0)) if duration >= 120 else (duration * 0.15, duration * 0.85)
    best, bt = -2.0, None
    for t in np.linspace(lo, max(lo, hi), 12):
        im = _grab(path, float(t))
        if im is not None and (sc := frame_score(im)) > best:
            best, bt = sc, float(t)
    if bt is None:
        return None
    return _grab(path, bt, DEINT + ",hqdn3d=3:2:4:3")


def _gblur(a, s: float):
    import numpy as np
    r = max(1, int(3 * s))
    x = np.arange(-r, r + 1)
    k = np.exp(-x * x / (2 * s * s))
    k /= k.sum()
    a = np.pad(a, r, mode="edge")
    a = np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), 0, a)
    return np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), 1, a)


def ink_edges(im, width: int = 1200):
    """The frame in its own colours with sharp ink edge lines (XDoG) drawn on top."""
    import numpy as np
    from PIL import Image, ImageFilter
    im = im.resize((width, max(1, im.height * width // im.width)), Image.Resampling.LANCZOS)
    col = np.asarray(im, np.float32)
    g = col.mean(2) / 255
    d = _gblur(g, 1.2) - 0.985 * _gblur(g, 1.2 * 1.6)
    lines = np.clip(np.where(d >= 0, 1.0, 1 + np.tanh(40 * d)), 0, 1)
    lines = np.asarray(Image.fromarray((lines * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(3)), np.float32) / 255
    ink = np.array([20, 22, 28], np.float32)
    return Image.fromarray((col * lines[..., None] + ink * (1 - lines[..., None])).astype(np.uint8))


def _font(bold: bool, size: int):
    from PIL import ImageFont
    f = FONT_DIR / ("JetBrainsMono-Bold.ttf" if bold else "JetBrainsMono-Regular.ttf")
    try:
        return ImageFont.truetype(str(f), size)
    except OSError:
        return ImageFont.load_default()


def _wrap(draw, text: str, font, width: int, lines: int) -> list[str]:
    out, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= width:
            cur = t
        else:
            if cur:
                out.append(cur)
            cur = w
            if len(out) == lines:
                break
    if cur and len(out) < lines:
        out.append(cur)
    if len(out) == lines and " ".join(out) != text:
        while out[-1] and draw.textlength(out[-1] + "…", font=font) > width:
            out[-1] = out[-1][:-1]
        out[-1] = out[-1].rstrip() + "…"
    return out


def home_art(frame, title: str, date: str, collection: str, year: int) -> tuple[bytes, bytes]:
    """(poster 800×1200, backdrop 1280×720) JPEG bytes: the line-art frame, plus a date/title band on the poster."""
    from PIL import Image, ImageDraw, ImageOps
    art = ink_edges(frame)
    accent = DECADE_ACCENTS[(year // 10) % 4] if year else STEEL
    # poster: art on top, Midnight band with date + title
    W, H, band = 800, 1200, 290
    poster = Image.new("RGB", (W, H), MIDNIGHT)
    top = ImageOps.fit(art, (W, H - band), Image.Resampling.LANCZOS, centering=(0.5, 0.45))
    poster.paste(top, (0, 0))
    d = ImageDraw.Draw(poster)
    d.rectangle([0, H - band, W, H - band + 7], fill=accent)
    d.text((48, H - band + 34), date or "undated", font=_font(True, 76), fill=accent if date else STEEL)
    y = H - band + 140
    for line in _wrap(d, title, _font(False, 38), W - 96, 2):
        d.text((48, y), line, font=_font(False, 38), fill=ICE)
        y += 50
    if collection:
        d.text((48, H - 44), collection.lower(), font=_font(False, 26), fill=STEEL)
    back = ImageOps.fit(art, (1280, 720), Image.Resampling.LANCZOS)
    out = []
    for im in (poster, back):
        b = io.BytesIO()
        im.save(b, "JPEG", quality=88)
        out.append(b.getvalue())
    return out[0], out[1]


# ---------------------------------------------------------------- home videos: conversion

def needs_convert(info: dict, ext: str) -> bool:
    """Home videos must play on any Roku: MP4/MKV, H.264, audio the box decodes."""
    ok, _ = playability(info, ext)
    return not ok or info.get("video") != "h264"


def rekey_override(drive: Path, old: str, new: str) -> None:
    """A converted file changes extension (.MOV -> .mp4); move its override to the new name."""
    if old == new:
        return
    f = drive / PKG / "overrides.json"
    if not f.exists():
        return
    ov = json.loads(f.read_text())
    if old in ov and new not in ov:
        ov = {(new if k == old else k): v for k, v in ov.items()}
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(ov, indent=2, ensure_ascii=False) + "\n")
        tmp.replace(f)


def convert_home(drive: Path, originals: Path) -> int:
    """Re-encode home videos that need it to MP4 H.264/AAC beside the original, verify, then move the
    original to ORIGINALS/<same path>. Never deletes anything. Returns the number of failures."""
    import shutil
    fails = 0
    for root in find_home_roots(drive):
        for hf in scan_home(root, drive):
            src = drive / hf.rel
            info = probe(src, {})
            if not needs_convert(info, src.suffix.lower()):
                continue
            dst = src.with_suffix(".mp4")
            if dst != src and dst.exists():
                print(f"  skip {hf.rel}: {dst.name} already exists")
                fails += 1
                continue
            free = shutil.disk_usage(drive).free
            if free < src.stat().st_size * 1.3 + 300e6:
                print(f"  stop: not enough free space on the drive for {hf.rel} ({free / 1e9:.1f} GB free)")
                return fails + 1
            vs = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                 "stream=codec_name,pix_fmt", "-of", "csv=p=0", str(src)], capture_output=True, text=True).stdout.strip()
            copy_video = vs.startswith("h264,yuv420p")
            aud = info.get("audio") or []
            vopt = ["-c:v", "copy"] if copy_video else ["-c:v", "libx264", "-preset", "fast", "-crf", "20",
                                                        "-pix_fmt", "yuv420p", "-profile:v", "high"]
            aopt = ["-c:a", "copy"] if aud and aud[0] in ("aac", "ac3", "mp3") else ["-c:a", "aac", "-b:a", "160k"]
            tmp = src.with_name(f".{src.stem}.drivein-convert.mp4")
            print(f"  {time.strftime('%H:%M')} {hf.rel}  ({info.get('video')}/{','.join(aud)} -> "
                  f"{'h264 copy' if copy_video else 'h264'}/{'copy' if aopt[1] == 'copy' else 'aac'})", flush=True)
            r = subprocess.run(["nice", "-n", "10", "ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(src),
                                "-map", "0:v:0", "-map", "0:a?", *vopt, *aopt, "-movflags", "+faststart", str(tmp)])
            new = probe(tmp, {}) if tmp.exists() else {}
            if r.returncode or new.get("video") != "h264" or abs(new.get("duration", 0) - info.get("duration", 0)) > 2:
                print(f"     FAILED (ffmpeg {r.returncode}, {new.get('video')}, {new.get('duration')}s vs {info.get('duration')}s); "
                      f"original untouched")
                tmp.unlink(missing_ok=True)
                fails += 1
                continue
            keep = originals / hf.rel
            keep.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(keep))
            tmp.replace(dst)
            rekey_override(drive, hf.rel, fmt_rel(dst, drive))
            print(f"     done: {keep.stat().st_size / 1e6:.0f} MB -> {dst.stat().st_size / 1e6:.0f} MB; original in {keep.parent}")
    return fails


# ---------------------------------------------------------------- ffprobe

def probe(path: Path, cache: dict) -> dict:
    st = path.stat()
    ck = f"{path}|{st.st_size}|{int(st.st_mtime)}"
    if ck in cache:
        return cache[ck]
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
                           capture_output=True, text=True, timeout=60)
        data = json.loads(r.stdout or "{}")
    except (subprocess.TimeoutExpired, json.JSONDecodeError, OSError):
        data = {}
    fmt = data.get("format", {})
    streams = data.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video" and s.get("disposition", {}).get("attached_pic") != 1), {})
    auds = [s.get("codec_name", "") for s in streams if s.get("codec_type") == "audio"]
    subs = [s.get("codec_name", "") for s in streams if s.get("codec_type") == "subtitle"]
    info = {
        "container": fmt.get("format_name", ""),
        "duration": int(float(fmt.get("duration", 0) or 0)),
        "video": v.get("codec_name", ""),
        "height": v.get("height", 0),
        "audio": auds,
        "subs": subs,
    }
    cache[ck] = info
    return info


def playability(info: dict, ext: str) -> tuple[bool, str]:
    """(plays, note). note is empty when fine, a reason or a caveat otherwise."""
    if not info.get("container"):
        return False, "ffprobe could not read the file"
    if info["container"] not in OK_CONTAINERS or ext in (".avi", ".wmv", ".flv", ".mpg", ".mpeg"):
        return False, f"{ext[1:].upper()} files don't play on Roku (remux to MKV/MP4)"
    vc = info["video"]
    if vc not in OK_VIDEO:
        return False, f"{vc or 'unknown'} video doesn't play on Roku (re-encode to H.264/HEVC)"
    notes = []
    if vc in NEWER_VIDEO:
        notes.append(NEWER_VIDEO[vc])
    auds = info["audio"]
    if info["container"] == MP4 and auds and all(a in NOT_IN_MP4_AUDIO for a in auds):
        return False, f"{auds[0].capitalize()} audio in an MP4 doesn't play on Roku (fix the audio: tools/reencode.sh)"
    if auds and not any(a in OK_AUDIO for a in auds):
        a = auds[0]
        return False, PASSTHRU_AUDIO.get(a, f"{a} audio doesn't play on Roku") + " (add an AAC/AC3 track)"
    return True, "; ".join(notes)


# ---------------------------------------------------------------- TMDB

class Tmdb:
    API = "https://api.themoviedb.org/3"
    IMG = "https://image.tmdb.org/t/p/"

    def __init__(self, key: str, cache_dir: Path):
        self.key = key.strip()
        self.bearer = len(self.key) > 40         # v4 read token vs v3 api key
        self.cache_dir = cache_dir
        cache_dir.mkdir(parents=True, exist_ok=True)
        self.calls = 0

    def get(self, path: str, **params) -> dict | None:
        params = {k: v for k, v in params.items() if v not in (None, "")}
        params.setdefault("language", "en-US")
        q = urllib.parse.urlencode(sorted(params.items()))
        cf = self.cache_dir / (hashlib.sha1(f"{path}?{q}".encode()).hexdigest() + ".json")
        if cf.exists() and time.time() - cf.stat().st_mtime < 90 * 86400:
            return json.loads(cf.read_text())
        url = f"{self.API}{path}?{q}"
        headers = {"Accept": "application/json", "User-Agent": "drivein-prep/1"}
        if self.bearer:
            headers["Authorization"] = f"Bearer {self.key}"
        else:
            url += f"&api_key={urllib.parse.quote(self.key)}"
        for attempt in range(4):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as r:
                    data = json.load(r)
                self.calls += 1
                cf.write_text(json.dumps(data))
                return data
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return None
                if e.code == 401:
                    sys.exit("TMDB rejected the key (401). Check TMDB_API_KEY / ~/.config/drivein/tmdb_key")
                if e.code == 429:
                    time.sleep(2 + attempt * 2)
                    continue
                raise
            except urllib.error.URLError:
                time.sleep(1 + attempt)
        return None

    def image(self, tmdb_path: str | None, size: str) -> bytes | None:
        if not tmdb_path:
            return None
        cf = self.cache_dir / "img" / f"{size}{tmdb_path.replace('/', '_')}"
        if cf.exists():
            return cf.read_bytes()
        cf.parent.mkdir(exist_ok=True)
        try:
            with urllib.request.urlopen(urllib.request.Request(self.IMG + size + tmdb_path,
                                                               headers={"User-Agent": "drivein-prep/1"}), timeout=30) as r:
                b = r.read()
        except urllib.error.URLError:
            return None
        cf.write_bytes(b)
        return b


def pick(results: list[dict], title: str, year: int | None, tkey: str, dkey: str) -> tuple[dict | None, str]:
    """Choose a search result. Returns (result, '' if confident else why unsure)."""
    if not results:
        return None, ""
    want = fold(title)

    def ry(r):
        d = r.get(dkey) or ""
        return int(d[:4]) if d[:4].isdigit() else None

    def names(r):
        return {fold(r.get(tkey, "")), fold(r.get("original_" + tkey, "") or r.get("original_name", ""))}

    exact = [r for r in results if want in names(r)]
    if year:
        for r in exact:
            if ry(r) == year:
                return r, ""
        for r in exact:
            if ry(r) and abs(ry(r) - year) <= 1:
                return r, ""
        near = [r for r in results if ry(r) and abs(ry(r) - year) <= 1]
        if near:
            r = near[0]
            return r, f'title differs: picked "{r.get(tkey)}" ({ry(r)})'
        r = (exact or results)[0]
        return r, f'year differs: picked "{r.get(tkey)}" ({ry(r) or "?"}) for {year}'
    if exact:
        r = max(exact, key=lambda r: r.get("popularity", 0))
        others = len(exact) - 1
        return r, (f'no year in name; picked {ry(r) or "?"} of {others + 1} "{r.get(tkey)}"' if others
                   else f'no year in name; picked "{r.get(tkey)}" ({ry(r) or "?"})')
    r = results[0]
    return r, f'no year in name; picked "{r.get(tkey)}" ({ry(r) or "?"})'


def query_variants(title: str) -> list[str]:
    """'James Bond - The World Is Not Enough' -> [itself, 'James Bond The World...', 'The World Is Not Enough', 'James Bond']."""
    out = [title]
    if " - " in title:
        parts = [p.strip() for p in title.split(" - ") if p.strip()]
        parts = [p for p in parts if not p.isdigit()]          # 'Harry Potter - 1 - ...'

        out.append(" ".join(parts))
        out.extend(reversed(parts))
    return list(dict.fromkeys(out))


def search(tmdb: "Tmdb", kind: str, title: str, year: int | None, tkey: str, dkey: str):
    """Search with fallbacks. Returns (result | None, unsure-reason)."""
    ykey = "year" if kind == "movie" else "first_air_date_year"
    for q in query_variants(title):
        for y in ([year, None] if year else [None]):
            res = (tmdb.get(f"/search/{kind}", query=q, **{ykey: y}) or {}).get("results", [])
            if not res:
                continue
            r, unsure = pick(res, q, year, tkey, dkey)
            if q != title:
                unsure = f'matched on "{q}": picked "{r.get(tkey)}" ({(r.get(dkey) or "?")[:4]})'
            return r, unsure
    return None, ""


def us_cert_movie(d: dict) -> str:
    for c in d.get("release_dates", {}).get("results", []):
        if c.get("iso_3166_1") == "US":
            for rd in c.get("release_dates", []):
                if rd.get("certification"):
                    return rd["certification"]
    return ""


def us_cert_tv(d: dict) -> str:
    for c in d.get("content_ratings", {}).get("results", []):
        if c.get("iso_3166_1") == "US":
            return c.get("rating", "")
    return ""


# ---------------------------------------------------------------- art

def save_art(blob: bytes | None, kind: str, key: str, art_dir: Path, src_id: str, manifest: dict) -> str:
    """Resize to exact size (cover crop) and write art/<kind>/<key>.jpg. Returns rel path or ''."""
    out = art_dir / kind / f"{key}.jpg"
    rel = f"{PKG}/art/{kind}/{key}.jpg"
    mk = f"{kind}/{key}"
    if blob is None:
        if manifest.get(mk) and out.exists():
            return rel
        return ""
    if manifest.get(mk) == src_id and out.exists():
        return rel
    from PIL import Image, ImageOps
    w, h = ART[kind]
    try:
        im = Image.open(io.BytesIO(blob)).convert("RGB")
    except Exception:
        return ""
    im = ImageOps.fit(im, (w, h), Image.Resampling.LANCZOS, centering=(0.5, 0.3 if kind in "tp" else 0.5))
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    im.save(tmp, "JPEG", quality=84, optimize=True, progressive=False)
    tmp.replace(out)
    manifest[mk] = src_id
    return rel


def local_art(drive: Path, rel: str | None) -> tuple[bytes | None, str]:
    if not rel:
        return None, ""
    p = drive / rel
    if p.exists():
        return p.read_bytes(), f"file:{rel}:{int(p.stat().st_mtime)}"
    return None, ""


def folder_art(drive: Path, video_rel: str, names: tuple[str, ...]) -> str | None:
    """Plex-style poster.jpg / fanart.jpg next to the video."""
    d = (drive / video_rel).parent
    for n in names:
        for ext in (".jpg", ".jpeg", ".png"):
            p = d / f"{n}{ext}"
            if p.exists():
                return fmt_rel(p, drive)
    return None


# ---------------------------------------------------------------- tags

VOCAB_FILE = Path(__file__).with_name("tag-vocab.json")


def load_vocab(path: Path = VOCAB_FILE) -> dict[str, str]:
    """The approved tag list as {tag: family}."""
    v = json.loads(path.read_text())
    return {t["tag"]: f["family"] for f in v["families"] for t in f["tags"]}


def apply_tags(tags: dict, items: list[dict], vocab: dict[str, str], problems: list) -> None:
    """Put each item's approved tags on it (in list order) and into its search words.

    tags.json is written by the owner's AI and is only ever read here. Keys are the same paths as
    overrides.json. A tag that isn't in the list, or a key that matches nothing, goes in the report.
    """
    by_path = {it["path"]: it for it in items}
    for key, want in tags.items():
        if key.startswith("_"):
            continue
        it = by_path.get(key)
        if it is None:
            problems.append(("tags", key, "tagged, but no movie or show has this path (typo or moved?)"))
            continue
        if not isinstance(want, list):
            problems.append(("tags", key, "tags must be a list"))
            continue
        bad = [t for t in want if t not in vocab]
        if bad:
            problems.append(("tags", key, "not in the tag list: " + ", ".join(map(str, bad))))
        good = list(dict.fromkeys(t for t in want if t in vocab))
        if good:
            it["tags"] = good
            it["search"] = tokens(it["search"], good)


def tag_index(movies: list[dict], shows: list[dict]) -> dict:
    """{tag: {"items": [[kind, i], ...] in A–Z order, "letters": {letter: first position}}}.
    movies and shows must already be sorted; the app draws a tag's grid and home rows from this."""
    both = [("movie", i, m) for i, m in enumerate(movies)] + [("show", i, s) for i, s in enumerate(shows)]
    both.sort(key=lambda x: (x[2]["sort"], x[2]["year"] or 0))
    out: dict[str, dict] = {}
    for kind, i, it in both:
        for t in it.get("tags", []):
            e = out.setdefault(t, {"items": [], "letters": {}})
            e["letters"].setdefault(letter_of(it["sort"]), len(e["items"]))
            e["items"].append([kind, i])
    return dict(sorted(out.items()))


# ---------------------------------------------------------------- build

def tokens(*parts) -> str:
    words = []
    for p in parts:
        if isinstance(p, (list, tuple)):
            for x in p:
                words.extend(fold(str(x)).split())
        elif p:
            words.extend(fold(str(p)).split())
    seen, out = set(), []
    for w in words:
        if w not in seen:
            seen.add(w)
            out.append(w)
    return " ".join(out)


def assemble(movies: list[dict], shows: list[dict], home: list[dict], vocab: dict[str, str]) -> dict:
    """library.json from finished items: sorts them and adds letters, home rows, genres and the tag index.
    Also used by tools/demo/build.py for the built-in demo library."""
    movies.sort(key=lambda m: (m["sort"], m["year"]))
    shows.sort(key=lambda s: (s["sort"], s["year"]))

    def letters(items):
        out = {}
        for i, it in enumerate(items):
            out.setdefault(letter_of(it["sort"]), i)
        return out

    genre_count: dict[str, int] = {}
    for m in movies:
        for g in m["genres"]:
            genre_count[g] = genre_count.get(g, 0) + 1
    def decades(items):
        out = {}
        for i, it in enumerate(items):
            out.setdefault(f"{it['year'] // 10 * 10}" if it["year"] else "?", i)
        return out

    rows = []
    recent = sorted(range(len(movies)), key=lambda i: -movies[i]["added"])[:28]
    if recent:
        rows.append({"title": "recently added", "type": "movie", "items": recent})
    recent_tv = sorted(range(len(shows)), key=lambda i: -shows[i]["added"])[:28]
    if recent_tv:
        rows.append({"title": "tv shows", "type": "show", "items": recent_tv})
    if home:
        dated = [i for i, h in enumerate(home) if h["year"]]
        step = max(1, len(dated) / 28)
        pick = [dated[int(j * step)] for j in range(min(28, len(dated)))]
        rows.append({"title": "family videos", "type": "home", "items": pick, "total": len(home)})
        for col in sorted({h["collection"] for h in home if h["collection"]}):
            rows.append({"title": col.lower(), "type": "home",
                         "items": [i for i, h in enumerate(home) if h["collection"] == col]})
    for g, _ in sorted(genre_count.items(), key=lambda kv: -kv[1])[:6]:
        idx = [i for i, m in enumerate(movies) if g in m["genres"]]
        idx.sort(key=lambda i: -movies[i]["score"])
        rows.append({"title": g.lower(), "type": "movie", "items": idx[:28], "total": len(idx)})

    lib = {
        "schema": SCHEMA,
        "built": time.strftime("%Y-%m-%d %H:%M"),
        "counts": {"movies": len(movies), "shows": len(shows),
                   "episodes": sum(s["count"] for s in shows), "home": len(home)},
        "movies": movies,
        "shows": shows,
        "home": home,
        "letters": {"movie": letters(movies), "show": letters(shows), "home": decades(home)},
        "rows": rows,
        "genres": sorted(genre_count),
        "tagfam": {t: vocab[t] for t in sorted({t for it in movies + shows for t in it.get("tags", [])})},
        "tagindex": tag_index(movies, shows),
    }
    return lib


def build(drive: Path, offline: bool, key: str | None, verbose: bool) -> int:
    pkg = drive / PKG
    pkg.mkdir(exist_ok=True)
    art_dir = pkg / "art"
    cache_dir = pkg / "cache"
    cache_dir.mkdir(exist_ok=True)

    ov_path = pkg / "overrides.json"
    if not ov_path.exists():
        ov_path.write_text(json.dumps({"_help": "See Drive-In prep README. Key = file or show folder path from the report.",
                                       "Movies/Example (1999)/Example (1999).mkv": {"tmdb": 0, "_comment": "delete me"}},
                                      indent=2) + "\n")
    try:
        overrides = {k: v for k, v in json.loads(ov_path.read_text()).items()
                     if not k.startswith("_") and isinstance(v, dict) and v.get("tmdb") != 0}
    except json.JSONDecodeError as e:
        sys.exit(f"overrides.json is not valid JSON: {e}")

    probe_path = cache_dir / "probe.json"
    probe_cache = json.loads(probe_path.read_text()) if probe_path.exists() else {}
    man_path = cache_dir / "art.json"
    art_manifest = json.loads(man_path.read_text()) if man_path.exists() else {}

    problems: list[tuple[str, str, str]] = []
    mroots, troots = find_roots(drive)
    hroots = find_home_roots(drive)
    if not mroots and not troots and not hroots:
        sys.exit(f"No Movies, TV Shows or Home Videos folder at the top of {drive}")

    movies_in = [m for r in mroots for m in scan_movies(r, drive, problems)]
    shows_in = [s for r in troots for s in scan_tv(r, drive, problems)]
    home_in = [h for r in hroots for h in scan_home(r, drive)]

    tmdb = None if offline else Tmdb(key, cache_dir / "tmdb")
    used_ov = set()

    def log(msg):
        if verbose:
            print(msg, file=sys.stderr)

    # ---- movies
    movies = []
    for i, mf in enumerate(movies_in, 1):
        print(f"\r  movies {i}/{len(movies_in)}", end="", file=sys.stderr, flush=True)
        ov = overrides.get(mf.rel, {})
        if ov:
            used_ov.add(mf.rel)
        if ov.get("skip"):
            continue
        info = probe(drive / mf.rel, probe_cache)
        ok, why = playability(info, Path(mf.rel).suffix.lower())
        if not ok:
            problems.append(("unplayable", mf.rel, why))
        elif why:
            problems.append(("caveat", mf.rel, why))

        title, year = ov.get("title", mf.title), ov.get("year", mf.year)
        d = {}
        tid = ov.get("tmdb") or mf.tmdb_hint
        if tmdb and tid != "none":                   # "none": not on TMDB, use the override's own info
            if tid:
                d = tmdb.get(f"/movie/{tid}", append_to_response="credits,release_dates") or {}
                if not d:
                    problems.append(("no-match", mf.rel, f"TMDB id {tid} not found"))
            else:
                r, unsure = search(tmdb, "movie", title, year, "title", "release_date")
                if r is None:
                    problems.append(("no-match", mf.rel, f'nothing on TMDB for "{title}"{f" ({year})" if year else ""}'))
                else:
                    if unsure and not ov.get("ok"):
                        problems.append(("unsure", mf.rel, f"{unsure}  → themoviedb.org/movie/{r['id']}"))
                    d = tmdb.get(f"/movie/{r['id']}", append_to_response="credits,release_dates") or {}

        k = key_for(mf.rel)
        rd = d.get("release_date") or ""
        m = {
            "k": k,
            "type": "movie",
            "title": ov.get("title") or d.get("title") or title,
            "year": ov.get("year") or (int(rd[:4]) if rd[:4].isdigit() else year) or 0,
            "path": mf.rel,
            "overview": tidy(ov.get("overview") or d.get("overview")),
            "tagline": tidy(d.get("tagline")),
            "runtime": (d.get("runtime") or 0) * 60 or info.get("duration", 0),
            "genres": ov.get("genres") or [g["name"] for g in d.get("genres", [])],
            "rating": us_cert_movie(d),
            "score": round(d.get("vote_average") or 0, 1),
            "cast": [c["name"] for c in d.get("credits", {}).get("cast", [])[:6]],
            "director": [c["name"] for c in d.get("credits", {}).get("crew", []) if c.get("job") == "Director"][:2],
            "added": int(mf.mtime),
            "hd": "4K" if info.get("height", 0) >= 2000 else ("HD" if info.get("height", 0) >= 700 else ""),
            "playable": ok,
            "why": why,
            "tmdb": d.get("id", 0),
        }
        # art: override file > folder poster.jpg/fanart.jpg > TMDB
        pb, pid = local_art(drive, ov.get("poster") or folder_art(drive, mf.rel, ("poster", "folder", "cover")))
        bb, bid = local_art(drive, ov.get("backdrop") or folder_art(drive, mf.rel, ("fanart", "backdrop", "background")))
        if not pb and tmdb and d.get("poster_path"):
            pb, pid = tmdb.image(d["poster_path"], TMDB_IMG["p"]), "tmdb:" + d["poster_path"]
        if not bb and tmdb and d.get("backdrop_path"):
            bb, bid = tmdb.image(d["backdrop_path"], TMDB_IMG["b"]), "tmdb:" + d["backdrop_path"]
        m["thumb"] = save_art(pb, "t", k, art_dir, pid, art_manifest)
        m["poster"] = save_art(pb, "p", k, art_dir, pid, art_manifest)
        m["backdrop"] = save_art(bb, "b", k, art_dir, bid, art_manifest)
        if d or ov.get("title"):
            if not m["thumb"]:
                problems.append(("art", mf.rel, "no poster (add poster.jpg next to the file, or \"poster\" in overrides)"))
            if not m["overview"]:
                problems.append(("art", mf.rel, "no overview"))
        elif not tmdb:
            problems.append(("offline", mf.rel, "no metadata (offline run)"))
        m["sort"] = sort_key(m["title"])
        m["ft"] = fold(m["title"])
        m["search"] = tokens(m["title"], m["year"], m["director"], m["cast"], m["genres"])
        movies.append(m)
    if movies_in:
        print(file=sys.stderr)

    # ---- shows
    shows = []
    for i, sh in enumerate(shows_in, 1):
        print(f"\r  shows {i}/{len(shows_in)}", end="", file=sys.stderr, flush=True)
        ov = overrides.get(sh.rel, {})
        if ov:
            used_ov.add(sh.rel)
        if ov.get("skip"):
            continue
        title, year = ov.get("title", sh.title), ov.get("year", sh.year)
        d = {}
        tid = ov.get("tmdb") or sh.tmdb_hint
        if tmdb and tid != "none":
            if tid:
                d = tmdb.get(f"/tv/{tid}", append_to_response="credits,content_ratings") or {}
                if not d:
                    problems.append(("no-match", sh.rel, f"TMDB id {tid} not found"))
            else:
                r, unsure = search(tmdb, "tv", title, year, "name", "first_air_date")
                if r is None:
                    problems.append(("no-match", sh.rel, f'nothing on TMDB for "{title}"'))
                else:
                    if unsure and not ov.get("ok"):
                        problems.append(("unsure", sh.rel, f"{unsure}  → themoviedb.org/tv/{r['id']}"))
                    d = tmdb.get(f"/tv/{r['id']}", append_to_response="credits,content_ratings") or {}

        k = key_for(sh.rel)
        fa = d.get("first_air_date") or ""
        show = {
            "k": k,
            "type": "show",
            "title": ov.get("title") or d.get("name") or title,
            "year": ov.get("year") or (int(fa[:4]) if fa[:4].isdigit() else year) or 0,
            "path": sh.rel,
            "overview": tidy(ov.get("overview") or d.get("overview")),
            "genres": ov.get("genres") or [g["name"] for g in d.get("genres", [])],
            "rating": us_cert_tv(d),
            "score": round(d.get("vote_average") or 0, 1),
            "cast": [c["name"] for c in d.get("credits", {}).get("cast", [])[:6]],
            "director": [c["name"] for c in d.get("created_by", [])][:2],
            "added": int(max(e.mtime for e in sh.episodes)),
            "tmdb": d.get("id", 0),
        }
        poster_rel = ov.get("poster") or next((fmt_rel(p, drive) for n in ("poster", "folder", "cover")
                                               for ext in (".jpg", ".jpeg", ".png")
                                               for p in [drive / sh.rel / f"{n}{ext}"] if p.exists()), None)
        back_rel = ov.get("backdrop") or next((fmt_rel(p, drive) for n in ("fanart", "backdrop", "background")
                                               for ext in (".jpg", ".jpeg", ".png")
                                               for p in [drive / sh.rel / f"{n}{ext}"] if p.exists()), None)
        pb, pid = local_art(drive, poster_rel)
        bb, bid = local_art(drive, back_rel)
        if not pb and tmdb and d.get("poster_path"):
            pb, pid = tmdb.image(d["poster_path"], TMDB_IMG["p"]), "tmdb:" + d["poster_path"]
        if not bb and tmdb and d.get("backdrop_path"):
            bb, bid = tmdb.image(d["backdrop_path"], TMDB_IMG["b"]), "tmdb:" + d["backdrop_path"]
        show["thumb"] = save_art(pb, "t", k, art_dir, pid, art_manifest)
        show["poster"] = save_art(pb, "p", k, art_dir, pid, art_manifest)
        show["backdrop"] = save_art(bb, "b", k, art_dir, bid, art_manifest)
        if d and not show["thumb"]:
            problems.append(("art", sh.rel, "no poster"))
        elif not tmdb:
            problems.append(("offline", sh.rel, "no metadata (offline run)"))

        seasons: dict[int, dict] = {}
        season_meta: dict[int, dict] = {}
        for ep in sorted(sh.episodes, key=lambda e: (e.season, e.episode)):
            if tmdb and d.get("id") and ep.season not in season_meta:
                season_meta[ep.season] = tmdb.get(f"/tv/{d['id']}/season/{ep.season}") or {}
            eov = overrides.get(ep.rel, {})      # per-episode override: tmdb_ep / tmdb_movie / title / overview / still
            if eov:
                used_ov.add(ep.rel)
            if eov.get("skip"):
                continue
            src = re.fullmatch(r"[Ss](\d{1,2})[Ee](\d{1,3})", str(eov.get("tmdb_ep", "")))
            if src and tmdb and d.get("id"):  # file kept in its own order (e.g. DVD), info from this TMDB episode
                ss, ee = int(src.group(1)), int(src.group(2))
                if ss not in season_meta:
                    season_meta[ss] = tmdb.get(f"/tv/{d['id']}/season/{ss}") or {}
                em = next((x for x in season_meta[ss].get("episodes", []) if x.get("episode_number") == ee), {})
            elif eov.get("tmdb_movie") and tmdb:  # a TV-movie series: each file is a TMDB movie
                mv = tmdb.get(f"/movie/{eov['tmdb_movie']}") or {}
                em = {"name": mv.get("title"), "overview": mv.get("overview"), "runtime": mv.get("runtime"),
                      "air_date": mv.get("release_date"), "still_path": mv.get("backdrop_path")} if mv else {}
            else:
                sm = season_meta.get(ep.season, {})
                em = next((x for x in sm.get("episodes", []) if x.get("episode_number") == ep.episode), {})
            info = probe(drive / ep.rel, probe_cache)
            ok, why = playability(info, Path(ep.rel).suffix.lower())
            if not ok:
                problems.append(("unplayable", ep.rel, why))
            elif why and not any(p[0] == "caveat" and p[1] == sh.rel for p in problems):
                problems.append(("caveat", sh.rel, why + " (some episodes)"))
            if d.get("id") and not em and not eov:
                problems.append(("art", ep.rel, f"S{ep.season:02d}E{ep.episode:02d} not on TMDB"))
            ek = key_for(ep.rel)
            name = eov.get("title") or em.get("name") or ""
            if not name:
                stem = Path(ep.rel).stem
                tail = re.split(r"[Ss]\d{1,2}[\s._-]*[Ee]\d{1,3}(?:-?[Ee]?\d{1,3})?", stem, maxsplit=1)
                name = clean_name(tail[1]) if len(tail) > 1 and clean_name(tail[1]) else f"Episode {ep.episode}"
            still_b, still_id = local_art(drive, eov.get("still"))
            if not still_b and tmdb and em.get("still_path"):
                still_b, still_id = tmdb.image(em["still_path"], TMDB_IMG["e"]), "tmdb:" + em["still_path"]
            e = {
                "k": ek,
                "s": ep.season,
                "e": ep.episode,
                "e2": ep.episode_end or 0,
                "title": name,
                "overview": tidy(eov.get("overview") or em.get("overview")),
                "runtime": (em.get("runtime") or 0) * 60 or info.get("duration", 0),
                "aired": em.get("air_date") or "",
                "path": ep.rel,
                "still": save_art(still_b, "e", ek, art_dir, still_id, art_manifest),
                "playable": ok,
                "why": why,
            }
            seasons.setdefault(ep.season, {"n": ep.season,
                                           "title": "Specials" if ep.season == 0 else f"Season {ep.season}",
                                           "episodes": []})["episodes"].append(e)
        show["seasons"] = [seasons[n] for n in sorted(seasons, key=lambda n: (n == 0, n))]
        show["count"] = sum(len(s["episodes"]) for s in show["seasons"])
        show["sort"] = sort_key(show["title"])
        show["ft"] = fold(show["title"])
        show["search"] = tokens(show["title"], show["year"], show["director"], show["cast"], show["genres"])
        shows.append(show)
    if shows_in:
        print(file=sys.stderr)

    # ---- home videos (no TMDB: date + title from the name, line-art posters from the video)
    home = []
    by_size: dict[int, str] = {}
    for i, hf in enumerate(home_in, 1):
        print(f"\r  family videos {i}/{len(home_in)}", end="", file=sys.stderr, flush=True)
        ov = overrides.get(hf.rel, {})
        if ov:
            used_ov.add(hf.rel)
        if ov.get("skip"):
            continue
        if hf.size in by_size and same_file_prefix(drive / hf.rel, drive / by_size[hf.size]):
            problems.append(("duplicate", hf.rel, f"same video as {by_size[hf.size]}; left out"))
            continue
        by_size[hf.size] = hf.rel
        info = probe(drive / hf.rel, probe_cache)
        ext = Path(hf.rel).suffix.lower()
        ok, why = playability(info, ext)
        if needs_convert(info, ext):
            problems.append(("convert", hf.rel, (why or f"{info.get('video')} video") + " — run prep with --convert-home"))
        start = hf.start
        if ov.get("date"):
            start = parse_home_name(str(ov["date"]))["start"]
        elif ov.get("year"):
            start = (int(ov["year"]), 0, 0)
        end = hf.end if start == hf.start else None
        if not start:
            problems.append(("undated", hf.rel, 'no date in the name; add {"year": YYYY} in overrides'))
        title = ov.get("title") or hf.title
        k = key_for(hf.rel)
        year = start[0] if start else 0
        date = fmt_date(start) + (f" – {fmt_date(end)}" if end else "")
        h = {
            "k": k, "type": "home", "title": title, "year": year, "date": date,
            "path": hf.rel, "collection": hf.collection,
            "overview": tidy(ov.get("overview")), "tagline": hf.collection.lower(),
            "runtime": info.get("duration", 0), "genres": [], "rating": "", "score": 0,
            "cast": [], "director": [], "added": int(hf.mtime),
            "hd": "4K" if info.get("height", 0) >= 2000 else ("HD" if info.get("height", 0) >= 700 else ""),
            "playable": ok, "why": why, "tmdb": 0,
            "_sort": (start or (9999, 0, 0), fold(title)),
        }
        src_id = f"home:{HOME_ART_STYLE}:{hf.size}:{int(hf.mtime)}:{title}:{date}:{ov.get('frame', '')}"
        pb = bb = None
        if ov.get("poster"):
            pb, src_id = local_art(drive, ov["poster"])
        elif not (art_manifest.get(f"p/{k}") == src_id and (art_dir / "p" / f"{k}.jpg").exists()):
            frame = grab_frame(drive / hf.rel, info.get("duration", 0), ov.get("frame"))
            if frame is None:
                problems.append(("art", hf.rel, "couldn't grab a frame for the poster"))
            else:
                pb, bb = home_art(frame, title, short_range(start, end), hf.collection, year)
        h["thumb"] = save_art(pb, "t", k, art_dir, src_id, art_manifest)
        h["poster"] = save_art(pb, "p", k, art_dir, src_id, art_manifest)
        h["backdrop"] = save_art(bb, "b", k, art_dir, src_id, art_manifest)
        h["sort"] = fold(title)
        h["ft"] = fold(title)
        h["search"] = tokens(title, year, hf.collection, "family", "home video")
        home.append(h)
    if home_in:
        print(file=sys.stderr)
    home.sort(key=lambda h: h.pop("_sort"))

    vocab = load_vocab()
    tags_path = pkg / "tags.json"
    if tags_path.exists():
        try:
            apply_tags(json.loads(tags_path.read_text()), movies + shows, vocab, problems)
        except json.JSONDecodeError as e:
            problems.append(("tags", "tags.json", f"not valid JSON: {e}"))

    for k in overrides:
        if k not in used_ov:
            problems.append(("override", k, "override doesn't match any file or show folder (typo or moved?)"))

    lib = assemble(movies, shows, home, vocab)
    tmp = pkg / "library.json.tmp"
    tmp.write_text(json.dumps(lib, ensure_ascii=False, separators=(",", ":")))
    tmp.replace(pkg / "library.json")
    probe_path.write_text(json.dumps(probe_cache))
    man_path.write_text(json.dumps(art_manifest))

    # drop art for items that no longer exist
    live = {f"{kind}/{it['k']}" for it in movies + shows + home for kind in "tpb"}
    live |= {f"e/{e['k']}" for s in shows for se in s["seasons"] for e in se["episodes"]}
    for kind in ART:
        for f in (art_dir / kind).glob("*.jpg") if (art_dir / kind).exists() else []:
            if f"{kind}/{f.stem}" not in live:
                f.unlink()
                art_manifest.pop(f"{kind}/{f.stem}", None)
    man_path.write_text(json.dumps(art_manifest))

    report = render_report(drive, lib, problems, tmdb)
    (pkg / "report.txt").write_text(report)
    print(report)
    return 1 if any(p[0] in ("no-match", "unplayable") for p in problems) else 0


SECTIONS = [
    ("no-match", "NO MATCH — not found on TMDB; fix with {\"tmdb\": ID} or title/year in overrides"),
    ("unsure", "UNSURE MATCH — check these; add {\"ok\": true} to accept or {\"tmdb\": ID} to fix"),
    ("unplayable", "WON'T PLAY ON ROKU"),
    ("caveat", "PLAYS ON SOME BOXES"),
    ("art", "MISSING ART / INFO"),
    ("naming", "NAMING"),
    ("duplicate", "DUPLICATES"),
    ("convert", "FAMILY VIDEOS TO CONVERT — run prep with --convert-home (at home; originals kept)"),
    ("undated", "FAMILY VIDEOS WITH NO DATE"),
    ("override", "OVERRIDES NOT USED"),
    ("tags", "TAGS — fix in tags.json"),
    ("offline", "NO METADATA (offline run)"),
]


def render_report(drive: Path, lib: dict, problems: list, tmdb) -> str:
    c = lib["counts"]
    size = sum(f.stat().st_size for f in (drive / PKG / "art").rglob("*.jpg")) if (drive / PKG / "art").exists() else 0
    lines = [
        f"Drive-In prep — {drive}",
        f"built {lib['built']}: {c['movies']} movies, {c['shows']} shows, {c['episodes']} episodes, "
        f"{c.get('home', 0)} family videos; "
        f"art {size / 1e6:.0f} MB" + (f"; {tmdb.calls} TMDB calls" if tmdb else ""),
        "",
    ]
    if not problems:
        lines.append("All clear — the drive is ready.")
    for code, head in SECTIONS:
        items = [p for p in problems if p[0] == code]
        if not items:
            continue
        if code == "offline":
            lines += [f"{head}  ({len(items)}) — run without --offline to fetch titles, art and info", ""]
            continue
        lines.append(f"{head}  ({len(items)})")
        for _, rel, why in sorted(items, key=lambda p: p[1].lower()):
            lines.append(f"  {rel}")
            lines.append(f"      {why}")
        lines.append("")
    lines.append(f"Fixes go in {drive / PKG / 'overrides.json'}; then run prep again.")
    return "\n".join(lines) + "\n"


def tmdb_key() -> str | None:
    """Env TMDB_API_KEY, else ~/.config/drivein/tmdb_key: a bare key/token, or NAME=value lines.
    Prefers the v4 read access token (eyJ…) over the v3 api key when both are there."""
    k = os.environ.get("TMDB_API_KEY")
    if k:
        return k.strip()
    f = Path.home() / ".config/drivein/tmdb_key"
    if not f.exists():
        return None
    vals = []
    for line in f.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        v = line.split("=", 1)[1] if "=" in line else line
        vals.append(v.strip().strip("'\""))
    tokens = [v for v in vals if v.count(".") == 2 and len(v) > 100]
    return (tokens or vals or [None])[0]


def find(query: str, tv: bool, key: str) -> int:
    """Print TMDB candidates for a title, so an UNSURE or wrong match can be fixed with {"tmdb": ID} in
    overrides.json. The key stays inside prep: never call the TMDB API by hand."""
    m = re.match(r"^(.*?)\s+((?:19|20)\d{2})$", query.strip())
    title, year = (m.group(1), int(m.group(2))) if m else (query.strip(), None)
    t = Tmdb(key, Path.home() / ".cache" / "drivein" / "tmdb")
    kind = "tv" if tv else "movie"
    params = {"query": title, ("first_air_date_year" if tv else "year"): year}
    res = (t.get(f"/search/{kind}", **params) or {}).get("results", [])[:10]
    if not res:
        print(f"no {kind} matches for {query!r}")
        return 1
    for r in res:
        name = r.get("name" if tv else "title", "")
        date = r.get("first_air_date" if tv else "release_date") or "????"
        print(f'{{"tmdb": {r["id"]}}}   {name} ({date[:4]})  {(r.get("overview") or "")[:70]}')
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Build the Drive-In package on a movie USB drive.")
    ap.add_argument("drive", type=Path, nargs="?", help="mount point of the USB drive")
    ap.add_argument("--find", metavar="TITLE", help='look up TMDB ids: --find "The Tick 2001" (add --tv for shows)')
    ap.add_argument("--tv", action="store_true", help="with --find: search TV shows")
    ap.add_argument("--offline", action="store_true", help="skip TMDB; names from files, no art")
    ap.add_argument("--report", action="store_true", help="print the last report and exit")
    ap.add_argument("--convert-home", action="store_true",
                    help="first re-encode family videos the Roku can't play (H.264/AAC MP4); originals are moved, not deleted")
    ap.add_argument("--originals", type=Path, default=Path.home() / "drivein-originals",
                    help="where --convert-home moves the originals (default ~/drivein-originals)")
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args()
    if a.find:
        key = tmdb_key()
        if not key:
            sys.exit("No TMDB key in ~/.config/drivein/tmdb_key")
        return find(a.find, a.tv, key)
    if a.drive is None:
        ap.error("give the drive's mount point")
    drive = a.drive.resolve()
    if not drive.is_dir():
        sys.exit(f"{drive} is not a directory")
    if a.report:
        r = drive / PKG / "report.txt"
        print(r.read_text() if r.exists() else "No report yet — run prep first.")
        return 0
    if a.convert_home:
        print(f"Converting family videos on {drive}; originals go to {a.originals}")
        if convert_home(drive, a.originals.expanduser().resolve()):
            print("Some conversions failed or were skipped (see above); continuing with prep.")
    key = None if a.offline else tmdb_key()
    if not a.offline and not key:
        sys.exit("No TMDB key. Put it in ~/.config/drivein/tmdb_key (free at themoviedb.org → Settings → API), "
                 "or run with --offline.")
    return build(drive, a.offline, key, a.verbose)


if __name__ == "__main__":
    sys.exit(main())
