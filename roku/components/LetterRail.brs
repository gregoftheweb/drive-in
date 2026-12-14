sub init()
    m.chars = ["#", "A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O", "P", "Q", "R", "S", "T", "U", "V", "W", "X", "Y", "Z"]
    m.r = viewSpec().rail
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
    m.names = names
    for i = 0 to m.chars.count() - 1
        l = m.top.createChild("Label")
        l.text = names[i]
        l.horizAlign = "center"
        l.vertAlign = "center"
        m.labels.push(l)
    end for
    draw()
end sub

function has(c as string) as boolean
    return m.top.letters <> invalid and m.top.letters.doesExist(c)
end function

function indexOf(c as dynamic) as integer
    for i = 0 to m.chars.count() - 1
        if m.chars[i] = c then return i
    end for
    return -1
end function

' Fisheye: in the rail, the highlighted letter is biggest and its neighbours step down (1, ½, ⅕, 1/20 of
' the growth). Resting, only the current letter is a little bigger. If that's taller than the space, the
' letters more than two away from the highlight squeeze (to ¾ at most).
sub draw()
    t = theme()
    a = accent()
    r = m.r
    focused = m.top.hasFocus()
    n = m.chars.count()
    centre = indexOf(m.top.current)
    if focused then centre = m.pos
    fall = [1.0, 0.5, 0.2, 0.05]
    sizes = []
    rows = []
    total = 0.0
    for i = 0 to n - 1
        d = int(Abs(i - centre))
        k = 0.0
        if centre >= 0
            if focused
                if d < 4 then k = fall[d]
            else if d = 0
                k = 0.35
            end if
        end if
        s = r.base + (r.grow - r.base) * k
        h = s * 1.12
        if h < r.step then h = r.step
        sizes.push(s)
        rows.push(h)
        total = total + h
    end for
    avail = m.top.avail
    if total > avail and centre >= 0
        farSum = 0.0
        for i = 0 to n - 1
            if Abs(i - centre) > 2 then farSum = farSum + rows[i]
        end for
        if farSum > 0
            sq = (avail - (total - farSum)) / farSum
            if sq < 0.75 then sq = 0.75
            for i = 0 to n - 1
                if Abs(i - centre) > 2
                    rows[i] = rows[i] * sq
                    if sizes[i] > rows[i] / 1.05 then sizes[i] = rows[i] / 1.05
                end if
            end for
        end if
    end if
    ' width: the widest label at the biggest size, so decade labels ("40s") fit too
    longest = 1
    for each nm in m.names
        if Len(nm) > longest then longest = Len(nm)
    end for
    w = int(longest * r.grow * 0.62 + 16)
    if w < 40 then w = 40
    m.pill.visible = focused
    m.pill.blendColor = a
    y = 0.0
    for i = 0 to n - 1
        l = m.labels[i]
        c = m.chars[i]
        l.font = cachedFont(int(sizes[i] + 0.5), true)
        l.translation = [-w / 2, int(y)]
        l.width = w
        l.height = int(rows[i] + 0.5)
        if focused and i = m.pos
            l.color = t.bg
            pw = int(Len(m.names[i]) * sizes[i] * 0.62 + 24)
            if pw < rows[i] then pw = int(rows[i])
            m.pill.width = pw
            m.pill.height = int(rows[i] + 0.5)
            m.pill.translation = [-pw / 2, int(y)]
        else if not has(c)
            l.color = t.dim
        else if c = m.top.current
            l.color = a
        else
            l.color = t.muted
        end if
        y = y + rows[i]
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
