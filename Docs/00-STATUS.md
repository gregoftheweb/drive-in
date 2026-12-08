# Drive-In — status

**Version 0.11.0** (2026-12-08). 0.10.0 is installed and tested on a Roku Ultra.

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
- **I'm feeling lucky** (0.10): a button at the top right of home. Press up from the first row to
  reach it. It opens a random playable movie or show, never the same one twice in a row, and focus
  goes back to the button so you can roll again.
- **Tags** (0.11):
  - The approved list is `prep/tag-vocab.json`: 140 tags in 15 families (genre families, mood, setting,
    source, format, audience & occasion).
  - Tags live in `DRIVE/.drivein/tags.json`, which the AI writes and prep only reads and checks.
    Library schema 3.
  - The details page shows the tags as pills: the family name, then its tags. Press up from play to reach
    them. OK on a pill opens search with that tag, and search then shows exactly the titles with it.
  - Home has 3 random tag rows (tags with 8+ titles), picked fresh each visit, and a "christmas" row on
    top from Dec 1 to 26.
  - The maintainer's drive is fully tagged. The brief has a tagging step (9b).
- **Voice search** (0.11): the search keyboard takes voice (hold the mic button). Voice needs internet, so
  when the Roku is offline a line under the keyboard says to type instead. Test voice on the TV; the
  simulator can't do voice.
- **Simulator:** `tools/sim/slim.py` shrinks the art so a full drive fits the simulator's 32 MB.
- **Prep overrides:**
  - Movies: `"tmdb": "none"` for films set up by hand.
  - Episodes: `tmdb_ep`, `tmdb_movie`, `title`, `overview`, `still`.
  - Family videos: `year`, `date`, `frame`.
- **[AI-PREP-BRIEF.md](../AI-PREP-BRIEF.md)** is the setup doc. People give it to their AI assistant, which
  prepares the drive with them until every item is complete.

## Next

1. **Test 0.11 on the TV:** run `npm run deploy -- ROKU_IP`. The maintainer is living with the tags for a
   while. Tags show up with family prefixes, and agents flagged possible additions: fan edit, sports
   drama, thriller, an asia setting, an 1700s–1800s setting.
2. **Later tag ideas:** a mood for "feeling lucky", and pills on the show page (it shows a plain tag line).
3. **The Roku Channel Store:** publish Drive-In formally. The maintainer has ideas for making publishing
   go smoothly; hear them first.
4. The brief hasn't yet been tried end to end with a fresh assistant and a new user.

## Working files

The maintainer's own library sheets and rename logs are in `Docs/local/`, which is gitignored.
