# Drive-In — notes for AI assistants

Drive-In is a Roku app for browsing movies, TV and family videos on a USB drive plugged into the box.
There's no server and no internet at the TV. All the heavy work happens at home in a Python prep script
that writes a complete package to `DRIVE/.drivein/`. The Roku app only reads that package.

## Two kinds of task

1. **Someone wants to prepare a drive** (load it, fix names, get it working on their TV).
   Follow **[AI-PREP-BRIEF.md](AI-PREP-BRIEF.md)**. It starts with the questions to ask them.
2. **Someone wants to change Drive-In itself** (the app or prep). Read on.

## Layout

```
AI-PREP-BRIEF.md         the playbook for preparing a drive with its owner (the main user doc)
prep/drivein_prep.py     the engine: scan → TMDB match → art → playability → library.json + report (one file)
prep/tag-vocab.json      the approved tag list (families → tags); tags.json on the drive may use only these
roku/                    SceneGraph app (BrightScript): MainScene, NavBar, GridScreen, DetailsScreen,
                         ShowScreen, HomeScreen, SearchScreen, SettingsScreen, PlayerScreen, LibraryTask
roku/manifest            app version (major/minor/build) — keep in step with package.json
tests/test_prep.py       unittest: name parsing, matching, family-video dates, playability
tools/deploy.mjs         npm run deploy -- ROKU_IP   (prompts for the dev password; never store it)
tools/package.mjs        npm run package -- ROKU_IP  signed store package (Docs/release.md); passwords never stored
tools/cert.sh            npm run cert                Roku's static analysis on the built app
tools/sim.sh             browser simulator against a prepared drive → http://127.0.0.1:8099
                         (tools/sim/slim.py shrinks the art: the simulator takes 32 MB of drive at most)
tools/demo/              the built-in demo library: films.json (public-domain films) → build.py → roku/demo/
tools/reencode.sh        re-encode movies/TV the Roku can't play (originals moved, not deleted)
Docs/01-design.md        design + package format (library.json schema)
Docs/release.md          signing key, packaging, store upload
Docs/store-checklist.md  Roku certification criteria and how Drive-In meets each
Docs/local/              the maintainer's personal working files — gitignored, never commit
```

## Commands

```sh
npm install
npm test                                   # python3 -m unittest discover -s tests
npx bsc                                    # compile/validate the Roku app (BrighterScript)
tools/sim.sh /run/media/$USER/DRIVE        # simulator
npm run deploy -- 192.168.x.y              # sideload to a Roku in developer mode
python3 prep/drivein_prep.py DRIVE [--offline] [--report] [--convert-home --originals DIR]
```

Run `npm test` and `npx bsc` before you call a change done. For screens, check the simulator or ask the
owner to look on the TV.

## Rules

- **Prep does the work, the app only draws.** The app never fetches, guesses or computes metadata.
  New data goes in prep → `library.json`, with a schema bump, and the app must still read older schemas.
- **Prep never changes videos silently.** It reports problems. The only time it writes to a video is
  `--convert-home`, which the owner opts into, moves the originals aside and never deletes.
- **Look (kOMA):**
  - Midnight background, Blue Graphite panels, and four accent palettes (tron, mclaren, ferrari, lambo).
  - JetBrains Mono, lowercase labels, a 2 px accent border on the focused item.
  - Whole posters only: never show half an item. One exception: the small screen size shows the
    top of the next row, dimmed, below the focused row so the library feels deeper.
  - Three screen sizes (settings): large (the original 7×2 grid), medium (5×2) and small (4 wide,
    one row plus the peek). They change the grids, nav bar and letter rail only. All sizes come from
    `viewSpec()` in common.brs. Title size (4 steps) and title bar background are settings too.
  - Everything is sized for the 1920×1080 safe area.
- **Home has an "i'm feeling lucky" button** at the top right. It's how to skip scrolling: it opens
  a random playable movie or show.
- **The first screen is the movies grid**, which is where people go most of the time.
  Nav: `home · movies · tv · [family videos] · search · settings`. Family videos only appear when the
  drive has a `Home Videos` folder.
- **Python:** keep prep as one file. Use the stdlib plus Pillow and numpy, plus ffmpeg/ffprobe on PATH.
  Add a test for every new naming rule.
- **Privacy:** the repo is public. Never commit real family names, a library listing or an
  `overrides.json`. Tests and docs use made-up names.
- **Secrets:** the TMDB key is read from `~/.config/drivein/tmdb_key` (never print it). The Roku dev
  password is only ever typed by the owner.
- **Versions:** bump `roku/manifest` and `package.json` together for any user-visible change.
- **Git:** work on a branch and open a PR. The maintainer merges.
