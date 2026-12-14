# Drive-In — status

**Version 0.14.0** (2026-12-14), installed on a Roku Ultra (OS 16.0.4).

**Roku Channel Store:** channel ID 901407, US only, Personal Media. 0.12.1 is live (submitted
2026-12-08). 0.14.0 was submitted on 2026-12-14; 0.13.0 was never submitted. 0.14.0's static analysis
was clean apart from the dialog-beacon reminder, which doesn't apply. App Behavior Analysis passed all 4
tests on Roku's own device (a Premiere+ with no drive).
- The submission's deep-link test ID is `a0bae6781ddc`, a movie on the owner's drive. With no drive,
  0.14.0 plays the first demo film instead, and the demo films stream from the Internet Archive. If
  the Archive is slow, the content-play and screensaver tests fail: wait and run them again. **While a release is scheduled, don't change anything in the
dashboard: any edit cancels it.**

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
- **Where to get prep** (0.11.1): with no drive, or a drive that isn't prepared (or can't be read), the
  start screen shows "new to drive-in?", the repo address and a QR code for it
  (`roku/images/setup-qr.png`, made with `qrencode`).
- **Drive swaps** (0.11.2): the library loader keeps watching after it loads, using USB add/remove events
  plus a 3 s re-check. If the drive is unplugged, the app saves playback, closes everything, shows the
  start screen, and reloads when a prepared drive comes back. An unreadable library is no longer final:
  it is picked up once fixed and replugged. Back on the start screen leaves the app.
- **Store readiness** (0.11.3–0.12.0): `AppLaunchComplete`; deep links (`contentId` = item key);
  `npm run package` (signed .pkg, key backup in ~/.config/columbiafoundry/roku); `npm run cert` (Roku's
  static analysis, needs Java 25+). Checklist: [store-checklist.md](store-checklist.md),
  [release.md](release.md).
- **Large: titles on posters** (0.14.0): a settings checkbox ("on poster (large)", off by default)
  puts the title bars of medium and small on the large grid too.
- **Deep links** (0.14.0): with the demo library (no drive), a key it doesn't have plays its first film
  instead of nothing, so a link to a movie on the owner's drive still plays something for Roku's testers.
- **Screen sizes** (0.13.0): settings has screen size (large, medium, small), title size (s–xl),
  title bar background (sheer–dark) and colour. Medium and small put each title in a bar over the
  poster (accent border, see-through, centred, one line for most titles). Small is 4 posters wide with
  the focused title and year under the row and the next row peeking below. The letter rail grows the
  letters near focus in every size. Home, search, details and the player are unchanged.
- **Demo library** (0.12.0): with no usable drive, the start screen offers "watch the demo films": five
  public-domain films streamed from the Internet Archive (`tools/demo/films.json` →
  `tools/demo/build.py` → `roku/demo/`). A prepared drive replaces it; a deep link with no drive uses it.
  Tabs now follow the library (no tv tab without shows).
- **Brief dry run** (2026-12-08): a fresh assistant prepared the "transfer" stick from the brief alone.
  Fixes: `prep --find` for TMDB ids (it had called the API by hand and printed the key), override keys
  copy the report's capitals, `ok: true` when renames are refused, episode order and tags in the
  checklist.
- **Opus audio** (2026-12-08): Opus in an MP4 is silent on the Roku Ultra. Prep now reports Opus/Vorbis-only
  MP4s as WON'T PLAY, and `tools/reencode.sh` copies H.264 video untouched and only re-encodes the audio.
  My Man Godfrey in the master library is fixed (original in `_replaced-originals/`); the transfer
  stick's copy still needs the fixed file.
- **Certification fixes** (0.12.1): `rsg_version=1.3` (packages set minimum firmware 15.1.0 at upload),
  deprecated manifest fields removed, and memory warnings drop cached tab screens.
- **Store listing:** descriptions, the icon as poster, and 6 screenshots taken with
  `SIM_SHOTS=60 tools/sim.sh` (copies in `Docs/local/store-shots/`). Privacy and terms use
  columbiafoundry.com/privacy/ and /terms/; support is support@columbiafoundry.com.
- **Simulator:** `tools/sim/slim.py` shrinks the art so a full drive fits the simulator's 32 MB.
- **Prep overrides:**
  - Movies: `"tmdb": "none"` for films set up by hand.
  - Episodes: `tmdb_ep`, `tmdb_movie`, `title`, `overview`, `still`.
  - Family videos: `year`, `date`, `frame`.
- **[AI-PREP-BRIEF.md](../AI-PREP-BRIEF.md)** is the setup doc. People give it to their AI assistant, which
  prepares the drive with them until every item is complete.

## Next

1. **Later tag ideas:** a mood for "feeling lucky", and pills on the show page (it shows a plain tag line).
2. **After certification:** if Roku sends findings, fix them, bump the version, then `npm run package`,
   upload with minimum firmware 15.1.0, and resubmit (Docs/release.md). Once live, put the store link in
   the README and maybe add a Drive-In page on columbiafoundry.com (the listing's "learn more" link
   points to GitHub for now).
3. **`tools/reencode.sh`:** a full re-encode keeps the old extension (`.avi` holding MP4), so prep still
   rejects the file. The output should be renamed to `.mp4`, and overrides/tags re-keyed.
4. **The maintainer's library:** two family videos can't be read ("moov atom not found"). The "transfer"
   test stick holds the dry run's `.drivein`, plus the old one set aside as `.drivein.before-dryrun`;
   keep one of them.
5. **Demo library:** five films. More would make a better demo; add only films whose public-domain
   status is well established (`tools/demo/films.json`).

## Working files

The maintainer's own library sheets and rename logs are in `Docs/local/`, which is gitignored.
