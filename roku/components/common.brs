' Shared helpers: kOMA theme, fonts, time formatting, watch progress.

function theme() as object
    return {
        bg: "0x0A0D12FF",       ' Midnight
        panel: "0x151B25FF",    ' Blue Graphite
        text: "0xE9EEF5FF",     ' Ice White
        muted: "0x8692A3FF",    ' Steel Blue
        dim: "0x3A4452FF",      ' disabled letters, empty tracks
        warn: "0xFF3245FF"
    }
end function

function palettes() as object
    return [
        { id: "tron", name: "tron aqua", color: "0x23C8FFFF" },
        { id: "mclaren", name: "mclaren", color: "0xFF8700FF" },
        { id: "ferrari", name: "ferrari", color: "0xFF3245FF" },
        { id: "lambo", name: "lambo", color: "0x68DC45FF" }
    ]
end function

function paletteById(id as dynamic) as object
    for each p in palettes()
        if p.id = id then return p
    end for
    return palettes()[0]
end function

function accent() as string
    id = m.global.palette
    if id = invalid then id = "tron"
    return paletteById(id).color
end function

function font(size as integer, bold = false as boolean) as object
    f = CreateObject("roSGNode", "Font")
    if bold
        f.uri = "pkg:/fonts/JetBrainsMono-Bold.ttf"
    else
        f.uri = "pkg:/fonts/JetBrainsMono-Regular.ttf"
    end if
    f.size = size
    return f
end function

' ---------------------------------------------------------------- screen size (settings)
' Three layouts for different TVs, picked in settings and kept in the registry: "large" is the original
' 7 × 2 grid; "medium" and "small" use bigger posters with the title in a bar over the poster. ts are the
' four title sizes (s, m, l, xl); in large they size the captions under the posters.
function uiSize() as string
    if m.global <> invalid and m.global.hasField("uiSize") and m.global.uiSize <> invalid and m.global.uiSize <> "" then return m.global.uiSize
    return "large"
end function

function viewSpec(size = "" as string) as object
    if size = "" then size = uiSize()
    if size = "small"
        return { size: "small", cols: 4, rows: 1, w: 360, h: 540, gx: 36, top: 150, bars: true, strip: true, peek: true, noHeading: true,
            ts: [30, 36, 42, 48], head: 56, cnt: 30, headY: 130, mark: 42, tab: 33,
            rail: { cx: 1780, base: 28, step: 29, grow: 66 } }
    else if size = "medium"
        return { size: "medium", cols: 5, rows: 2, w: 252, h: 378, gx: 44, gy: 30, top: 222, bars: true,
            ts: [24, 28, 32, 36], head: 50, cnt: 28, headY: 138, mark: 38, tab: 30,
            rail: { cx: 1780, base: 24, step: 29, grow: 52 } }
    end if
    return { size: "large", cols: 7, rows: 2, w: 200, h: 300, gx: 32, gy: 36, top: 232, bars: largeBars(),
        ts: [18, 21, 24, 27], head: 44, cnt: 24, headY: 150, mark: 34, tab: 26,
        rail: { cx: 1780, base: 20, step: 28, grow: 44 } }
end function

' title size 0..3 (s, m, l, xl); m is the default
function titleIdx() as integer
    if m.global <> invalid and m.global.hasField("titleSize") and m.global.titleSize <> invalid then return m.global.titleSize
    return 1
end function

function titlePx(size = "" as string) as integer
    return viewSpec(size).ts[titleIdx()]
end function

' darkness of the title bar's background: sheer, light, medium (default), dark
'  large size only: titles in bars over the posters instead of captions below (a settings checkbox)
function largeBars() as boolean
    return m.global <> invalid and m.global.hasField("largeBars") and m.global.largeBars = true
end function

function barAlphas() as object
    return [0.3, 0.5, 0.65, 0.85]
end function

function barAlpha() as float
    i = 2
    if m.global <> invalid and m.global.hasField("barBg") and m.global.barBg <> invalid then i = m.global.barBg
    return barAlphas()[i]
end function

' Word-wrap for the monospace font (each character is 0.6 of the font size wide): at most cpl characters a
' line, breaking only between words unless one word is longer than a line; "…" if it runs past maxLines.
function wrapTitle(text as string, cpl as integer, maxLines as integer) as object
    if cpl < 4 then cpl = 4
    lines = []
    cur = ""
    for each w in text.split(" ")
        while Len(w) > cpl
            if cur <> ""
                lines.push(cur)
                cur = ""
            end if
            lines.push(Left(w, cpl))
            w = Mid(w, cpl + 1)
        end while
        if cur = "" then
            cur = w
        else if Len(cur) + 1 + Len(w) <= cpl
            cur = cur + " " + w
        else
            lines.push(cur)
            cur = w
        end if
    end for
    if cur <> "" then lines.push(cur)
    if lines.count() > maxLines
        cut = []
        for i = 0 to maxLines - 1
            cut.push(lines[i])
        end for
        last = cut[maxLines - 1]
        if Len(last) > cpl - 1 then last = Left(last, cpl - 1)
        cut[maxLines - 1] = last + "…"
        lines = cut
    end if
    return lines
end function

' fonts by size, made once per component (the rail changes sizes on every key press)
function cachedFont(size as integer, bold = false as boolean) as object
    if m.fontCache = invalid then m.fontCache = {}
    k = size.toStr()
    if bold then k = k + "b"
    if not m.fontCache.doesExist(k) then m.fontCache[k] = font(size, bold)
    return m.fontCache[k]
end function

' Make a Label with our font and colour.
function mkLabel(parent as object, text as string, size as integer, color as string, bold = false as boolean) as object
    l = parent.createChild("Label")
    l.font = font(size, bold)
    l.color = color
    l.text = text
    return l
end function

' 6720 -> "1h 52m"; 2700 -> "45m"
function fmtDuration(sec as integer) as string
    if sec < 60 then return ""
    mins = int((sec + 30) / 60)
    h = int(mins / 60)
    mm = mins mod 60
    if h > 0 then return h.toStr() + "h " + mm.toStr() + "m"
    return mm.toStr() + "m"
end function

' 4324 -> "1:12:04"; 125 -> "2:05"
function fmtClock(sec as integer) as string
    h = int(sec / 3600)
    mm = int((sec mod 3600) / 60)
    ss = sec mod 60
    s = ss.toStr()
    if ss < 10 then s = "0" + s
    if h > 0
        mstr = mm.toStr()
        if mm < 10 then mstr = "0" + mstr
        return h.toStr() + ":" + mstr + ":" + s
    end if
    return mm.toStr() + ":" + s
end function

' "1998 · 1h 57m · R · HD"
function metaLine(item as object) as string
    parts = []
    if item.date <> invalid and item.date <> ""
        parts.push(item.date)
    else if item.year <> invalid and item.year > 0
        parts.push(item.year.toStr())
    end if
    if item.runtime <> invalid and fmtDuration(item.runtime) <> "" then parts.push(fmtDuration(item.runtime))
    if item.count <> invalid then
        n = item.seasons.count()
        if n = 1 then parts.push("1 season") else parts.push(n.toStr() + " seasons")
    end if
    if item.rating <> invalid and item.rating <> "" then parts.push(item.rating)
    if item.hd <> invalid and item.hd <> "" then parts.push(item.hd)
    return parts.join("  ·  ")
end function

' "western › spaghetti western  ·  mood › epic scale, rousing" (schema 3; "" when untagged)
' A family is named once for a run of its tags, in the order the tags were given.
function tagLine(item as object) as string
    if item.tags = invalid or item.tags.count() = 0 then return ""
    fam = m.global.tagfam
    if fam = invalid then fam = {}
    parts = []
    last = invalid
    for each t in item.tags
        f = fam[t]
        if f = invalid then f = ""
        if last <> invalid and f = last
            parts[parts.count() - 1] = parts[parts.count() - 1] + ", " + t
        else if f <> ""
            parts.push(f + " › " + t)
        else
            parts.push(t)
        end if
        last = f
    end for
    return parts.join("  ·  ")
end function

' "western › spaghetti western"
function tagTitle(t as string) as string
    fam = m.global.tagfam
    if fam <> invalid and fam[t] <> invalid then return fam[t] + " › " + t
    return t
end function

' ---------------------------------------------------------------- cards

' (uses m.root, set in LibraryTask and MainScene)
' A poster card. Extra fields: kind, idx, k, playable, progress.
' A video's address: the drive root + its path, or the path itself when it's already a URL (the demo
' library streams from the Internet Archive).
function mediaUrl(root as string, path as string) as string
    if Left(path, 8) = "https://" or Left(path, 7) = "http://" then return path
    return root + path
end function

function card(it as object, kind as string, i as integer) as object
    c = CreateObject("roSGNode", "ContentNode")
    c.addFields({ kind: kind, idx: i, k: it.k, playable: true, progress: 0.0, line2: "", peek: false })
    c.title = it.title
    if it.year <> invalid and it.year > 0 then c.line2 = it.year.toStr()
    if kind = "home" and it.date <> invalid then c.line2 = it.date
    if kind = "home" and it.date = "" then c.line2 = "undated"
    if kind = "show" then c.line2 = c.line2 + "  ·  " + it.count.toStr() + " ep"
    if it.thumb <> "" then c.HDPosterUrl = m.root + it.thumb
    if it.backdrop <> "" then c.HDBackgroundImageUrl = m.root + it.backdrop
    c.description = it.overview
    c.shortDescriptionLine1 = metaLine(it)
    if it.playable <> invalid then c.playable = it.playable
    if kind <> "show" then c.progress = progressFrac(it.k)
    return c
end function

' ---------------------------------------------------------------- progress
' Registry section "progress": key = item key, value = json {p: seconds, d: duration, t: epoch, w: watched}
' Section "upnext": key = show key, value = json {s: season index, e: episode index, t: epoch}

function nowSecs() as integer
    return CreateObject("roDateTime").asSeconds()
end function

function progressGet(k as string) as object
    sec = CreateObject("roRegistrySection", "progress")
    if not sec.exists(k) then return invalid
    return ParseJson(sec.read(k))
end function

sub progressSet(k as string, p as integer, d as integer)
    sec = CreateObject("roRegistrySection", "progress")
    watched = d > 0 and p > d * 0.92
    if watched
        sec.write(k, FormatJson({ p: 0, d: d, t: nowSecs(), w: true }))
    else
        old = progressGet(k)
        w = old <> invalid and old.w = true
        sec.write(k, FormatJson({ p: p, d: d, t: nowSecs(), w: w }))
    end if
    sec.flush()
end sub

' 0..1 for a progress bar; 0 when not started or finished
function progressFrac(k as string) as float
    pr = progressGet(k)
    if pr = invalid or pr.d = invalid or pr.d <= 0 or pr.p < 60 then return 0
    return pr.p / pr.d
end function

function isWatched(k as string) as boolean
    pr = progressGet(k)
    return pr <> invalid and pr.w = true
end function

sub upNextSet(showK as string, s as integer, e as integer)
    sec = CreateObject("roRegistrySection", "upnext")
    sec.write(showK, FormatJson({ s: s, e: e, t: nowSecs() }))
    sec.flush()
end sub

sub upNextClear(showK as string)
    sec = CreateObject("roRegistrySection", "upnext")
    sec.delete(showK)
    sec.flush()
end sub

' Lowercase, drop punctuation, collapse spaces: matches prep's fold() for typed text.
function foldQuery(s as string) as string
    s = LCase(s)
    re = CreateObject("roRegex", "['.\-]", "")
    s = re.replaceAll(s, "")
    re = CreateObject("roRegex", "[^a-z0-9]+", "")
    s = re.replaceAll(s, " ")
    return s.trim()
end function
