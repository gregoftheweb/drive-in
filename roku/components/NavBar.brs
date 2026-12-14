sub init()
    m.names = ["home", "movies", "tv", "search", "settings"]
    m.mark = m.top.findNode("mark")
    m.focusIndex = 0
    build()
    m.top.observeField("focusedChild", "draw")
    m.global.observeField("palette", "draw")
    m.global.observeField("uiSize", "build")
end sub

' (re)draw the tab pills; the scene sets names when the drive has family videos. Sizes follow the
' screen size (large is the original 26 px).
sub build()
    v = viewSpec()
    k = v.tab / 26.0
    m.k = k
    m.markSize = v.mark
    m.mark.font = font(v.mark, true)
    if m.top.names <> invalid and m.top.names.count() > 0 then m.names = m.top.names
    tabs = m.top.findNode("tabs")
    while tabs.getChildCount() > 0
        tabs.removeChildIndex(0)
    end while
    m.pills = []
    m.labels = []
    m.unders = []
    x = 0
    for each n in m.names
        w = int(Len(n) * 17 * k + 40 * k)
        g = tabs.createChild("Group")
        g.translation = [x, 0]
        pill = g.createChild("Poster")
        pill.uri = "pkg:/images/fill.9.png"
        pill.width = w
        pill.height = int(46 * k)
        pill.visible = false
        l = mkLabel(g, n, v.tab, theme().muted)
        l.width = w
        l.height = int(46 * k)
        l.horizAlign = "center"
        l.vertAlign = "center"
        u = g.createChild("Rectangle")
        u.translation = [int(20 * k), int(52 * k)]
        u.width = w - int(40 * k)
        u.height = 3
        m.pills.push(pill)
        m.labels.push(l)
        m.unders.push(u)
        x = x + w + int(12 * k)
    end for
    draw()
end sub

sub draw()
    t = theme()
    a = accent()
    m.mark.color = a
    m.mark.translation = [0, int(23 * m.k - m.markSize * 0.66 + 3.5)]
    focused = m.top.hasFocus()
    for i = 0 to m.names.count() - 1
        cur = (i = m.top.index)
        pillOn = focused and i = m.focusIndex
        m.pills[i].visible = pillOn
        m.pills[i].blendColor = a
        m.unders[i].visible = cur and not pillOn
        m.unders[i].color = a
        if pillOn
            m.labels[i].color = t.bg
        else if cur
            m.labels[i].color = t.text
        else
            m.labels[i].color = t.muted
        end if
    end for
end sub

function onKeyEvent(key as string, press as boolean) as boolean
    if not press then return false
    if key = "left" and m.focusIndex > 0
        m.focusIndex = m.focusIndex - 1
        draw()
        return true
    else if key = "right" and m.focusIndex < m.names.count() - 1
        m.focusIndex = m.focusIndex + 1
        draw()
        return true
    else if key = "OK"
        m.top.selected = m.focusIndex
        return true
    else if key = "down"
        m.top.exitDown = true
        return true
    end if
    return false
end function

' Called by the scene when focus moves into the bar.
function enter(params = invalid as dynamic) as boolean
    m.focusIndex = m.top.index
    m.top.setFocus(true)
    draw()
    return true
end function
