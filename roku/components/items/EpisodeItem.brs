sub init()
    t = theme()
    m.still = m.top.findNode("still")
    m.bar = m.top.findNode("bar")
    m.track = m.top.findNode("track")
    m.ring = m.top.findNode("ring")
    m.panel = m.top.findNode("panel")
    m.title = m.top.findNode("title")
    m.title.font = font(26, true)
    m.title.color = t.text
    m.meta = m.top.findNode("meta")
    m.meta.font = font(20)
    m.meta.color = t.muted
    m.overview = m.top.findNode("overview")
    m.overview.font = font(21)
    m.overview.color = t.muted
    m.overview.lineSpacing = 4
end sub

sub onContent()
    c = m.top.itemContent
    if c = invalid then return
    m.still.uri = c.HDPosterUrl
    m.title.text = c.title
    m.meta.text = c.shortDescriptionLine1
    m.overview.text = c.description
    m.track.visible = c.progress > 0
    m.bar.visible = c.progress > 0
    m.bar.width = 267 * c.progress
    m.bar.color = accent()
end sub

sub onFocus()
    on = m.top.listHasFocus and m.top.focusPercent > 0.5
    m.ring.visible = on
    if on
        m.ring.blendColor = accent()
        m.panel.opacity = 1
        m.title.color = accent()
        m.overview.color = theme().text
    else
        m.panel.opacity = 0
        m.title.color = theme().text
        m.overview.color = theme().muted
    end if
end sub
