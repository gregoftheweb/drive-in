# Drive-In — status

**Version 0.9.0** (2026-12-07). Installed and tested on a Roku Ultra.

## Done

- **App:**
  - Movies and TV browser, with home rows, search, resume and continue watching.
  - Four palettes. A–Z rail on the movie and TV grids.
- **Family videos (0.9):**
  - Prep reads `Home Videos/` and takes a date and title from each name. It never renames files.
  - The "family videos" tab appears only when the drive has the folder. It shows the videos oldest first,
    with a decade rail.
  - Each subfolder (collection) gets its own row on the home screen.
  - Posters use a frame chosen from 12 candidates, in colour with ink edges, and a date band coloured by
    decade.
  - `--convert-home` re-encodes HEVC, AVI/MJPEG and MP2 to H.264/AAC. Originals are moved, never
    deleted.
- **Opens on the movies grid** (0.9). Home stays the first tab.
- **Prep overrides:**
  - Movies: `"tmdb": "none"` for films set up by hand.
  - Episodes: `tmdb_ep`, `tmdb_movie`, `title`, `overview`, `still`.
  - Family videos: `year`, `date`, `frame`.
- **[AI-PREP-BRIEF.md](../AI-PREP-BRIEF.md)** is the setup doc. People give it to their AI assistant, which
  prepares the drive with them until every item is complete.

## Next

- More app changes the maintainer has planned (not yet specified).
- The brief hasn't yet been tried end to end with a fresh assistant and a new user.

## Working files

The maintainer's own library sheets and rename logs are in `Docs/local/`, which is gitignored.
