' Screen stack + library loading. Tabs (home, movies, tv, [family videos], search, settings) sit at the
' bottom of the stack; details / show / player are pushed on top and popped with Back.

sub init()
    t = theme()
    reg = CreateObject("roRegistrySection", "settings")
    pal = "tron"
    if reg.exists("palette") then pal = reg.read("palette")
    ' screen size, title size and title bar background (settings); see viewSpec() in common.brs
    size = "large"
    if reg.exists("uiSize") then size = reg.read("uiSize")
    if size <> "medium" and size <> "small" then size = "large"
    ts = 1
    if reg.exists("titleSize") then ts = reg.read("titleSize").toInt()
    if ts < 0 or ts > 3 then ts = 1
    bb = 2
    if reg.exists("barBg") then bb = reg.read("barBg").toInt()
    if bb < 0 or bb > 3 then bb = 2
    lb = reg.exists("largeBars") and reg.read("largeBars") = "1"
    m.global.addFields({ palette: pal, uiSize: size, titleSize: ts, barBg: bb, largeBars: lb })

    m.screens = m.top.findNode("screens")
    ' created here, after the palette exists, so it can observe it
    m.nav = m.top.createChild("NavBar")
    m.nav.translation = [96, 52]
    m.nav.visible = false
    m.nav.observeField("selected", "onNavSelected")
    m.nav.observeField("exitDown", "onNavDown")
    m.message = m.top.findNode("message")
    mt = m.top.findNode("msgTitle")
    mt.font = font(64, true)
    m.global.observeField("palette", "onPalette")
    for each f in ["uiSize", "titleSize", "barBg", "largeBars"]
        m.global.observeField(f, "onLook")
    end for
    mt.color = accent()
    m.msgTitle = mt
    m.msgBody = m.top.findNode("msgBody")
    m.msgBody.font = font(28)
    m.msgBody.color = t.muted
    m.msgBody.text = "looking for the movie drive…"
    m.setup = m.top.findNode("setup")
    sh = m.top.findNode("setupHead")
    sh.font = font(30, true)
    sh.color = t.text
    for each id in ["setupBody", "setupTail"]
        l = m.top.findNode(id)
        l.font = font(22)
        l.color = t.muted
    end for
    m.setupUrl = m.top.findNode("setupUrl")
    m.setupUrl.font = font(22, true)
    m.setupUrl.color = accent()
    m.demoBtn = m.top.findNode("demoBtn")
    m.demoBtn.buttons = [{ id: "demo", label: "watch the demo films" }]
    m.demoBtn.observeField("selected", "onDemo")
    m.demoNote = m.top.findNode("demoNote")
    m.demoNote.font = font(20)
    m.demoNote.color = t.muted
    m.nav.observeField("visible", "syncDemoNote")     ' the note sits beside the nav bar, so it goes with it

    m.stack = []
    m.tabs = {}
    m.lastLucky = ""
    m.tabNames = ["home", "movies", "tv", "search", "settings"]

    m.task = CreateObject("roSGNode", "LibraryTask")
    m.task.observeField("status", "onStatus")
    m.task.control = "run"
end sub

sub onPalette()
    m.msgTitle.color = accent()
    m.setupUrl.color = accent()
    CreateObject("roRegistrySection", "settings").write("palette", m.global.palette)
end sub

' A size setting changed (from settings): keep it, and drop the cached tab screens except the one
' showing, so each is rebuilt at the new size when it's next opened.
sub onLook()
    reg = CreateObject("roRegistrySection", "settings")
    reg.write("uiSize", m.global.uiSize)
    reg.write("titleSize", m.global.titleSize.toStr())
    reg.write("barBg", m.global.barBg.toStr())
    if m.global.largeBars then reg.write("largeBars", "1") else reg.write("largeBars", "0")
    reg.flush()
    onLowMemory()
end sub

sub onStatus()
    s = m.task.status
    if s <> "ready" and m.lib <> invalid then teardown()
    waiting = (s = "nodrive" or s = "nopackage" or s = "badpackage")
    m.setup.visible = waiting
    m.demoBtn.visible = waiting
    if waiting
        m.demoBtn.setFocus(true)
        if m.pendingLink <> invalid then m.task.demo = true     ' a deep link with no drive: use the demo
        launched()
    end if
    if s = "nodrive"
        m.msgBody.text = "plug in the movie drive."
    else if s = "nopackage"
        m.msgBody.text = "this drive hasn't been prepared yet." + chr(10) + "run drive-in prep on it at home, then plug it back in."
    else if s = "badpackage"
        m.msgBody.text = "the library on this drive can't be read." + chr(10) + "run drive-in prep on it again."
    else if s = "removed"
        m.msgBody.text = "the movie drive was unplugged."
    else if s = "loading"
        m.msgBody.text = "loading library…"
    else if s = "ready"
        onLibrary()
    end if
end sub

' AppLaunchComplete (certification): once, when the first real screen is up: the movies grid, the
' start screen when there's no usable drive, or playback started by a deep link.
sub launched()
    if m.launchSignalled = true then return
    m.launchSignalled = true
    m.top.signalBeacon("AppLaunchComplete")
end sub

' ---------------------------------------------------------------- deep links

sub onDeepLink()
    link = m.top.deepLink
    if link = invalid or link.contentId = invalid then return
    if m.lib = invalid
        m.pendingLink = link                        ' no library yet: act when it's ready
        if m.setup.visible then m.task.demo = true  ' and with no usable drive, that's the demo
    else
        followLink(link)
    end if
end sub

' contentId is an item key (the "k" in library.json). Movies, family videos and episodes play at once
' (resuming if part-watched); a series opens its page. Unknown keys just leave the app where it is.
' Returns true if playback started.
function followLink(link as object) as boolean
    if m.byK = invalid then m.byK = keyIndex()
    ref = m.byK[link.contentId]
    ' the demo library and a key it doesn't have (a link made for a drive): play its first film,
    ' so a deep link always plays something when there's no drive
    if ref = invalid and m.lib.demo = true and m.lib.movies.count() > 0 then ref = { kind: "movie", i: 0 }
    if ref = invalid then return false
    ' close anything open on top of the tab, so Back from the link lands on the tab
    while m.stack.count() > 1
        pop()
    end while
    if ref.kind = "show"
        openItem("show", ref.i)
        return false
    end if
    if ref.kind = "episode"
        pr = progressGet(m.lib.shows[ref.show].seasons[ref.s].episodes[ref.e].k)
        play({ do: "play", kind: "episode", i: ref.show, s: ref.s, e: ref.e, from: resumeFrom(pr) })
    else
        openItem(ref.kind, ref.i)                   ' details underneath, so Back from the player lands there
        if ref.kind = "home" then it = m.lib.home[ref.i] else it = m.lib.movies[ref.i]
        play({ do: "play", kind: ref.kind, i: ref.i, from: resumeFrom(progressGet(it.k)) })
    end if
    launched()
    return true
end function

function resumeFrom(pr as dynamic) as integer
    if pr <> invalid and pr.w <> true and pr.p >= 60 then return pr.p
    return 0
end function

' The drive went away (or was swapped): close everything, saving playback, and go back to the start
' screen. onLibrary builds it all again when a drive is ready.
sub teardown()
    for each s in m.stack
        if s.subtype() = "PlayerScreen" then s.callFunc("finish")
        m.screens.removeChild(s)
    end for
    m.stack = []
    m.tabs = {}
    m.lib = invalid
    m.byK = invalid
    m.lastLucky = ""
    m.nav.visible = false
    m.message.visible = true
    m.top.setFocus(true)
end sub

' Memory is short: forget the cached tab screens that aren't showing; tabScreen() rebuilds them on demand.
sub onLowMemory()
    keep = {}
    for each name in m.tabs
        if m.stack.count() > 0 and m.tabs[name].isSameNode(m.stack[0]) then keep[name] = m.tabs[name]
    end for
    m.tabs = keep
end sub

sub syncDemoNote()
    m.demoNote.visible = m.nav.visible and m.lib <> invalid and m.lib.demo = true
end sub

sub onDemo()
    m.task.demo = true
    m.msgBody.text = "loading the demo…"
    m.setup.visible = false
    m.demoBtn.visible = false
    m.top.setFocus(true)
end sub

sub onLibrary()
    m.lib = m.task.lib
    m.root = m.task.root
    m.message.visible = false
    tf = m.lib.tagfam
    if tf = invalid then tf = {}
    if m.global.hasField("tagfam") then m.global.tagfam = tf else m.global.addFields({ tagfam: tf })
    ' tabs for what the library has: no tv without shows (the demo), family videos only with them
    m.tabNames = ["home", "movies"]
    if m.lib.shows.count() > 0 then m.tabNames.push("tv")
    if m.lib.home <> invalid and m.lib.home.count() > 0 then m.tabNames.push("family videos")
    m.tabNames.append(["search", "settings"])
    m.nav.names = m.tabNames
    m.nav.visible = true
    showTab(1)                                      ' start on movies: it's where we go most of the time
    if m.pendingLink <> invalid
        link = m.pendingLink
        m.pendingLink = invalid
        if followLink(link) then return             ' a deep link into playback fires the beacon itself
    end if
    launched()
end sub

' ---------------------------------------------------------------- tabs

function tabScreen(i as integer) as object
    name = m.tabNames[i]
    if m.tabs.doesExist(name) then return m.tabs[name]
    s = invalid
    if name = "home"
        s = CreateObject("roSGNode", "HomeScreen")
        s.continueRow = continueRow()
        s.rows = homeRows()
    else if name = "movies"
        s = CreateObject("roSGNode", "GridScreen")
        s.heading = "movies"
        s.kind = "movie"
        s.letters = m.lib.letters.movie
        s.content = m.task.movieContent
    else if name = "tv"
        s = CreateObject("roSGNode", "GridScreen")
        s.heading = "tv shows"
        s.kind = "show"
        s.letters = m.lib.letters.show
        s.content = m.task.showContent
    else if name = "family videos"
        s = CreateObject("roSGNode", "GridScreen")
        s.heading = "family videos"
        s.kind = "home"
        ' decade rail: keys "1940", "2000", "?" -> labels "40s", "00s", "?"
        keys = []
        for each k in m.lib.letters.home
            keys.push(k)
        end for
        keys.sort()
        labels = []
        for each k in keys
            if k = "?" then labels.push("?") else labels.push(Right(k, 2) + "s")
        end for
        s.railChars = keys
        s.railLabels = labels
        s.letters = m.lib.letters.home
        s.content = m.task.homeContent
    else if name = "search"
        s = CreateObject("roSGNode", "SearchScreen")
        s.root = m.root
        s.index = searchIndex()
    else if name = "settings"
        s = CreateObject("roSGNode", "SettingsScreen")
        s.info = { built: m.lib.built, counts: m.lib.counts, root: m.root, sample: samplePoster() }
    end if
    s.observeField("action", "onAction")
    m.tabs[name] = s
    return s
end function

' a poster to show behind the title bar background samples in settings
function samplePoster() as string
    for each it in m.lib.movies
        if it.poster <> invalid and it.poster <> "" then return mediaUrl(m.root, it.poster)
    end for
    return ""
end function

sub showTab(i as integer)
    for each s in m.stack
        m.screens.removeChild(s)
    end for
    fresh = not m.tabs.doesExist(m.tabNames[i])
    s = tabScreen(i)
    if m.tabNames[i] = "home" and not fresh
        s.continueRow = continueRow()
        s.rows = homeRows()                         ' new tag rows each visit
    end if
    m.stack = [s]
    m.screens.appendChild(s)
    m.nav.index = i
    m.nav.visible = true
    s.callFunc("takeFocus")
end sub

sub onNavSelected()
    showTab(m.nav.selected)
end sub

sub onNavDown()
    m.stack.peek().callFunc("takeFocus")
end sub

' ---------------------------------------------------------------- stack

sub push(s as object)
    s.observeField("action", "onAction")
    m.stack.peek().visible = false
    m.stack.push(s)
    m.screens.appendChild(s)
    m.nav.visible = false
    s.callFunc("takeFocus")
end sub

sub pop()
    s = m.stack.pop()
    if s.subtype() = "PlayerScreen" then s.callFunc("finish")
    m.screens.removeChild(s)
    top = m.stack.peek()
    top.visible = true
    m.nav.visible = (m.stack.count() = 1)
    top.callFunc("refresh")
    top.callFunc("takeFocus")
    if m.stack.count() = 1 and m.tabs.doesExist("home") then refreshHome()
end sub

sub refreshHome()
    h = m.tabs.home
    h.continueRow = continueRow()
    h.callFunc("refresh")
end sub

sub onAction(ev as object)
    a = ev.getData()
    if a.do = "open"
        openItem(a.kind, a.i)
    else if a.do = "lucky"
        pick = luckyPick()
        if pick <> invalid then openItem(pick.kind, pick.i)
    else if a.do = "play"
        play(a)
    else if a.do = "search"
        sc = CreateObject("roSGNode", "SearchScreen")
        sc.root = m.root
        sc.index = searchIndex()
        sc.query = a.query
        push(sc)
    else if a.do = "back"
        if m.stack.count() > 1 then pop()
    end if
end sub

sub openItem(kind as string, i as integer)
    if kind = "movie" or kind = "home"
        d = CreateObject("roSGNode", "DetailsScreen")
        d.root = m.root
        d.kind = kind
        d.idx = i
        if kind = "home" then d.item = m.lib.home[i] else d.item = m.lib.movies[i]
        push(d)
    else if kind = "show"
        sh = CreateObject("roSGNode", "ShowScreen")
        sh.root = m.root
        sh.idx = i
        sh.item = m.lib.shows[i]
        push(sh)
    end if
end sub

' ---------------------------------------------------------------- tags

function tagIndex() as object
    if m.lib.tagindex = invalid then return {}
    return m.lib.tagindex
end function

function tagCard(ref as object) as object
    if ref[0] = "show" then return card(m.lib.shows[ref[1]], "show", ref[1])
    return card(m.lib.movies[ref[1]], "movie", ref[1])
end function

' a row of up to 28 titles with the tag, in a random order
function tagRow(t as string) as object
    row = CreateObject("roSGNode", "ContentNode")
    row.title = tagTitle(t)
    refs = []
    for each r in tagIndex()[t].items
        refs.push(r)
    end for
    for i = refs.count() - 1 to 1 step -1
        j = Rnd(i + 1) - 1
        x = refs[i]
        refs[i] = refs[j]
        refs[j] = x
    end for
    for each ref in refs
        if row.getChildCount() >= 28 then exit for
        row.appendChild(tagCard(ref))
    end for
    return row
end function

' Home rows: prep's rows with 3 random tag rows (8+ titles) after the first one, and the
' christmas row on top from Dec 1 to 26. A fresh pick each time home is opened.
function homeRows() as object
    ix = tagIndex()
    pool = []
    for each t in ix
        if t <> "christmas" and ix[t].items.count() >= 8 then pool.push(t)
    end for
    picks = []
    while picks.count() < 3 and pool.count() > 0
        j = Rnd(pool.count()) - 1
        picks.push(pool[j])
        pool.delete(j)
    end while
    out = []
    d = CreateObject("roDateTime")
    d.toLocalTime()
    if d.getMonth() = 12 and d.getDayOfMonth() <= 26 and ix["christmas"] <> invalid
        xmas = tagRow("christmas")
        xmas.title = "christmas"
        out.push(xmas)
    end if
    base = m.task.rowNodes
    for i = 0 to base.count() - 1
        out.push(base[i])
        if i = 0
            for each t in picks
                out.push(tagRow(t))
            end for
        end if
    end for
    if base.count() = 0
        for each t in picks
            out.push(tagRow(t))
        end for
    end if
    return out
end function

' I'm feeling lucky: any playable movie or any show, each title equally likely, never the same twice running
function luckyPick() as object
    pool = []
    for i = 0 to m.lib.movies.count() - 1
        if m.lib.movies[i].playable <> false then pool.push({ kind: "movie", i: i })
    end for
    for i = 0 to m.lib.shows.count() - 1
        pool.push({ kind: "show", i: i })
    end for
    if pool.count() = 0 then return invalid
    for tries = 1 to 5
        pick = pool[Rnd(pool.count()) - 1]
        key = pick.kind + pick.i.toStr()
        if key <> m.lastLucky or pool.count() = 1 then exit for
    end for
    m.lastLucky = key
    return pick
end function

' a = {do:"play", kind:"movie", i, from} or {do:"play", kind:"episode", i: show, s: season idx, e: episode idx, from}
sub play(a as object)
    p = CreateObject("roSGNode", "PlayerScreen")
    items = []
    if a.kind = "movie" or a.kind = "home"
        mv = invalid
        if a.kind = "home" then mv = m.lib.home[a.i] else mv = m.lib.movies[a.i]
        items.push({ k: mv.k, url: mediaUrl(m.root, mv.path), title: mv.title, line2: metaLine(mv), d: mv.runtime })
        p.request = { items: items, index: 0, from: a.from, show: "" }
    else
        sh = m.lib.shows[a.i]
        ' the rest of the show from this episode on, so the next one plays by itself
        trimmed = []
        for si = 0 to sh.seasons.count() - 1
            eps = sh.seasons[si].episodes
            for ei = 0 to eps.count() - 1
                if si > a.s or (si = a.s and ei >= a.e)
                    ep = eps[ei]
                    trimmed.push({ k: ep.k, url: mediaUrl(m.root, ep.path), title: sh.title, line2: epLabel(ep), d: ep.runtime, s: si, e: ei })
                end if
            end for
        end for
        p.request = { items: trimmed, index: 0, from: a.from, show: sh.k, showIdx: a.i }
    end if
    push(p)
end sub

function epLabel(ep as object) as string
    if ep.s = 0 then return "special " + ep.e.toStr() + "  ·  " + ep.title
    return "s" + ep.s.toStr() + " · e" + ep.e.toStr() + "  ·  " + ep.title
end function

' ---------------------------------------------------------------- continue watching

function continueRow() as object
    row = CreateObject("roSGNode", "ContentNode")
    row.title = "continue watching"
    entries = []
    prog = CreateObject("roRegistrySection", "progress")
    started = {}
    for each k in prog.getKeyList()
        pr = ParseJson(prog.read(k))
        if pr <> invalid and pr.w <> true and pr.p >= 60 then started[k] = pr
    end for
    if m.byK = invalid then m.byK = keyIndex()
    seenShow = {}
    for each k in started
        ref = m.byK[k]
        if ref <> invalid
            if ref.kind = "movie" or ref.kind = "home"
                entries.push({ t: started[k].t, kind: ref.kind, i: ref.i, frac: started[k].p / started[k].d, k: k })
            else if not seenShow.doesExist(ref.show.toStr())
                seenShow[ref.show.toStr()] = true
                entries.push({ t: started[k].t, kind: "show", i: ref.show, frac: started[k].p / started[k].d, s: ref.s, e: ref.e })
            end if
        end if
    end for
    up = CreateObject("roRegistrySection", "upnext")
    for each sk in up.getKeyList()
        u = ParseJson(up.read(sk))
        ref = m.byK[sk]
        if u <> invalid and ref <> invalid and not seenShow.doesExist(ref.i.toStr())
            seenShow[ref.i.toStr()] = true
            entries.push({ t: u.t, kind: "show", i: ref.i, frac: 0, s: u.s, e: u.e })
        end if
    end for
    entries.sortBy("t", "r")
    for each en in entries
        if row.getChildCount() >= 20 then exit for
        c = CreateObject("roSGNode", "ContentNode")
        c.addFields({ kind: en.kind, idx: en.i, k: "", playable: true, progress: en.frac, line2: "" })
        if en.kind = "movie" or en.kind = "home"
            if en.kind = "home" then it = m.lib.home[en.i] else it = m.lib.movies[en.i]
            c.line2 = fmtDuration(int(it.runtime * (1 - en.frac))) + " left"
        else
            it = m.lib.shows[en.i]
            ep = it.seasons[en.s].episodes[en.e]
            c.line2 = "s" + ep.s.toStr() + " · e" + ep.e.toStr()
            c.shortDescriptionLine1 = "up next: " + epLabel(ep)
        end if
        c.title = it.title
        if it.thumb <> "" then c.HDPosterUrl = m.root + it.thumb
        if it.backdrop <> "" then c.HDBackgroundImageUrl = m.root + it.backdrop
        c.description = it.overview
        if c.shortDescriptionLine1 = "" then c.shortDescriptionLine1 = metaLine(it)
        row.appendChild(c)
    end for
    return row
end function

' item key -> where it lives: movies {kind, i}; episodes {kind, show, s, e}; shows {kind, i}
function keyIndex() as object
    idx = {}
    for i = 0 to m.lib.movies.count() - 1
        idx[m.lib.movies[i].k] = { kind: "movie", i: i }
    end for
    for i = 0 to m.lib.home.count() - 1
        idx[m.lib.home[i].k] = { kind: "home", i: i }
    end for
    for i = 0 to m.lib.shows.count() - 1
        sh = m.lib.shows[i]
        idx[sh.k] = { kind: "show", i: i }
        for si = 0 to sh.seasons.count() - 1
            eps = sh.seasons[si].episodes
            for ei = 0 to eps.count() - 1
                idx[eps[ei].k] = { kind: "episode", show: i, s: si, e: ei }
            end for
        end for
    end for
    return idx
end function

' "|spaghetti western|epic scale|" (folded like a search query), for exact tag matches in search
function foldTags(it as object) as string
    if it.tags = invalid or it.tags.count() = 0 then return ""
    parts = []
    for each t in it.tags
        parts.push(foldQuery(t))
    end for
    return "|" + parts.join("|") + "|"
end function

function searchIndex() as object
    out = []
    for i = 0 to m.lib.movies.count() - 1
        it = m.lib.movies[i]
        out.push({ kind: "movie", i: i, ft: it.ft, s: it.search, sk: it.sort, title: it.title, year: it.year, thumb: it.thumb, playable: it.playable, tg: foldTags(it) })
    end for
    for i = 0 to m.lib.shows.count() - 1
        it = m.lib.shows[i]
        out.push({ kind: "show", i: i, ft: it.ft, s: it.search, sk: it.sort, title: it.title, year: it.year, thumb: it.thumb, playable: true, tg: foldTags(it) })
    end for
    for i = 0 to m.lib.home.count() - 1
        it = m.lib.home[i]
        out.push({ kind: "home", i: i, ft: it.ft, s: it.search, sk: it.sort, title: it.title, year: it.year, thumb: it.thumb, playable: it.playable })
    end for
    return out
end function

' ---------------------------------------------------------------- keys

function onKeyEvent(key as string, press as boolean) as boolean
    if not press then return false
    if key = "back"
        if m.lib = invalid then return false            ' start screen (no library): back leaves the app
        if m.stack.count() > 1
            pop()
            return true
        end if
        if m.nav.hasFocus() then return false        ' back from the nav bar leaves the app
        m.nav.callFunc("enter")
        return true
    else if key = "up" and m.stack.count() = 1 and m.nav.visible
        m.nav.callFunc("enter")
        return true
    end if
    return false
end function
