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
    m.title = m.top.findNode("title")
    m.title.font = font(21, true)
    m.title.color = t.text
    m.line2 = m.top.findNode("line2")
    m.line2.font = font(18)
    m.line2.color = t.muted
end sub

sub onSize()
    w = m.top.width
    if w <= 0 then return
    h = int(w * 1.5)
    m.w = w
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
    m.line2.translation = [0, h + 42]
    captions = m.top.height > h + 30
    m.title.visible = captions
    m.line2.visible = captions
    onContent()
end sub

sub onContent()
    c = m.top.itemContent
    if c = invalid then return
    m.poster.uri = c.HDPosterUrl
    m.blankTitle.text = c.title
    m.title.text = c.title
    m.line2.text = c.line2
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

sub onFocus()
    listFocus = m.top.gridHasFocus or m.top.listHasFocus or (m.top.rowListHasFocus and m.top.rowHasFocus)
    on = listFocus and m.top.focusPercent > 0.5
    if on then m.ring.blendColor = accent()
    m.ring.visible = on
    if on then m.title.color = accent() else m.title.color = theme().text
end sub
