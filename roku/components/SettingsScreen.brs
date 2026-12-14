' Settings rows. Each choice is a tile: a frame (panel colour, rounded), a ring when it has focus, and a
' label that takes the accent colour when it's the one chosen.

sub init()
    m.row = 0
    m.pos = [0, 0, 0, 0]
    m.rowsG = m.top.findNode("rows")
    m.h2 = m.top.findNode("h2")
    m.lib = m.top.findNode("lib")
    m.tmdb = m.top.findNode("tmdb")
    for each f in ["palette", "uiSize", "titleSize", "barBg", "largeBars"]
        m.global.observeField(f, "build")
    end for
    m.top.observeField("focusedChild", "draw")
    syncPos()
    build()
end sub

function rowDefs() as object
    return [
        { name: "screen size", n: 4, w: 210, h: 120, gap: 260 },     ' the 4th tile is the large-tv checkbox
        { name: "title size", n: 4, w: 170, h: 90, gap: 220 },
        { name: "title bar background", n: 4, w: 170, h: 90, gap: 220 },
        { name: "colour", n: 4, w: 80, h: 80, gap: 220 }
    ]
end function

function sizes() as object
    return ["large", "medium", "small"]
end function

' what's chosen in each row now
function chosen() as object
    pal = 0
    p = palettes()
    for i = 0 to p.count() - 1
        if p[i].id = m.global.palette then pal = i
    end for
    sz = 0
    for i = 0 to 2
        if sizes()[i] = uiSize() then sz = i
    end for
    return [sz, titleIdx(), m.global.barBg, pal]
end function

sub syncPos()
    m.pos = chosen()
end sub

' a rounded panel the size of a tile
function panel(parent as object, w as integer, h as integer, color as string) as object
    p = parent.createChild("Poster")
    p.uri = "pkg:/images/fill.9.png"
    p.width = w
    p.height = h
    p.blendColor = color
    return p
end function

' a title bar sample: "Aa" in the bar at size px, background darkness alpha
sub barSample(parent as object, w as integer, h as integer, px as integer, alpha as float)
    bw = int(px * 0.6 * 2 + px * 0.4 + 8)
    bh = int(px * 1.32 + px * 0.52)
    g = parent.createChild("Group")
    g.translation = [int((w - bw) / 2), int((h - bh) / 2)]
    bg = g.createChild("Poster")
    bg.uri = "pkg:/images/bar-fill.9.png"
    bg.blendColor = theme().bg
    bg.opacity = alpha
    bg.width = bw
    bg.height = bh
    ring = g.createChild("Poster")
    ring.uri = "pkg:/images/bar-ring.9.png"
    ring.blendColor = accent()
    ring.width = bw
    ring.height = bh
    l = mkLabel(g, "Aa", px, theme().text, true)
    l.width = bw
    l.height = bh
    l.horizAlign = "center"
    l.vertAlign = "center"
end sub

sub build()
    t = theme()
    v = viewSpec()
    hs = int(v.head * 0.62 + 0.5)
    ls = int(v.cnt * 0.85 + 0.5)
    while m.rowsG.getChildCount() > 0
        m.rowsG.removeChildIndex(0)
    end while
    m.tiles = []
    m.heads = []
    ch = chosen()
    sample = ""
    if m.top.info <> invalid and m.top.info.sample <> invalid then sample = m.top.info.sample
    y = 160
    defs = rowDefs()
    for r = 0 to defs.count() - 1
        d = defs[r]
        h = mkLabel(m.rowsG, d.name, hs, t.text, true)
        h.translation = [96, y]
        m.heads.push(h)
        y = y + int(hs * 1.32) + 10
        row = []
        for i = 0 to d.n - 1
            g = m.rowsG.createChild("Group")
            g.translation = [96 + i * d.gap, y]
            if r = 3
                ' colour: the swatches as before, a dot in a ring
                ring = g.createChild("Poster")
                ring.uri = "pkg:/images/ring-circle.png"
                ring.width = d.w
                ring.height = d.h
                dot = g.createChild("Poster")
                dot.uri = "pkg:/images/dot.png"
                dot.width = int(d.w * 0.75)
                dot.height = int(d.h * 0.75)
                dot.translation = [int(d.w * 0.125), int(d.h * 0.125)]
                dot.blendColor = palettes()[i].color
                name = palettes()[i].name
            else
                panel(g, d.w, d.h, t.panel)
                if r = 0 and i = 3
                    ' checkbox: large tvs put the title over the poster too
                    cbox = g.createChild("Poster")
                    cbox.uri = "pkg:/images/ring.9.png"
                    cbox.width = 56
                    cbox.height = 56
                    cbox.translation = [int((d.w - 56) / 2), int((d.h - 56) / 2)]
                    fill = g.createChild("Poster")
                    fill.uri = "pkg:/images/fill.9.png"
                    fill.width = 32
                    fill.height = 32
                    fill.translation = [int((d.w - 32) / 2), int((d.h - 32) / 2)]
                    fill.blendColor = accent()
                    fill.visible = largeBars()
                    if largeBars() then cbox.blendColor = accent() else cbox.blendColor = t.dim
                    name = "on poster (large)"
                else if r = 0
                    ' a little picture of the layout
                    sv = viewSpec(sizes()[i])
                    gap = 5
                    cw = (d.w - 20 - (sv.cols - 1) * gap) / sv.cols
                    rowsH = [45, 45]
                    if sv.peek = true then rowsH = [62, 28]
                    yy = 10
                    for rr = 0 to 1
                        for cc = 0 to sv.cols - 1
                            rc = g.createChild("Rectangle")
                            rc.translation = [10 + cc * (cw + gap), yy]
                            rc.width = cw
                            rc.height = rowsH[rr]
                            if i = ch[0] then rc.color = accent() else rc.color = t.dim
                        end for
                        yy = yy + rowsH[rr] + gap
                    end for
                    name = sizes()[i]
                else if r = 1
                    barSample(g, d.w, d.h, v.ts[i], barAlpha())
                    tsNames = ["s", "m", "l", "xl"]
                    name = tsNames[i]
                else
                    if sample <> ""
                        pic = g.createChild("Poster")
                        pic.uri = sample
                        pic.width = d.w
                        pic.height = d.h
                        pic.loadDisplayMode = "scaleToZoom"
                    end if
                    px = titlePx()
                    if px > 40 then px = 40
                    barSample(g, d.w, d.h, px, barAlphas()[i])
                    bgNames = ["sheer", "light", "medium", "dark"]
                    name = bgNames[i]
                end if
                foc = g.createChild("Poster")
                foc.uri = "pkg:/images/ring.9.png"
                foc.width = d.w
                foc.height = d.h
                foc.blendColor = t.text
                foc.visible = false
                ring = foc
            end if
            l = mkLabel(g, name, ls, t.muted)
            l.width = d.w + 100
            l.translation = [-50, d.h + 10]
            l.horizAlign = "center"
            row.push({ ring: ring, label: l, color: palettes()[i].color })
        end for
        m.tiles.push(row)
        y = y + d.h + int(ls * 1.32) + 10 + 26
    end for
    ' library and the TMDB notice on the right
    m.h2.font = font(hs, true)
    m.h2.color = t.text
    m.h2.translation = [1150, 160]
    m.lib.font = font(ls)
    m.lib.color = t.muted
    m.lib.lineSpacing = 8
    m.lib.translation = [1150, 160 + int(hs * 1.32) + 10]
    m.tmdb.font = font(int(ls * 0.85))
    m.tmdb.color = t.dim
    m.tmdb.translation = [1150, 640]
    drawInfo()
    draw()
end sub

sub draw()
    if m.tiles = invalid then return
    t = theme()
    a = accent()
    focused = m.top.hasFocus()
    ch = chosen()
    for r = 0 to m.tiles.count() - 1
        if focused and r = m.row then m.heads[r].color = a else m.heads[r].color = t.text
        for i = 0 to m.tiles[r].count() - 1
            tile = m.tiles[r][i]
            isFoc = focused and r = m.row and i = m.pos[r]
            isChosen = (i = ch[r])
            if r = 0 and i = 3 then isChosen = largeBars()
            if r = 3
                ' colour swatches: the ring shows on the chosen one (its colour) and the focused one (white)
                tile.ring.visible = isFoc or isChosen
                if isFoc then tile.ring.blendColor = t.text else tile.ring.blendColor = t.dim
                if isChosen then tile.label.color = tile.color else tile.label.color = t.muted
            else
                tile.ring.visible = isFoc
                if isChosen then tile.label.color = a else tile.label.color = t.muted
            end if
        end for
    end for
end sub

function homeCount(c as object) as string
    if c.home = invalid or c.home = 0 then return ""
    return "  ·  " + c.home.toStr() + " family videos"
end function

' the scene sets info once, after the screen is made: rebuild so the background samples get their poster
sub onInfo()
    build()
end sub

sub drawInfo()
    i = m.top.info
    if i = invalid or i.counts = invalid then return
    c = i.counts
    m.lib.text = c.movies.toStr() + " movies  ·  " + c.shows.toStr() + " shows  ·  " + c.episodes.toStr() + " episodes" + homeCount(c) + chr(10) + "prepared " + i.built + chr(10) + "drive " + i.root
end sub

' OK sets the focused choice; the scene saves it and rebuilds the other screens
sub apply()
    i = m.pos[m.row]
    if m.row = 0 and i = 3
        m.global.largeBars = not largeBars()
    else if m.row = 0
        m.global.uiSize = sizes()[i]
    else if m.row = 1
        m.global.titleSize = i
    else if m.row = 2
        m.global.barBg = i
    else
        m.global.palette = palettes()[i].id
    end if
end sub

function onKeyEvent(key as string, press as boolean) as boolean
    if not press then return false
    n = rowDefs()[m.row].n
    if key = "left" and m.pos[m.row] > 0
        m.pos[m.row] = m.pos[m.row] - 1
    else if key = "right" and m.pos[m.row] < n - 1
        m.pos[m.row] = m.pos[m.row] + 1
    else if key = "down" and m.row < 3
        m.row = m.row + 1
    else if key = "up" and m.row > 0
        m.row = m.row - 1
    else if key = "OK"
        apply()
        return true
    else
        return false                ' up from the first row goes to the nav bar (the scene does that)
    end if
    draw()
    return true
end function

function takeFocus(params = invalid as dynamic) as boolean
    syncPos()
    m.top.setFocus(true)
    draw()
    return true
end function

function refresh(params = invalid as dynamic) as boolean
    return true
end function
