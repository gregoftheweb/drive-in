sub init()
    t = theme()
    for each id in ["h1", "h2"]
        h = m.top.findNode(id)
        h.font = font(30, true)
        h.color = t.text
    end for
    m.lib = m.top.findNode("lib")
    m.lib.font = font(24)
    m.lib.color = t.muted
    m.lib.lineSpacing = 8
    tm = m.top.findNode("tmdb")
    tm.font = font(19)
    tm.color = t.dim
    m.pal = palettes()
    sw = m.top.findNode("swatches")
    m.dots = []
    m.rings = []
    m.names = []
    for i = 0 to m.pal.count() - 1
        g = sw.createChild("Group")
        g.translation = [i * 220, 0]
        ring = g.createChild("Poster")
        ring.uri = "pkg:/images/ring-circle.png"
        ring.width = 96
        ring.height = 96
        ring.translation = [52, 0]
        dot = g.createChild("Poster")
        dot.uri = "pkg:/images/dot.png"
        dot.width = 72
        dot.height = 72
        dot.translation = [64, 12]
        dot.blendColor = m.pal[i].color
        l = mkLabel(g, m.pal[i].name, 22, t.muted)
        l.width = 200
        l.horizAlign = "center"
        l.translation = [0, 112]
        m.rings.push(ring)
        m.dots.push(dot)
        m.names.push(l)
    end for
    m.pos = 0
    for i = 0 to m.pal.count() - 1
        if m.pal[i].id = m.global.palette then m.pos = i
    end for
    m.top.observeField("focusedChild", "draw")
    draw()
end sub

sub draw()
    t = theme()
    focused = m.top.hasFocus()
    for i = 0 to m.pal.count() - 1
        chosen = m.pal[i].id = m.global.palette
        m.rings[i].visible = (focused and i = m.pos) or chosen
        if focused and i = m.pos then m.rings[i].blendColor = t.text else m.rings[i].blendColor = t.dim
        if chosen then m.names[i].color = m.pal[i].color else m.names[i].color = t.muted
    end for
end sub

function homeCount(c as object) as string
    if c.home = invalid or c.home = 0 then return ""
    return "  ·  " + c.home.toStr() + " family videos"
end function

sub drawInfo()
    i = m.top.info
    c = i.counts
    m.lib.text = c.movies.toStr() + " movies  ·  " + c.shows.toStr() + " shows  ·  " + c.episodes.toStr() + " episodes" + homeCount(c) + chr(10) + "prepared " + i.built + "  ·  drive " + i.root
end sub

function onKeyEvent(key as string, press as boolean) as boolean
    if not press then return false
    if key = "left" and m.pos > 0
        m.pos = m.pos - 1
    else if key = "right" and m.pos < m.pal.count() - 1
        m.pos = m.pos + 1
    else if key = "OK"
        m.global.palette = m.pal[m.pos].id
    else
        return false
    end if
    draw()
    return true
end function

function takeFocus(params = invalid as dynamic) as boolean
    m.top.setFocus(true)
    draw()
    return true
end function

function refresh(params = invalid as dynamic) as boolean
    return true
end function
