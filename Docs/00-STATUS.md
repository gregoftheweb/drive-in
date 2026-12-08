# Drive-In — status

**Version 0.10.0** (2026-12-07). 0.9.0 is installed and tested on a Roku Ultra.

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
- **Prep overrides:**
  - Movies: `"tmdb": "none"` for films set up by hand.
  - Episodes: `tmdb_ep`, `tmdb_movie`, `title`, `overview`, `still`.
  - Family videos: `year`, `date`, `frame`.
- **[AI-PREP-BRIEF.md](../AI-PREP-BRIEF.md)** is the setup doc. People give it to their AI assistant, which
  prepares the drive with them until every item is complete.

## Next

1. **Test "I'm feeling lucky" on the TV:** run `npm run deploy -- ROKU_IP`, then commit and open the PR.
2. **Genre and sub-genre tags** (planned first):
   - **Tag list:** a fixed list of about 80–120 tags (neo-noir, heist, screwball comedy, space opera…),
     plus a few mood and era tags. The maintainer approves the list before any tagging.
   - **Tagging:** the AI gives each movie 2–6 tags from the list. TMDB keywords are hints only.
     Start with a trial of about 30 well-known films for the maintainer to check, then do the rest.
   - **Storage:** tags go in `DRIVE/.drivein/tags.json`. Like `overrides.json`, it lives on the drive,
     never in the repo, and prep never overwrites it. Prep merges the tags into `library.json`, with a
     schema bump.
   - **App:** tags are searchable and shown on the details page. Home can get rotating tag rows, and
     "feeling lucky" may later take a mood.
   - **TV and the brief:** shows get tags too. AI-PREP-BRIEF.md gets a tagging step that uses the same
     list.
3. **The Roku Channel Store:** publish Drive-In formally. The maintainer has some ideas for making
   publishing go smoothly; they're on the agenda for the next session.
4. The brief hasn't yet been tried end to end with a fresh assistant and a new user.

## Working files

The maintainer's own library sheets and rename logs are in `Docs/local/`, which is gitignored.
