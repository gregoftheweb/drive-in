' buttons: [{id, label}]
sub init()
    m.top.observeField("focusedChild", "draw")
    m.global.observeField("palette", "draw")
    m.bgs = []
    m.labels = []
end sub

sub build()
    while m.top.getChildCount() > 0
        m.top.removeChildIndex(0)
    end while
    m.bgs = []
    m.labels = []
    x = 0
    for each b in m.top.buttons
        w = Len(b.label) * 16 + 64
        g = m.top.createChild("Group")
        g.translation = [x, 0]
        bg = g.createChild("Poster")
        bg.uri = "pkg:/images/fill.9.png"
        bg.width = w
        bg.height = 60
        l = mkLabel(g, b.label, 25, theme().text, true)
        l.width = w
        l.height = 60
        l.horizAlign = "center"
        l.vertAlign = "center"
        m.bgs.push(bg)
        m.labels.push(l)
        x = x + w + 20
    end for
    if m.top.focusIndex >= m.bgs.count() then m.top.focusIndex = 0
    draw()
end sub

sub draw()
    t = theme()
    a = accent()
    focused = m.top.hasFocus()
    for i = 0 to m.bgs.count() - 1
        on = focused and i = m.top.focusIndex
        if on
            m.bgs[i].blendColor = a
            m.labels[i].color = t.bg
        else
            m.bgs[i].blendColor = t.panel
            m.labels[i].color = t.text
        end if
    end for
end sub

function onKeyEvent(key as string, press as boolean) as boolean
    if not press then return false
    n = m.bgs.count()
    if key = "left" and m.top.focusIndex > 0
        m.top.focusIndex = m.top.focusIndex - 1
        draw()
        return true
    else if key = "right" and m.top.focusIndex < n - 1
        m.top.focusIndex = m.top.focusIndex + 1
        draw()
        return true
    else if key = "OK" and n > 0
        m.top.selected = m.top.buttons[m.top.focusIndex].id
        return true
    end if
    return false
end function
