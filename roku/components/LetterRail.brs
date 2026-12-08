sub init()
    m.chars = ["#", "A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O", "P", "Q", "R", "S", "T", "U", "V", "W", "X", "Y", "Z"]
    m.step = 28
    m.pill = m.top.findNode("pill")
    m.labels = []
    m.pos = 0
    build()
    m.top.observeField("focusedChild", "draw")
    m.global.observeField("palette", "draw")
end sub

sub build()
    if m.top.chars <> invalid and m.top.chars.count() > 0 then m.chars = m.top.chars
    names = m.chars
    if m.top.labels <> invalid and m.top.labels.count() = m.chars.count() then names = m.top.labels
    for each l in m.labels
        m.top.removeChild(l)
    end for
    m.labels = []
    w = 40
    for each n in names
        if Len(n) * 13 + 14 > w then w = Len(n) * 13 + 14
    end for
    m.pill.width = w
    for i = 0 to m.chars.count() - 1
        l = mkLabel(m.top, names[i], 20, theme().dim, true)
        l.translation = [0, i * m.step]
        l.width = w
        l.height = m.step
        l.horizAlign = "center"
        l.vertAlign = "center"
        m.labels.push(l)
    end for
    draw()
end sub

function has(c as string) as boolean
    return m.top.letters <> invalid and m.top.letters.doesExist(c)
end function

sub draw()
    t = theme()
    a = accent()
    focused = m.top.hasFocus()
    m.pill.visible = focused
    m.pill.blendColor = a
    m.pill.translation = [0, m.pos * m.step]
    for i = 0 to m.chars.count() - 1
        c = m.chars[i]
        if focused and i = m.pos
            m.labels[i].color = t.bg
        else if not has(c)
            m.labels[i].color = t.dim
        else if c = m.top.current
            m.labels[i].color = a
        else
            m.labels[i].color = t.muted
        end if
    end for
end sub

function enter(letter as dynamic) as boolean
    m.pos = 0
    for i = 0 to m.chars.count() - 1
        if m.chars[i] = letter then m.pos = i
    end for
    m.top.setFocus(true)
    draw()
    return true
end function

function onKeyEvent(key as string, press as boolean) as boolean
    if not press then return false
    if key = "up" or key = "down"
        d = 1
        if key = "up" then d = -1
        i = m.pos + d
        while i >= 0 and i < m.chars.count() and not has(m.chars[i])
            i = i + d
        end while
        if i >= 0 and i < m.chars.count() then m.pos = i
        draw()
        return true
    else if key = "OK" or key = "right"
        m.top.selected = m.chars[m.pos]
        return true
    else if key = "left"
        m.top.exitLeft = true
        return true
    end if
    return false
end function
