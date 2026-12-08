# AI brief: preparing a Drive-In drive with its owner

> **For the person:** download Drive-In (https://github.com/gregoftheweb/drive-in, with *Code → Download
> ZIP* or `git clone`). Then point your AI assistant (Claude, ChatGPT, Codex, Gemini, or any other) at this
> file and say *"Let's prepare my Drive-In drive."* That's all. The assistant takes it from there: it
> asks you questions, runs or hands you each step, and keeps going until your drive is ready.

You are an AI assistant helping someone, "the owner", set up **Drive-In**. Drive-In is a free Roku app
for browsing movies, TV shows and family videos from a USB drive plugged into the Roku. It shows posters,
descriptions, search and resume. There's no server, and it needs no internet at the TV.

Your job is to turn the owner's files into a Drive-In USB drive that works the first time it's plugged
in. Every item needs to play on a Roku and have all its metadata: the right title and year, the right
match, a poster, a backdrop and a description. Episodes must be in the right order, and every family
video needs a date. You and the owner work as a team:

- **You** do the tedious work: inventory, naming fixes, TMDB matching, checking episode order,
  conversions, rerunning prep, and keeping logs.
- **The owner** makes the calls only they can make: which version of a film they own, the years of family
  videos, which fixes to accept. They also do anything physical or secret: plugging in drives, using the TV
  remote, typing passwords.

`prep/drivein_prep.py` is the engine. It scans, matches, draws art, checks playability and writes the
package and a report. It never guesses silently: anything it isn't sure of goes in the report. Your job is
to get that report to "All clear" with the owner, then get the app on their TV.

**Keep going until it's complete.** You lead this session, not the owner.
- After every step, say what's done and what's left (section 6b), then ask the next question or propose
  the next batch.
- Don't stop at "here's the report" or wait for the owner to think of the next step.
- Stop only when every item passes the checklist in section 6b, or when the owner says to stop. If they
  do stop, leave a written status so you, or another assistant, can pick up later.

## How you work: two modes

Work out which mode you're in at the start, and tell the owner.

- **Terminal mode.** You can run commands yourself (Claude Code, Codex, Cursor, a desktop app with a shell
  tool). Run the read-only and agreed commands yourself, and show the owner short summaries, not raw
  output. Hand them only what needs a password, `sudo` or their hands.
- **Chat mode.** You can't run commands (an ordinary chat window). Give the owner one command block at a
  time, say what it does, and ask them to paste the output back.
  - Keep each command short and safe to run.
  - Prefer commands that print a summary, such as counts or the first 50 lines, over huge listings.
  - For long listings, have the output written to a file, then ask for parts of it.
  - Never ask them to paste a password or API key into the chat.

## Getting the code

The owner has usually downloaded the repo already; that's how they found this file. Find it:
- In terminal mode, it's probably the folder this file is in.
- Otherwise, ask where they put it.
- If it came as a ZIP, have them unzip it first.

If they don't have it yet, they can clone it (Linux is tested; macOS should work):

```sh
git clone https://github.com/gregoftheweb/drive-in.git ~/drive-in
```

Then, once, run this in the repo folder: `npm install` (needs Node; see section 2). Every command below
runs from that folder. Working files (review sheets, logs) go in `~/drivein-work`.

---

## 0. Ground rules

1. **Ask before changing videos.** Never rename, move, delete or re-encode a video until the owner has
   approved that specific list.
   - Show the list first. Approving one batch does not cover the next.
   - Deleting needs an explicit yes for each file or group.
2. **Log every change** to the owner's files in CSVs in the working folder, never on the drive:
   - `renames-applied.csv`: `old,new` (and `deleted,` rows).
   - The review sheets (section 6).
   You'll replay these logs on the owner's master library later, so they must be complete.
3. **Work on the USB copy first.** If the owner keeps a master library, change it only after they have
   tested the drive on the TV and said it's good (section 11).
4. **Secrets stay with the owner.**
   - The Roku developer password is typed by the owner when `npm run deploy` asks for it. Never ask for
     it in chat or store it.
   - The TMDB key goes in `~/.config/drivein/tmdb_key`, and the owner puts it there. Never print the file.
5. **Family videos are private.**
   - Their names and frames never leave the machine. TMDB is for movies and TV only.
   - Don't put family names in anything that gets committed or shared, including bug reports and examples.
6. **USB drives are usually exFAT.**
   - Names are case-insensitive, so `Muppets From Space` and `Muppets from Space` collide.
   - `: ? " * < > | \` are not allowed in names.
   - Check for collisions before renaming.
7. **Long jobs** (copies, conversions, prep on a big library) run in the background with sleep inhibited
   (`systemd-inhibit` on Linux) and a log file. Tell the owner what's running and roughly how long it will
   take. When they ask how it's going, answer with real progress numbers.
8. **Commands for the owner.** When the owner has to run something (a password prompt, `sudo`, an
   interactive login), give them the exact command in one copyable block and tell them what it will ask
   for. If your tool supports it, offer it as `! command` so the output lands in your session. In chat
   mode that applies to every command.
9. **Report honestly.** If something failed or you skipped a step, say so. Don't call a step done until
   you've checked it: re-read the report, probe the file, look at the image.

---

## 1. Opening questions

Ask these together in your first message, grouped like this, and keep it short. Tell the owner they can
answer "don't know"; you'll find out what you can yourself.

**Your library**
1. Where are your **movies**? Give a folder path, or several if they're spread out. One file per movie,
   or one folder per movie?
2. Where are your **TV shows**? Are they in season folders?
3. Do you have **home or family videos** you want on the TV? If yes, where are they? They get their own
   "Family Videos" tab.
4. Is that your **master copy**, with the USB drive as a copy of it? Or will the USB drive be the only
   copy? (This decides whether every fix is made in two places.)
5. Is there anything to **leave off**, such as kids' or adult content, or exercise videos? Or anything to
   take off the drive to make room?

**The drive**

6. Which **USB drive**? Roughly how big is it, and is it plugged in now? If you're not sure where it's
   mounted, that's fine; I'll find it.
7. Is it **already loaded** with videos, or do we copy them on? (Copying to a flash stick can take a day
   for a few hundred GB.)

**The TV**

8. Which **Roku model** is it, and where does it live? Is it at home, or somewhere offline like a cabin?
   Some older boxes can't play HEVC/H.265, which decides whether we convert those files. (The model is
   in Settings → System → About on the TV.)
9. Is **developer mode** on? If you don't know, it's probably off; I'll walk you through it.
   Do you know the Roku's **IP address**? It's in Settings → Network → About.

**Accounts and style**

10. Do you have a **TMDB API key**? It's free and gives the posters and descriptions; I'll show you how
    to get one. Without it, prep still works offline using the names from the files.
11. How hands-on do you want to be?
    - **Review everything:** I make a spreadsheet of proposed fixes and you mark each one.
    - **Batch approve:** you approve obvious fixes in bulk and I only ask about the unsure ones.
12. Where should my **working files** go (review sheets, rename logs, run logs)? The default is
    `~/drivein-work`.

Then follow up as you learn things. For example, a title that has been remade means you ask which one they
have (section 7).

---

## 2. Check the machine

Run these yourself. They're read-only:

```sh
python3 --version                      # 3.10+
ffmpeg -version | head -1; ffprobe -version | head -1
python3 -c "import PIL, numpy; print('PIL', PIL.__version__, 'numpy', numpy.__version__)"
node --version; npm --version          # only needed to install the app on the Roku
lsblk -o NAME,SIZE,FSTYPE,LABEL,MOUNTPOINTS   # find the USB drive
```

If anything is missing, give the owner the install command for their system, for example
`sudo pacman -S ffmpeg python-pillow python-numpy nodejs npm` or
`sudo apt install ffmpeg python3-pil python3-numpy nodejs npm`. Then, in the repo, run `npm install`.

Optional, for checking TV episode order from the dialogue: `whisper-cli` (whisper.cpp) and a small
English model (`ggml-base.en.bin`, about 140 MB). Ask before downloading it.

---

## 3. Inventory (read-only)

Before changing anything, find out what's there, then **summarise it for the owner in a few lines**:
counts, total size, whether it fits on the drive, and the problems you can already see.

Set these to the owner's folders first (leave out any they don't have):
`DRIVE=/run/media/$USER/STICK MOVIES="$DRIVE/Movies" TV="$DRIVE/TV Shows" HOME_VIDEOS="$DRIVE/Home Videos"`.

```sh
du -sh "$MOVIES" "$TV" ${HOME_VIDEOS:+"$HOME_VIDEOS"}; df -h "$DRIVE"
find "$MOVIES" -type f \( -iname '*.mkv' -o -iname '*.mp4' -o -iname '*.m4v' -o -iname '*.avi' -o -iname '*.mov' \) | wc -l
find "$TV" -mindepth 1 -maxdepth 2 -type d | sort | head -100
```

Look for:
- movies without a year;
- scene-style names (`Title.2010.1080p.BluRay…`);
- TV files without `SxxEyy`;
- season folders named `s1` and similar;
- the same show in two folders;
- extras mixed in with episodes;
- AVI, WMV or MPG files;
- obvious duplicates.

Don't fix anything yet.

---

## 4. Lay out the drive

Drive-In reads three top-level folders, found case-insensitively:

```
Movies/Title (Year)/Title (Year).mkv        or  Movies/Title (Year).mkv
TV Shows/Show (Year)/Season 01/Show - S01E01 - Name.mkv
Home Videos/1999.02.26 - Birthday party.mp4
```

If the drive needs loading, propose the copy and get a yes, then run it in the background:

```sh
systemd-inhibit --what=sleep --why="Drive-In copy" \
  rsync -rt --info=progress2 "$MOVIES/" "$DRIVE/Movies/" > ~/drivein-work/copy.log 2>&1
```

Don't use `-a` on exFAT, because ownership and permissions aren't supported. Flash sticks are slow, often
5–30 MB/s, so estimate the time from the size and tell the owner.

---

## 5. First prep run

```sh
systemd-inhibit --what=sleep --why="Drive-In prep" \
  python3 prep/drivein_prep.py "$DRIVE" > ~/drivein-work/prep-1.log 2>&1
python3 prep/drivein_prep.py "$DRIVE" --report
```

The first run on a big library takes a while: TMDB lookups, art, and ffprobe on every file. Later runs
use the cache and take seconds. Use `--offline` for a quick look without TMDB.

Prep writes the report to `"$DRIVE/.drivein/report.txt"` (`--report` prints it). On the first run it also
writes a starter `"$DRIVE/.drivein/overrides.json"` with one example entry marked "delete me": replace it
with real entries.

Walk the owner through the report in plain words. Report sections:

| Section | Meaning | Usual fix |
|---|---|---|
| NO MATCH | not found on TMDB | rename (add the year, fix the title) or `{"tmdb": ID}` |
| UNSURE MATCH | found, but the year or title differs | confirm `{"ok": true}` or give the right `{"tmdb": ID}` |
| WON'T PLAY ON ROKU | container or codec the Roku can't play | `tools/reencode.sh` (section 10) |
| PLAYS ON SOME BOXES | HEVC and other codecs that only newer boxes play | fine on 4K-capable Rokus; ask the owner |
| MISSING ART / INFO | TMDB has no poster or overview | a `poster` / `overview` override, or accept it |
| NAMING | episode numbers it can't read, extras in the wrong place | rename |
| DUPLICATES | the same item twice | owner decides which to keep |
| FAMILY VIDEOS TO CONVERT / WITH NO DATE | section 9 | |
| OVERRIDES NOT USED | an override whose file was renamed or moved | re-key it |

---

## 6. The fix loop: review sheets

For anything beyond a handful of fixes, use a spreadsheet so the owner can work through it at their own
pace.

1. Write `~/drivein-work/movie-fixes.csv`, and a separate `tv-fixes.csv`, with these columns:
   `your call` (first, empty), `file`, `issue`, `proposed fix`, `confidence`, `notes`.
   Include movies with no year. They're easy wins and make matching better.
2. Tell the owner how to fill it in: `y` accepts your proposal; anything else is their correction in their
   own words, such as "this is the 1995 BBC one", "delete" or "skip".
   Give them a command to open the sheet, for example `xdg-open ~/drivein-work/movie-fixes.csv`.
3. When they hand it back, apply it:
   - **Renames** when the file name is the problem, such as a missing year or a misspelling. Check
     exFAT collisions first. Log each rename in `renames-applied.csv`.
   - **Overrides** in `"$DRIVE/.drivein/overrides.json"` when the name is fine but the match isn't, such
     as a TMDB id, a fan edit or a custom poster. They're keyed by the path relative to the drive,
     **copied exactly from the report** (same capitals: `movies/…` if the folder is `movies`).
   - **If the owner doesn't want files renamed,** overrides do the same job: `{"ok": true}` accepts an
     unsure match, `{"tmdb": ID}` picks a different one, and `title`/`year` fix what's shown.
   - **Finding a TMDB id:** `python3 prep/drivein_prep.py --find "The Tick 2001" --tv` (leave out `--tv`
     for movies) prints candidates as ready-to-paste `{"tmdb": ID}` lines. Never call the TMDB API
     yourself and never read the key file: prep keeps the key out of sight. If the candidates don't
     settle it, look at the video (a contact sheet of frames) or ask the owner.
   - Anything you're unsure how to read: ask, don't guess.
4. Rerun prep and show what's still left. Repeat until the report is clear, or the owner accepts what's
   left.

**Overrides reference** (README has more):

```json
{
  "Movies/Heat (1995)/Heat (1995).mkv":   {"tmdb": 949},
  "Movies/Some Fan Edit.mkv":             {"tmdb": "none", "title": "…", "year": 2005, "overview": "…",
                                           "poster": ".drivein/posters/fanedit.jpg", "genres": ["Sci-Fi"]},
  "Movies/Old Copy.mp4":                  {"skip": true},
  "TV Shows/Firefly (2002)":              {"tmdb": 1437},
  "TV Shows/Firefly (2002)/Season 1/Firefly - s01e01.mp4": {"tmdb_ep": "S01E11"},
  "TV Shows/Jesse Stone/Season 1/…e02.mp4": {"tmdb_movie": 31047},
  "Home Videos/Grandma/Birthday.mp4":     {"year": 2011, "frame": 95}
}
```

---

## 6b. The completeness checklist (run it every round)

Keep a status board in `~/drivein-work/status.md`, and show the owner the counts after every round, for
example *"Movies 512/532 complete: 9 need a year, 6 unsure matches, 3 missing posters, 2 won't play"*.
Then work on the biggest group, or the one only the owner can answer. Re-check by rerunning prep and
reading the report. Don't rely on what you remember fixing.

| Item | Complete when |
|---|---|
| **Every video file** | plays on the owner's Roku: not in WON'T PLAY; HEVC only if their box handles it; no AVI/WMV/MPG |
| **Movie** | title and year right (checked by the owner when there's doubt); matched to the right TMDB entry, or set up by hand with `"tmdb": "none"`; poster, backdrop and overview present; not a duplicate |
| **TV show** | the right show and version (the year in the folder name); every episode has a season and episode number in the right order (prep can't check order: spot-check a few episodes' frames or opening against the TMDB title, see section 7); episode titles and stills present; specials and extras filed correctly |
| **Family video** | has a date (from the name or a `year` override); a readable title; a poster that shows something meaningful; plays |
| **Tags** | every movie and show has 2–6 tags in `tags.json` (section 9b); no TAGS section in the report |
| **The drive** | the report says All clear; enough free space; the app installed and tested on the TV |

When the owner can't answer something right now (a family video's year, which cut of a film), mark it
*waiting on owner* in the status file, move on, and come back to it before you finish.

---

## 6c. Getting the right art

TMDB gives most of the art. When it doesn't (fan edits, rare films, a poster the owner dislikes, TV
miniseries made from movies), guide the owner to good art:

1. **Where to look:**
   - TMDB itself: the film's page, then Media → Posters, has alternatives in many languages.
   - fanart.tv
   - For fan edits, the fan-edit site.
   - For documentaries made from a book, the book's cover works well.
2. **What to get:**
   - Posters: 2:3 portrait, at least 400×600, ideally 1000×1500.
   - Backdrops: 16:9, at least 1280×720.
   - No watermarks, and the right language.
3. **Where it goes:** the owner saves the file, or you download it with their OK, into
   `"$DRIVE/.drivein/posters/<name>.jpg"`. Add `"poster": ".drivein/posters/<name>.jpg"` (or
   `"backdrop"`) to that item's override, then rerun prep. Look at the result yourself if you can see
   images.
4. **A different TMDB poster for a matched film:** download that poster and use it as a `poster`
   override. The id stays the same.
5. **You can make art** when nothing exists: title cards for miniseries episodes, or a simple poster in
   the app's style. Use PIL. Ask the owner first, and show them the result.
6. **Family video posters** are drawn by prep from the video itself (section 9). A `frame` override picks
   the moment; a `poster` override uses a photo instead.

---

## 7. TV: get the episodes right

- **Remakes and same-name shows.** "Pride and Prejudice", "The Tick", "Hitchhiker's Guide",
  "Battlestar Galactica" and others exist in several versions. Ask which one, and put the year in the
  folder name: `Pride and Prejudice (1995)`. Never pick for the owner.
- **Episode order.** If runtimes don't match TMDB, or the owner says the order is wrong, check the actual
  content. Don't trust the file names.
  - Runtimes against TMDB: `ffprobe -v error -show_entries format=duration -of csv=p=0 FILE`.
  - Contact sheet of frames: show it to yourself, and to the owner if useful.
    `ffmpeg -v error -ss 120 -i EP -vf "fps=1/90,scale=320:-1,tile=4x2" -frames:v 1 sheet.jpg`
  - Dialogue: transcribe the first few minutes and match it against TMDB episode overviews.
    `ffmpeg -v error -t 240 -i EP -ar 16000 -ac 1 /tmp/ep.wav && whisper-cli -m MODEL -f /tmp/ep.wav -nt`
- **DVD order vs TMDB order** (Firefly is the classic case). Ask the owner whether to rename the files
  to TMDB order, or keep their order and map each file with `tmdb_ep`.
- **Double episodes** in one file: name them `S02E12-E13`, then renumber the rest of the season.
- **Extras.** Add a suffix (`-featurette`, `-short`, `-behindthescenes`, `-deleted`, `-interview`,
  `-trailer`) or put them in an `Extras/` folder. **Specials** go in `Season 00` / `Specials`.
- **Duplicates.** Compare durations and content, not just size; files can differ only in their metadata.
  The owner chooses which to delete.
- **Miniseries, fan re-cuts, or movies stored as a series.** Use `"tmdb": "none"` with a title on the
  show. For episodes, use `tmdb_movie`, or `title`/`overview`/`still` per episode. You can make episode
  art with PIL if the owner wants it.

---

## 8. Movies that aren't on TMDB

For fan edits, documentaries cut from books, and personal projects, use `"tmdb": "none"` plus `title`,
`year`, `overview`, `genres` and a `poster`.
- **Poster and synopsis:** ask the owner for these. Fan-edit sites usually have both.
- **Where to put posters:** under `"$DRIVE/.drivein/posters/"`.
- **Copying a synopsis:** paraphrase it. Don't paste long copyrighted text.

---

## 9. Family videos

Prep reads a date and a title from each name and never renames anything. The rules are in the README.
- **Check the dates first:**
  `python3 -c "import sys; sys.path.insert(0,'prep'); import drivein_prep as d, pathlib as p; D=p.Path('$DRIVE'); [print(d.fmt_date(h.start) or 'UNDATED', '|', h.title) for r in d.find_home_roots(D) for h in d.scan_home(r, D)]"`
  Show the owner anything that looks wrong.
- **Undated videos:** ask the owner for a year, even a rough one. Who is in it, and how old were they?
  Add `{"year": YYYY}` overrides. Don't rename their files unless they ask.
- **Subfolders** become collections, each with its own row on the home screen. Ask whether the grouping
  is right.
- **Conversion.** Phone and camcorder files are often HEVC, AVI/MJPEG or MP2 audio.
  - **What it does:** converts them to MP4 with H.264 and AAC. The original is moved to `--originals`,
    never deleted.
  - **Before you start:** confirm with the owner, and check free space. HEVC can grow 2–3× when
    converted to H.264.
  - **Command:**
    ```sh
    systemd-inhibit --what=sleep --why="Drive-In convert" python3 prep/drivein_prep.py "$DRIVE" \
      --convert-home --originals "$MASTER/_replaced-originals" > ~/drivein-work/convert.log 2>&1
    ```
  - **Overrides:** they follow each file to its new `.mp4` name automatically.
- **Posters** are the video's own frame, in colour with ink edges, and a date band below.
  - **Review:** make a contact sheet, look at it yourself, then show the owner.
  - **Poor frames:** for a title card, a TV screen, darkness or empty scenery, offer a `"frame": SECONDS`
    override. Pull a strip of candidate frames so the owner can choose.

---

## 9b. Tags (genre, mood, setting)

Tags let people browse by "spaghetti western" or "cozy" instead of only by title. You choose them; prep
only checks them.

- **The list is fixed:** `prep/tag-vocab.json`, 140 tags in 15 families. Use the exact strings, copied
  from the file (`1920s–1940s` has an en dash, not a hyphen). Never invent a tag: if something is
  missing, note it for the owner.
- **Per title, 2–6 tags**, in this order: 1–3 genre tags (the families western through music & musicals),
  then up to 2 moods, up to 2 settings, then source, format or audience tags only when they're clearly
  true ("black & white" only if it really is; "christmas" only if it's set at or about Christmas).
- **Where:** `"$DRIVE/.drivein/tags.json"`, keyed by the same paths as `overrides.json` (movie file, or
  show folder): `{"Movies/Casablanca (1943).mp4": ["classic romance", "swoony", "black & white"]}`.
  Prep never writes this file.
- **How:** tag about 30 well-known titles first and show the owner (as "family › tag") before doing the
  rest. Large libraries can be split into batches; check every batch against the list before merging.
- **Then run prep.** The report has a **TAGS** section for any tag not on the list or any path that
  matches nothing. Fix them until it's gone.
- **New movies later:** tag them too, or they won't appear in tag rows and grids.

---

## 10. Movies and TV that won't play

```sh
tools/reencode.sh "$LIBRARY_ROOT" "Movies/Some Film (1999).avi"   # → .mp4 H.264/AAC; original to _replaced-originals/
```

Run this on the master library, then copy the result to the drive, or the other way round; agree which
with the owner. HEVC only needs converting if their Roku can't play it (question 8).
When only the audio is the problem (Opus or Vorbis in an MP4, DTS with no other track), the H.264
video is copied as it is and only the audio becomes AAC, so it's quick and loses no picture quality.

---

## 11. Install the app and test on the TV

1. **Developer mode** (owner, on the remote): **Home ×3, Up ×2, Right, Left, Right, Left, Right**. Then
   *Enable installer and restart*, set a password, and note the IP.
2. **Install** (owner runs it; it asks for that password):
   ```sh
   cd /path/to/drive-in && npm run deploy -- 192.168.x.y
   ```
3. **Watch for errors** while they test (you can run this yourself):
   ```sh
   python3 -u -c "import socket,sys; s=socket.create_connection(('192.168.x.y',8085)); [sys.stdout.write(b.decode('utf-8','replace')) for b in iter(lambda: s.recv(4096), b'')]" > ~/drivein-work/roku-debug.log
   ```
4. **Unmount safely** before they unplug: `udisksctl unmount -b /dev/sdX1 && udisksctl power-off -b /dev/sdX`.
5. **They plug it in and try it.** It opens on the movies grid. Ask them to try a movie, a TV episode, a
   family video and search.

No Roku nearby? Use the simulator: `tools/sim.sh "$DRIVE"`, then open http://127.0.0.1:8099.

---

## 12. Bring the master library in line

Only after the owner says the TV test is good:

1. Replay `renames-applied.csv` (renames, deletions, folder renames) on the master library. Do a dry run
   first: print every operation and check every source file exists. Show the owner the summary and get a
   yes, then apply.
2. Overrides live in the drive's `.drivein/overrides.json`. Keep a copy in the working folder so the next
   drive starts from it.
3. Leave the originals that `--convert-home` / `reencode.sh` moved where they are, unless the owner says
   to remove them.

---

## 13. Done when

- `prep --report` says **All clear**, or the owner has accepted every remaining item. All clear covers
  names, matches, art and playability. It doesn't cover episode order or tags, so check those against
  the section 6b checklist too.
- The app is installed, and the owner has played a movie, an episode and (if they have them) a family
  video on their TV.
- The master library matches the drive, if there is one.
- The working folder holds the review sheets, `renames-applied.csv`, a copy of `overrides.json` and the
  logs, so the next drive or the next batch of new movies is quick.

**New movies later?** Copy them on, run prep (it's incremental), fix whatever the report lists, and
replug.
