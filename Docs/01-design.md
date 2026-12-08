# Drive-In — design

A Roku movie + TV browser for a USB drive plugged into the box. Built because the Roku
Media Player has no art, no search and sloppy layout, and not everyone wants a Plex server.

## Principles

- **All the work happens at home.** `prep/drivein_prep.py` runs on Linux with the drive
  plugged in and writes a complete package to `<drive>/.drivein/`. The Roku needs no
  internet and never guesses: it reads the package and draws it.
- **A report before the drive leaves the house.** Prep lists no-match, unsure-match,
  missing art, unplayable files and naming problems; you fix them in
  `.drivein/overrides.json` and re-runs. Re-runs are incremental.
- **Clean layout, no half posters.** Every grid and row shows only whole items, sized to the
  1920×1080 safe area. Rows that hold more than fit say so (`7 of 42 ›`) instead of peeking.
- **kOMA / Omarchy look.** Flat Midnight background, Blue Graphite panels, 2 px accent
  border on the focused item (like a focused Hyprland window), 4 px corners,
  JetBrains Mono, lowercase labels. Dark only: it's a TV in a dark room.

## Drive layout (input, Plex convention)

```
Movies/Title (Year)/Title (Year).mkv        or  Movies/Title (Year).mkv
TV Shows/Show (Year)/Season 01/Show - S01E01 - Episode.mkv
```

Year in parentheses is expected but optional (no year → matched on title, flagged unsure).
Folder names `Movies` / `TV Shows` (also `TV`, `Shows`, `Series`) are found case-insensitively.

## Package (output)

```
.drivein/
  library.json        index the app reads (schema below)
  overrides.json      your fixes, never overwritten by prep
  tags.json           tags per title (written by the owner's AI, from prep/tag-vocab.json; prep only reads it)
  report.txt          last run's report (also printed)
  cache/              TMDB responses, so re-runs don't refetch
  art/t/<key>.jpg     grid poster 200×300
  art/p/<key>.jpg     detail poster 400×600
  art/b/<key>.jpg     backdrop 1280×720 (dimmed in-app)
  art/e/<key>.jpg     episode still 400×225
```

`library.json` (v2; v1 had no `home`): `movies[]`, `shows[]`, `home[]` (family videos, oldest first) (with `seasons[].episodes[]`), `letters`
(first index of each letter in the A–Z sorted lists), `rows` (home rows, precomputed),
`genres`. Each item carries `sort` (title without leading The/A/An), `search` (normalized
tokens: title words, year, cast, director, genres — lowercase, accents and punctuation
removed) and `playable` / `why`.

v3 adds tags: movies and shows may carry `tags` (in the order given in tags.json; also folded into
`search`), `tagfam` maps each tag used to its family, and `tagindex` maps each tag to
`{items: [[kind, i], …] A–Z, letters: {letter: first position}}` for tag grids and home rows.

## App screens

0. **Start** — "looking for the movie drive…", then "plug in the movie drive." or "this drive hasn't been
   prepared yet". In those cases (and for an unreadable library) a panel says "new to drive-in?" with the
   repo address and a QR code to it, so people can find the prep. The app watches the drive the whole
   time: unplugging it closes everything (saving playback) and returns here; plugging a prepared drive
   back in reloads. Below the panel, "watch the demo films" loads the built-in demo library
   (`pkg:/demo/`, public-domain films streamed from the Internet Archive; a note by the nav bar says
   so). The same happens for a deep link when there's no drive. Plugging in a prepared drive replaces
   the demo.

1. **Home** — an "i'm feeling lucky" button (top right, up from the first row) opens a random
   playable movie or show; rows: continue watching, recently added, 3 random tag rows (tags with 8+
   titles, a new pick each visit), a few genre rows; Dec 1–26 a "christmas" row on top; top nav
   `home · movies · tv · family videos · search · settings` (family videos only when the drive has a
   `Home Videos` folder; see README, "Family Videos").
2. **Movies / TV** — A–Z poster grid (7 across, whole rows only) with a `# A … Z` rail on the
   right; letters without titles dimmed and skipped.
3. **Search** — on-screen keyboard left (DynamicMiniKeyboard: letters, digits and voice: hold the mic
   button), live results grid right. Voice needs Roku's servers, so a line under the keyboard says when the
   box has no internet (checked every 5 s); typing always works. Ranking: title prefix >
   title word prefix > cast/director > genre/year.
4. **Movie details** — backdrop, poster, year · runtime · rating · genres, overview, cast,
   tag pills (family name, then its tags; up from the buttons), `play` / `resume 1:12:04` / `from start`.
   OK on a pill opens search with the tag typed in; when the query is exactly a tag, search shows every
   title with it (movies and shows) and nothing else. Back returns to the title.
5. **Show** — seasons list left, episodes (still, number, title, overview) right.
6. **Player** — Roku Video node; position saved every 10 s; next episode offered at end.
7. **Settings** — accent palette swatches: Tron Aqua (default) #23C8FF, McLaren #FF8700,
   Ferrari #FF3245, Lambo #68DC45. Saved in the registry.

Neutrals: Midnight #0A0D12 background, Blue Graphite #151B25 panels, Ice White #E9EEF5
text, Steel Blue #8692A3 secondary. Selected = solid accent with Midnight text.

## Playability (checked by prep with ffprobe)

Containers mp4/m4v/mov/mkv. Video h264, hevc (4K boxes), vp9, av1 (newer boxes) — hevc/av1 flagged
"needs a newer Roku". Audio aac, ac3, eac3, mp3, flac, alac, opus; DTS/TrueHD are passed
through only to a receiver, so flagged. AVI/WMV/XviD: flagged won't play.
