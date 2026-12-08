' tags: ["spaghetti western", "epic scale", ...]; families from m.global.tagfam
sub init()
    m.top.observeField("focusedChild", "draw")
    m.global.observeField("palette", "draw")
    m.bgs = []
    m.labels = []
    m.ids = []
end sub

sub build()
    while m.top.getChildCount() > 0
        m.top.removeChildIndex(0)
    end while
    m.bgs = []
    m.labels = []
    m.ids = []
    t = theme()
    fam = m.global.tagfam
    if fam = invalid then fam = {}
    size = 21
    cw = 13                 ' JetBrains Mono advance at 21 px
    h = 44
    x = 0
    y = 0
    last = invalid
    for each tag in m.top.tags
        f = fam[tag]
        if f = invalid then f = ""
        ' the family name, once per run of its tags
        if f <> "" and (last = invalid or f <> last)
            w = Len(f) * cw
            if x > 0 then x = x + 14
            if x + w + 16 + Len(tag) * cw + 36 > m.top.maxWidth and x > 0
                x = 0
                y = y + h + 12
            end if
            l = mkLabel(m.top, f, size, t.muted)
            l.translation = [x, 0 + y]
            l.height = h
            l.vertAlign = "center"
            x = x + w + 12
        end if
        last = f
        w = Len(tag) * cw + 36
        if x + w > m.top.maxWidth and x > 0
            x = 0
            y = y + h + 12
        end if
        g = m.top.createChild("Group")
        g.translation = [x, y]
        bg = g.createChild("Poster")
        bg.uri = "pkg:/images/fill.9.png"
        bg.width = w
        bg.height = h
        l = mkLabel(g, tag, size, t.text)
        l.width = w
        l.height = h
        l.horizAlign = "center"
        l.vertAlign = "center"
        m.bgs.push(bg)
        m.labels.push(l)
        m.ids.push(tag)
        x = x + w + 10
    end for
    if m.ids.count() = 0 then m.top.height = 0 else m.top.height = y + h
    if m.top.focusIndex >= m.bgs.count() then m.top.focusIndex = 0
    draw()
end sub

sub draw()
    t = theme()
    a = accent()
    focused = m.top.hasFocus()
    for i = 0 to m.bgs.count() - 1
        if focused and i = m.top.focusIndex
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
        m.top.selected = m.ids[m.top.focusIndex]
        return true
    end if
    return false
end function
