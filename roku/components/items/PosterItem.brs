sub init()
    t = theme()
    m.blankTitle = m.top.findNode("blankTitle")
    m.blankTitle.font = font(22, true)
    m.blankTitle.color = t.muted
    m.poster = m.top.findNode("poster")
    m.bar = m.top.findNode("bar")
    m.track = m.top.findNode("track")
    m.badge = m.top.findNode("badge")
    bt = m.top.findNode("badgeText")
    bt.font = font(17)
    bt.color = t.warn
    m.ring = m.top.findNode("ring")
    m.tsz = titlePx()
    m.title = m.top.findNode("title")
    m.title.font = font(m.tsz, true)
    m.title.color = t.text
    m.line2 = m.top.findNode("line2")
    m.line2.font = font(18)
    m.line2.color = t.muted
    m.tbar = m.top.findNode("tbar")
    m.tbarBg = m.top.findNode("tbarBg")
    m.tbarRing = m.top.findNode("tbarRing")
    ' one Label a line, so the line spacing is ours on every box (and in the simulator)
    m.lines = []
    lg = m.top.findNode("tbarLines")
    for i = 0 to 3
        l = mkLabel(lg, "", m.tsz, t.text, true)
        l.horizAlign = "center"
        l.vertAlign = "center"
        m.lines.push(l)
    end for
    m.peek = false
    m.useBar = false
    m.focused = false
end sub

sub onSize()
    w = m.top.width
    if w <= 0 then return
    h = int(w * 1.5)
    m.w = w
    m.h = h
    for each id in ["blank", "poster"]
        n = m.top.findNode(id)
        n.width = w
        n.height = h
    end for
    m.poster.loadWidth = w
    m.poster.loadHeight = h
    m.blankTitle.width = w - 32
    m.blankTitle.height = h
    m.track.translation = [0, h - 4]
    m.track.width = w
    m.bar.translation = [0, h - 4]
    m.ring.width = w
    m.ring.height = h
    m.title.width = w
    m.line2.width = w
    m.title.translation = [0, h + 12]
    m.line2.translation = [0, h + m.tsz + 21]
    captions = m.top.height > h + 30
    m.title.visible = captions
    m.line2.visible = captions
    ' grid posters in the medium and small sizes: title bar over the poster (home rows and search keep theirs)
    ' large grids with the bars setting too: they're the only 200 px posters with no captions
    v = viewSpec()
    m.useBar = v.bars and (w >= 240 or (v.size = "large" and not captions))
    m.tbar.visible = m.useBar and not m.peek
    m.blankTitle.visible = not m.useBar
    onContent()
end sub

' The bar: centred on the poster, 6 px in from each side, only as tall as the wrapped title needs.
sub layoutBar(text as string)
    t = m.tsz
    padX = int(t * 0.2 + 0.5)
    padY = int(t * 0.26 + 0.5)
    bw = m.w - 12
    inner = bw - 2 * padX - 4
    lines = wrapTitle(text, int(inner / (t * 0.6)), 4)
    lineH = int(t * 1.32 + 0.5)
    bh = lines.count() * lineH + 2 * padY
    m.tbar.translation = [6, int((m.h - bh) / 2)]
    for each n in [m.tbarBg, m.tbarRing]
        n.width = bw
        n.height = bh
    end for
    for i = 0 to 3
        l = m.lines[i]
        l.visible = i < lines.count()
        if l.visible
            l.text = lines[i]
            l.translation = [padX, padY + i * lineH]
            l.width = bw - 2 * padX
            l.height = lineH
        end if
    end for
    drawBar()
end sub

sub drawBar()
    a = barAlpha()
    if m.focused then a = a + 0.15
    if a > 1 then a = 1
    m.tbarBg.opacity = a
    m.tbarRing.blendColor = accent()
end sub

sub onContent()
    c = m.top.itemContent
    if c = invalid then return
    ' the small size's peek row (set by GridScreen): dimmed, no title bar
    if m.watched <> invalid and not m.watched.isSameNode(c) then m.watched.unobserveFieldScoped("peek")
    if c.hasField("peek")
        c.observeFieldScoped("peek", "onPeek")
        m.watched = c
    end if
    onPeek()
    m.poster.uri = c.HDPosterUrl
    m.blankTitle.text = c.title
    m.title.text = c.title
    m.line2.text = c.line2
    if m.useBar and m.w <> invalid then layoutBar(c.title)
    m.badge.visible = (c.playable = false)
    p = c.progress
    if p = invalid then p = 0
    m.track.visible = p > 0
    m.bar.visible = p > 0
    w = 200
    if m.w <> invalid then w = m.w
    m.bar.width = w * p
    m.bar.color = accent()
end sub

sub onPeek()
    c = m.top.itemContent
    p = (c <> invalid and c.hasField("peek") and c.peek = true and viewSpec().peek = true)
    m.peek = p
    m.tbar.visible = m.useBar and not p
    if p then m.top.opacity = 0.6 else m.top.opacity = 1.0
end sub

sub onFocus()
    listFocus = m.top.gridHasFocus or m.top.listHasFocus or (m.top.rowListHasFocus and m.top.rowHasFocus)
    on = listFocus and m.top.focusPercent > 0.5
    if on then m.ring.blendColor = accent()
    m.ring.visible = on
    if on then m.title.color = accent() else m.title.color = theme().text
    if m.useBar and on <> m.focused
        m.focused = on
        drawBar()
    end if
    m.focused = on
end sub
