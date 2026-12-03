#!/usr/bin/env python3
"""Drive-In prep: build the .drivein package on a movie/TV USB drive.

Usage:
    drivein_prep.py /run/media/$USER/MOVIES            # scan, fetch, build, report
    drivein_prep.py DRIVE --offline                   # no TMDB: names from files only
    drivein_prep.py DRIVE --report                    # just reprint the last report

Reads Plex-style folders:
    Movies/Title (Year)/Title (Year).mkv   or   Movies/Title (Year).mkv
    TV Shows/Show (Year)/Season 01/Show - S01E01 - Name.mkv

Writes DRIVE/.drivein/ (library.json, art/, cache/, report.txt) and never touches the
video files. Fixes go in DRIVE/.drivein/overrides.json (see README).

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

SCHEMA = 1
PKG = ".drivein"
VIDEO_EXT = {".mp4", ".m4v", ".mov", ".mkv", ".avi", ".wmv", ".mpg", ".mpeg", ".ts", ".m2ts", ".webm", ".flv"}
MOVIE_DIRS = {"movies", "films", "movie"}
TV_DIRS = {"tv shows", "tv", "shows", "series", "tv series", "television"}
EXTRA_DIRS = {"extras", "featurettes", "behind the scenes", "deleted scenes", "interviews", "scenes",
              "shorts", "trailers", "other", "samples", "sample"}
EXTRA_SUFFIX = re.compile(r"-(trailer|sample|featurette|behindthescenes|deleted|interview|scene|short|other)$", re.I)

# Art sizes (w, h). Grid thumbs are small so a grid of hundreds scrolls smoothly on the box.
ART = {"t": (200, 300), "p": (400, 600), "b": (1280, 720), "e": (400, 225)}
TMDB_IMG = {"t": "w342", "p": "w500", "b": "w1280", "e": "w300"}

# Roku playback support (see Docs/01-design.md).
OK_CONTAINERS = {"mov,mp4,m4a,3gp,3g2,mj2", "matroska,webm"}
OK_VIDEO = {"h264", "hevc", "vp9", "av1"}
NEWER_VIDEO = {"hevc": "HEVC needs a 4K-capable Roku", "av1": "AV1 needs a recent Roku", "vp9": "VP9 needs a 4K-capable Roku"}
OK_AUDIO = {"aac", "ac3", "eac3", "mp3", "flac", "alac", "opus", "vorbis", "pcm_s16le", "mp2"}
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
    if not mroots and not troots:
        sys.exit(f"No Movies or TV Shows folder at the top of {drive}")

    movies_in = [m for r in mroots for m in scan_movies(r, drive, problems)]
    shows_in = [s for r in troots for s in scan_tv(r, drive, problems)]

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
        if tmdb:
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
        if tmdb:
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
            sm = season_meta.get(ep.season, {})
            em = next((x for x in sm.get("episodes", []) if x.get("episode_number") == ep.episode), {})
            info = probe(drive / ep.rel, probe_cache)
            ok, why = playability(info, Path(ep.rel).suffix.lower())
            if not ok:
                problems.append(("unplayable", ep.rel, why))
            elif why and not any(p[0] == "caveat" and p[1] == sh.rel for p in problems):
                problems.append(("caveat", sh.rel, why + " (some episodes)"))
            if d.get("id") and not em:
                problems.append(("art", ep.rel, f"S{ep.season:02d}E{ep.episode:02d} not on TMDB"))
            ek = key_for(ep.rel)
            name = em.get("name") or ""
            if not name:
                stem = Path(ep.rel).stem
                tail = re.split(r"[Ss]\d{1,2}[\s._-]*[Ee]\d{1,3}(?:-?[Ee]?\d{1,3})?", stem, maxsplit=1)
                name = clean_name(tail[1]) if len(tail) > 1 and clean_name(tail[1]) else f"Episode {ep.episode}"
            still_b, still_id = None, ""
            if tmdb and em.get("still_path"):
                still_b, still_id = tmdb.image(em["still_path"], TMDB_IMG["e"]), "tmdb:" + em["still_path"]
            e = {
                "k": ek,
                "s": ep.season,
                "e": ep.episode,
                "e2": ep.episode_end or 0,
                "title": name,
                "overview": tidy(em.get("overview")),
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

    for k in overrides:
        if k not in used_ov:
            problems.append(("override", k, "override doesn't match any file or show folder (typo or moved?)"))

    # ---- sort, letters, rows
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
    rows = []
    recent = sorted(range(len(movies)), key=lambda i: -movies[i]["added"])[:28]
    if recent:
        rows.append({"title": "recently added", "type": "movie", "items": recent})
    recent_tv = sorted(range(len(shows)), key=lambda i: -shows[i]["added"])[:28]
    if recent_tv:
        rows.append({"title": "tv shows", "type": "show", "items": recent_tv})
    for g, _ in sorted(genre_count.items(), key=lambda kv: -kv[1])[:6]:
        idx = [i for i, m in enumerate(movies) if g in m["genres"]]
        idx.sort(key=lambda i: -movies[i]["score"])
        rows.append({"title": g.lower(), "type": "movie", "items": idx[:28], "total": len(idx)})

    lib = {
        "schema": SCHEMA,
        "built": time.strftime("%Y-%m-%d %H:%M"),
        "counts": {"movies": len(movies), "shows": len(shows),
                   "episodes": sum(s["count"] for s in shows)},
        "movies": movies,
        "shows": shows,
        "letters": {"movie": letters(movies), "show": letters(shows)},
        "rows": rows,
        "genres": sorted(genre_count),
    }
    tmp = pkg / "library.json.tmp"
    tmp.write_text(json.dumps(lib, ensure_ascii=False, separators=(",", ":")))
    tmp.replace(pkg / "library.json")
    probe_path.write_text(json.dumps(probe_cache))
    man_path.write_text(json.dumps(art_manifest))

    # drop art for items that no longer exist
    live = {f"{kind}/{it['k']}" for it in movies + shows for kind in "tpb"}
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
    ("override", "OVERRIDES NOT USED"),
    ("offline", "NO METADATA (offline run)"),
]


def render_report(drive: Path, lib: dict, problems: list, tmdb) -> str:
    c = lib["counts"]
    size = sum(f.stat().st_size for f in (drive / PKG / "art").rglob("*.jpg")) if (drive / PKG / "art").exists() else 0
    lines = [
        f"Drive-In prep — {drive}",
        f"built {lib['built']}: {c['movies']} movies, {c['shows']} shows, {c['episodes']} episodes; "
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


def main() -> int:
    ap = argparse.ArgumentParser(description="Build the Drive-In package on a movie USB drive.")
    ap.add_argument("drive", type=Path, help="mount point of the USB drive")
    ap.add_argument("--offline", action="store_true", help="skip TMDB; names from files, no art")
    ap.add_argument("--report", action="store_true", help="print the last report and exit")
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args()
    drive = a.drive.resolve()
    if not drive.is_dir():
        sys.exit(f"{drive} is not a directory")
    if a.report:
        r = drive / PKG / "report.txt"
        print(r.read_text() if r.exists() else "No report yet — run prep first.")
        return 0
    key = None if a.offline else tmdb_key()
    if not a.offline and not key:
        sys.exit("No TMDB key. Put it in ~/.config/drivein/tmdb_key (free at themoviedb.org → Settings → API), "
                 "or run with --offline.")
    return build(drive, a.offline, key, a.verbose)


if __name__ == "__main__":
    sys.exit(main())
