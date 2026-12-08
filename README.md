# Drive-In

**A good-looking movie and TV browser for a USB drive plugged into a Roku.** No server, no account, no internet at the TV: posters, synopses, search and resume, straight off the drive.

> ### ▶ Start here: [AI-PREP-BRIEF.md](AI-PREP-BRIEF.md)
>
> **That file is the setup.** Download this repo, point your AI assistant (Claude, ChatGPT, Codex, Gemini, or whichever you use) at `AI-PREP-BRIEF.md`, and say *"Let's prepare my Drive-In drive."* The assistant then takes the lead.
>
> It asks where your movies, TV shows and family videos are, then works through them with you:
>
> - fixes names and missing years, and matches every title;
> - puts TV episodes in the right order;
> - finds the right posters;
> - converts files the Roku can't play;
> - dates and draws posters for your family videos;
> - installs the app on your Roku.
>
> It keeps prompting you until every video plays and every title is complete. If your assistant can't run commands, it gives you each one to run and you paste back the output.
>
> The rest of this README explains how it works, and how to do it all by hand.

## Why this exists

My wife hates Plex. Not "isn't a fan": *hates*. For several reasons - privacy, offline use, user interface.  Basically she doesn't like it...

Her proposal was reasonable: "Why can't we just plug the USB drive into the Roku?" And you can! Roku even ships a Media Player for exactly that. But it sucks. It turns out to be a grey list of file names, with no posters, and rows that show four and a fifth posters, the fifth one hanging off the edge of the screen. Scrolling doesn't bring the rest of it into view, either.  just a very carppy UI.

So: a USB drive, a Roku, no Plex, and a browser that's actually pleasant to use. Movie night at the cabin is back on. Somewhere along the way it also turned out to be a nice way to watch your own movies, Plex or no Plex.

## What it is

You prepare the drive once on your computer. The Roku app just reads it: no server, no account and no internet at the TV. Good for a cabin, a boat, an RV, a grandparent's TV, or anywhere the internet is slow or absent.

## Features

- **Poster grids, whole posters only**: every row and grid shows complete items sized to the screen. Rows say `3 of 42` instead of cutting a poster in half.
- **A–Z jump rail** (`# A … Z`) beside the movie and TV grids. Letters with no titles are dimmed and skipped. *The Matrix* files under M; *El Dorado* stays under E.
- **Search as you type**: titles, actors, directors, years and genres ("hanks", "1982", "western"). Ignores accents and punctuation ("amelie" finds *Amélie*).
- **Movie pages**: backdrop, poster, year, runtime, rating, genres, synopsis, director and cast.
- **TV shows**: seasons and episodes with stills and synopses; the next episode plays by itself.
- **Resume and continue watching**, remembered on the Roku.
- **I'm feeling lucky**: a button at the top of the home screen opens a random movie or show, so you don't have to scroll.
- **Works offline**: all metadata and artwork live on the drive.
- **A report before the drive leaves the house**: unsure matches, missing art, files the Roku can't play and naming problems, with a simple overrides file to fix them.
- **Four accent colours**: Tron Aqua, McLaren, Ferrari, Lambo. The look is flat and dark, set in JetBrains Mono.

## How it works

```
 your computer                                    the TV
 ─────────────                                    ──────
 Movies/  TV Shows/   ──►  drivein_prep.py  ──►   USB drive with .drivein/  ──►  Roku + Drive-In
 (Plex-style names)        TMDB + ffprobe          (index, art, report)          (reads it, plays files)
```

`prep/drivein_prep.py` does the heavy work once: it matches each title on [TMDB](https://www.themoviedb.org/), downloads and resizes the art, checks every file with `ffprobe`, precomputes the A–Z positions and the search index, and writes a hidden `.drivein/` folder to the drive. The Roku app never guesses; it reads the folder and draws it.

## What you need

- A **Roku with a USB port**: Roku Ultra, or a Roku TV with USB. Streaming Sticks and most Express models have no USB port.
- A USB drive formatted **exFAT** or **FAT32** (Roku can also read NTFS and ext4 on most models).
- A Linux or macOS computer with:
  - Python 3.10+ and [Pillow](https://pypi.org/project/pillow/) (`pip install pillow`)
  - `ffprobe` (part of [FFmpeg](https://ffmpeg.org/))
  - Node.js 18+ (to build and install the Roku app)
- A free **TMDB API key or read access token**: themoviedb.org → Settings → API.

## Quick start (by hand) - If you are using AI, you can skip this whole section.  The AI will be taking you through this (recomended).  -- see the top of this guide --

### 1. Lay out the drive the Plex way

```
Movies/Heat (1995)/Heat (1995).mp4        or   Movies/Heat (1995).mp4
TV Shows/Firefly (2002)/Season 01/Firefly - S01E01 - Serenity.mp4
```

Only the top-level `Movies` and `TV Shows` folders are read (also `TV`, `Shows`, `Series`). Everything else on the drive is ignored. The year in brackets is optional but makes matching certain. `{tmdb-949}` in a name pins the match. Plex extras folders (`Featurettes`, `Trailers`, …) are skipped.

### 2. Add your TMDB key

```
mkdir -p ~/.config/drivein
echo 'YOUR_KEY_OR_TOKEN' > ~/.config/drivein/tmdb_key
chmod 600 ~/.config/drivein/tmdb_key
```

The file can also hold `NAME=value` lines; a v4 read access token is preferred over a v3 key when both are present. `TMDB_API_KEY` in the environment works too.

### 3. Prepare the drive

```
python3 prep/drivein_prep.py /path/to/drive
```

The first run takes a while for a large library (TMDB lookups); later runs only fetch what's new. It ends with a report:

```
Drive-In prep — /run/media/me/big
built 2026-12-03 08:32: 533 movies, 13 shows, 208 episodes; art 61 MB

UNSURE MATCH — check these; add {"ok": true} to accept or {"tmdb": ID} to fix  (4)
  Movies/Airplane.mp4
      no year in name; picked "Airplane!" (1980)  → themoviedb.org/movie/813
...
WON'T PLAY ON ROKU  (1)
  Movies/Old Home Movie (1987).avi
      AVI files don't play on Roku (remux to MKV/MP4)
```

Reprint the last report any time with `--report`. Use `--offline` to test without TMDB.

### 4. Fix anything the report flags

Edit `.drivein/overrides.json` on the drive (prep never overwrites it), then run prep again:

```json
{
  "Movies/Airplane.mp4":            { "ok": true },
  "TV Shows/The Tick":              { "tmdb": 14540 },
  "Movies/Home Movie.mp4":          { "title": "Summer 1987", "year": 1987,
                                      "overview": "At the lake.", "poster": "Movies/home.jpg" },
  "Movies/Fan Edit.mp4":            { "tmdb": "none", "title": "My Fan Edit",
                                      "overview": "...", "poster": ".drivein/posters/fan.jpg" },
  "Movies/Some Sample.mp4":         { "skip": true }
}
```

Episode files take overrides too: `"tmdb_ep": "S00E01"` reads that TMDB episode's info while the file keeps its own number (DVD order), `"tmdb_movie": ID` uses a TMDB movie for the episode (TV-movie series), and `"title"`, `"overview"`, `"still"` (16:9 image) set it by hand.

Keys are the paths shown in the report. `"tmdb": "none"` means "not on TMDB": no lookup, only the override's own title, year, overview, genres and poster are used. `poster.jpg` / `fanart.jpg` next to a video (Plex style) are used too.

### 5. Install the app on the Roku

1. Turn on developer mode: on the remote press **Home ×3, Up ×2, Right, Left, Right, Left, Right**, note the IP address, choose *Enable installer and restart*, and set a password.
2. Build and install:
  ```
   npm install
   npm run deploy -- 192.168.1.50          # several boxes: -- IP1 IP2 IP3
  ```

   It asks for the developer password (never stored) and confirms the app is running.

A sideloaded app stays installed through restarts. A Roku holds one sideloaded app at a time.

### 6. Plug in the drive

Drive-In finds it within a couple of seconds.

A printable step-by-step version is in [Docs/roku-install-guide.md](Docs/roku-install-guide.md).

## Family Videos

Put your own videos in a top-level `Home Videos` folder (also `Home Movies`, `Family Videos`, `Family Movies`). They get their own **family videos** tab, sorted oldest to newest, with a decade rail. The tab only appears when the drive has such a folder.

**Naming.** Prep reads a date and a title from each file name. It never renames anything.


| Name                                | Date              | Title                    |
| ----------------------------------- | ----------------- | ------------------------ |
| `1994 - New House Tour.mp4`         | 1994              | New House Tour           |
| `1999.02.26 - Sam and the Dog.mp4`  | 1999.02.26        | Sam and the Dog          |
| `1998-March-First Ultrasound.mp4`   | 1998.03           | First Ultrasound         |
| `2001.06-2001.07 Family Summer.mp4` | 2001.06 – 2001.07 | Family Summer            |
| `Cousin's Wedding Dancing-15.mp4`   | 2015              | Cousin's Wedding Dancing |
| `2004.01 Cabin Skiing-26.mp4`       | 2004.01           | Cabin Skiing             |


- A **leading date** wins: `YYYY`, `YYYY.MM`, `YYYY.MM.DD`, `YYYY-Month`, or a range of those.
- With no leading date, a trailing `-N`/`-NN` is the year (`-3` = 2003, `-15` = 2015).
- With a leading date, a trailing `-NN` is a disc or chapter number, and prep drops it.
- Otherwise prep uses any full year in the name. If there's none, the video shows as **undated** and the report lists it.
- A subfolder (`Home Videos/Grandma/`) is a collection. It gets its own row on the home screen.

**Posters.** Prep checks 12 frames between 0:20 and 4:00 and picks the sharpest, well-lit one. It keeps the frame's colours and draws ink edge lines on top. Below the frame is a band with the date and title, and the date is coloured by decade. Art is only made again when the file or its override changes. To choose the moment yourself, add `"frame": 95` (seconds). To use your own image, add `"poster"`.

**Overrides** (keyed by path, as for movies): `year`, `date` (`"2011.06"`), `title`, `overview`, `frame`, `poster`, `skip`.

```json
"Home Videos/Grandma/99 and a half birthday.MOV": {"year": 2011}
```

**Converting.** Phone and camcorder files are often HEVC, AVI or MJPEG, which a Roku may not play. The report lists them under FAMILY VIDEOS TO CONVERT. To fix them, run this at home:

```sh
python3 prep/drivein_prep.py /run/media/you/DRIVE --convert-home --originals ~/drivein-originals
```

Each file is re-encoded to an MP4 with H.264 video and AAC audio. Video that is already H.264 is copied as it is, and the resolution never changes. Each new file is checked against the original's length. The original is then moved to `--originals/<same path>`. Nothing is deleted. Prep checks free space first and stops if the drive is too full.

## Will my files play?

Prep checks every file with `ffprobe` and lists anything the Roku can't play.


|           | Plays everywhere                       | Some boxes                        | Won't play                          |
| --------- | -------------------------------------- | --------------------------------- | ----------------------------------- |
| Container | MP4, M4V, MOV, MKV                     |                                   | AVI, WMV, FLV, MPEG                 |
| Video     | H.264                                  | HEVC, VP9, AV1 (4K-capable Rokus) | MPEG-4 Part 2 (XviD/DivX), others   |
| Audio     | AAC, AC3, E-AC3, MP3, FLAC, ALAC, Opus |                                   | DTS / TrueHD only (need a receiver) |


`tools/reencode.sh` converts problem files to H.264 in place. Each new file is checked before it replaces the old one, and the original is kept in `_replaced-originals/`:

```
tools/reencode.sh /path/to/library "Movies/Old Film.mp4" "TV Shows/Show/Season 1/Show - S01E01.mp4"
```

## Remote


| Button              |                                                     |
| ------------------- | --------------------------------------------------- |
| Arrows, OK          | move, select                                        |
| Back                | previous screen                                     |
| Up from the top row | the top bar: home · movies · tv · search · settings |
| ⏪ ⏩ in a grid       | previous / next letter                              |


## Try it without a Roku

A browser simulator built on [brs-engine](https://github.com/lvcabral/brs-engine) runs the app against a prepared drive. It's useful for layout and navigation; video doesn't play in it.

```
tests/make_fake_drive.sh /tmp/fakedrive          # tiny test videos in Plex layout (needs ffmpeg)
python3 prep/drivein_prep.py /tmp/fakedrive --offline
tools/sim.sh /tmp/fakedrive                      # open http://127.0.0.1:8099
```

Click the picture, then use arrows, Enter = OK, Esc = Back.

## Project layout

```
prep/drivein_prep.py     builds the .drivein package and the report
roku/                    the Roku app (BrightScript + SceneGraph)
  components/            screens: home, grid + letter rail, search, details, show, player, settings
tools/deploy.mjs         build + sideload to one or more Rokus
tools/sim.sh             browser simulator
tools/reencode.sh        convert unplayable files to H.264
tools/make_images.py     regenerate icons, splash and UI bitmaps
tests/                   prep unit tests, fake-drive generator
AI-PREP-BRIEF.md         the setup playbook for you and your AI assistant
AGENTS.md                notes for AI assistants changing Drive-In itself
Docs/                    design notes, install guide
```

Development:

```
npm install
npm test            # prep unit tests (Python)
npm run build       # compile/check the Roku app with BrighterScript → build/staging
```

## Credits

- Movie and TV metadata and images come from [TMDB](https://www.themoviedb.org/). **This product uses the TMDB API but is not endorsed or certified by TMDB.** Artwork downloaded by prep stays on your own drive and is not part of this repository.
- [JetBrains Mono](https://www.jetbrains.com/lp/mono/) font, SIL Open Font License (`roku/fonts/FONT-LICENSE.txt`).
- Built and checked with [BrighterScript](https://github.com/rokucommunity/brighterscript), [roku-deploy](https://github.com/rokucommunity/roku-deploy) and [brs-engine](https://github.com/lvcabral/brs-engine).

Roku is a trademark of Roku, Inc. Drive-In is an independent project, not affiliated with Roku.

## License

[MIT](LICENSE) © 2026 Columbia Foundry LLC