sub init()
    t = theme()
    m.backdrop = m.top.findNode("backdrop")
    m.poster = m.top.findNode("poster")
    m.posterEdge = m.top.findNode("posterEdge")
    m.title = m.top.findNode("title")
    m.title.font = font(56, true)
    m.title.color = t.text
    m.tagline = m.top.findNode("tagline")
    m.tagline.font = font(24)
    m.meta = m.top.findNode("meta")
    m.meta.font = font(25)
    m.meta.color = t.text
    m.genres = m.top.findNode("genres")
    m.genres.font = font(23)
    m.genres.color = t.muted
    m.tags = m.top.findNode("tags")
    m.tags.font = font(23)
    m.tags.color = t.text
    m.tags.lineSpacing = 6
    m.overview = m.top.findNode("overview")
    m.overview.font = font(26)
    m.overview.color = t.text
    m.overview.lineSpacing = 8
    m.credits = m.top.findNode("credits")
    m.credits.font = font(22)
    m.credits.color = t.muted
    m.warn = m.top.findNode("warn")
    m.warn.font = font(23, true)
    m.warn.color = t.warn
    m.buttons = m.top.findNode("buttons")
    m.buttons.observeField("selected", "onButton")
    m.global.observeField("palette", "onPalette")
end sub

sub onPalette()
    a = accent()
    m.tagline.color = a
    m.posterEdge.color = a
end sub

sub draw()
    it = m.top.item
    r = m.top.root
    onPalette()
    if it.backdrop <> "" then m.backdrop.uri = r + it.backdrop
    if it.poster <> "" then m.poster.uri = r + it.poster
    m.title.text = it.title
    m.tagline.text = LCase(it.tagline)
    m.meta.text = metaLine(it)
    m.genres.text = LCase(it.genres.join("  ·  "))
    m.tags.text = tagLine(it)
    m.overview.text = it.overview
    cr = []
    if it.director.count() > 0 then cr.push("director  " + it.director.join(", "))
    if it.cast.count() > 0 then cr.push("cast  " + it.cast.join(", "))
    m.credits.text = cr.join(chr(10))
    if it.playable = false
        m.warn.text = "may not play: " + it.why
    else
        m.warn.text = ""
    end if
    layout()
    refresh()
end sub

' stack the text block, skipping empty lines
sub layout()
    y = 0
    for each n in [m.title, m.tagline, m.meta, m.genres, m.tags, m.overview, m.credits, m.warn]
        if n.text <> ""
            n.translation = [0, y]
            n.visible = true
            r = n.boundingRect()
            gap = 18
            if n.isSameNode(m.title) then gap = 10
            if n.isSameNode(m.tagline) then gap = 22
            if n.isSameNode(m.genres) and m.tags.text <> "" then gap = 8
            y = y + r.height + gap
        else
            n.visible = false
        end if
    end for
    m.buttons.translation = [0, y + 18]
end sub

function refresh(params = invalid as dynamic) as boolean
    it = m.top.item
    pr = progressGet(it.k)
    m.resumeAt = 0
    if pr <> invalid and pr.w <> true and pr.p >= 60 then m.resumeAt = pr.p
    if m.resumeAt > 0
        b = [{ id: "resume", label: "resume " + fmtClock(m.resumeAt) }, { id: "start", label: "from start" }]
    else
        b = [{ id: "start", label: "play" }]
    end if
    if it.tags <> invalid and it.tags.count() > 0 then b.push({ id: "tags", label: "tags" })
    m.buttons.buttons = b
    m.posterEdge.visible = isWatched(it.k)
    return true
end function

sub onButton()
    if m.buttons.selected = "tags"
        m.top.action = { do: "tags", tags: m.top.item.tags, title: m.top.item.title }
        return
    end if
    from = 0
    if m.buttons.selected = "resume" then from = m.resumeAt
    m.top.action = { do: "play", kind: m.top.kind, i: m.top.idx, from: from }
end sub

function takeFocus(params = invalid as dynamic) as boolean
    m.buttons.focusIndex = 0
    m.buttons.setFocus(true)
    return true
end function
