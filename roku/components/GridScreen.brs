sub init()
    t = theme()
    v = viewSpec()
    m.v = v
    m.grid = m.top.findNode("grid")
    m.rail = m.top.findNode("rail")
    m.headingL = m.top.findNode("heading")
    m.headingL.font = font(v.head, true)
    m.headingL.color = t.text
    m.headingL.translation = [96, v.headY]
    m.headingL.visible = (v.noHeading <> true)
    m.countL = m.top.findNode("count")
    m.countL.font = font(v.cnt)
    m.countL.color = t.muted
    layout(v)
    m.grid.observeField("itemSelected", "onSelect")
    m.grid.observeField("itemFocused", "onItemFocused")
    m.rail.observeField("selected", "onLetter")
    m.rail.observeField("exitLeft", "onRailExit")
end sub

sub onContent()
    if m.v.peek = true
        ' the content is shared with earlier grids: start with no peek row marked
        for i = 0 to m.top.content.getChildCount() - 1
            c = m.top.content.getChild(i)
            if c.peek = true then c.peek = false
        end for
        m.peekFirst = invalid
    end if
    m.grid.content = m.top.content
    chars = ["#", "A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O", "P", "Q", "R", "S", "T", "U", "V", "W", "X", "Y", "Z"]
    if m.top.railChars <> invalid and m.top.railChars.count() > 0
        chars = m.top.railChars
        m.rail.labels = m.top.railLabels
        m.rail.chars = chars
    end if
    m.rail.letters = m.top.letters
    m.headingL.text = m.top.heading
    n = m.top.content.getChildCount()
    unit = " titles"
    if m.top.kind = "show" then unit = " shows"
    if m.top.kind = "home" then unit = " videos"
    if n = 1 and m.top.kind = "tag" then unit = " title"
    m.countL.text = n.toStr() + unit
    v = m.v
    if v.noHeading = true
        ' small: no heading (the tab says it); the count sits at the right end of the nav bar
        m.countL.width = 500
        m.countL.horizAlign = "right"
        m.countL.translation = [1324, 62]
    else
        m.countL.translation = [96 + Len(m.top.heading) * v.head * 0.6 + 28, v.headY + int((v.head - v.cnt) * 0.7)]
    end if
    ' ordered letter list for rewind / fast-forward jumps
    m.order = []
    for each c in chars
        if m.top.letters.doesExist(c) then m.order.push(c)
    end for
    onItemFocused()
end sub

' letter of the item at index i
function letterAt(i as integer) as string
    best = ""
    for each c in m.order
        if m.top.letters[c] <= i then best = c
    end for
    return best
end function

sub onItemFocused()
    m.rail.current = letterAt(m.grid.itemFocused)
    if m.v.strip = true and m.top.content <> invalid and m.grid.itemFocused >= 0 and m.grid.itemFocused < m.top.content.getChildCount()
        c = m.top.content.getChild(m.grid.itemFocused)
        m.stripTitle.text = c.title
        m.stripMeta.text = c.shortDescriptionLine1
    end if
    if m.v.peek = true then markPeek()
end sub

' small: the row under the focused one is the peek row (fixedFocus keeps the focused row on top)
sub markPeek()
    n = m.top.content.getChildCount()
    first = (int(m.grid.itemFocused / m.v.cols) + 1) * m.v.cols
    if m.peekFirst = first then return
    if m.peekFirst <> invalid then setPeek(m.peekFirst, false)
    setPeek(first, true)
    m.peekFirst = first
end sub

sub setPeek(first as integer, on as boolean)
    n = m.top.content.getChildCount()
    for i = first to first + m.v.cols - 1
        if i < n then m.top.content.getChild(i).peek = on
    end for
end sub

' Grid, strip and rail for the screen size. Large: 7 × 2 with captions (or bars, a setting). Medium: 5 × 2, titles in bars.
' Small: one row of 4; under it the focused title, then the next row cut off by the bottom of the screen
' (fixedFocus keeps the focused row on top, so there's always a row peeking up).
sub layout(v as object)
    t = titlePx()
    clip = m.top.findNode("clip")
    clip.translation = [96, v.top]
    m.grid.numColumns = v.cols
    gridW = v.cols * v.w + (v.cols - 1) * v.gx
    if v.size = "large" and v.bars <> true
        capH = t + 49
        m.grid.numRows = 2
        m.grid.itemSize = [v.w, v.h + capH]
        m.grid.itemSpacing = [v.gx, v.gy]
        clip.clippingRect = [-12, -12, gridW + 24, 2 * (v.h + capH) + v.gy + 24]
    else if v.strip = true
        stripH = int((t + 8) * 1.32) + int(t * 0.8 * 1.32) + 56
        m.grid.numRows = 2
        m.grid.itemSize = [v.w, v.h]
        m.grid.itemSpacing = [v.gx, stripH]
        m.grid.vertFocusAnimationStyle = "fixedFocus"
        ' show the top of the next row, but not as far down as its title bar
        clip.clippingRect = [-12, -12, gridW + 24, v.h + stripH + int(v.h * 0.44) + 12]
    else
        m.grid.numRows = v.rows
        m.grid.itemSize = [v.w, v.h]
        m.grid.itemSpacing = [v.gx, v.gy]
        clip.clippingRect = [-12, -12, gridW + 24, v.rows * v.h + (v.rows - 1) * v.gy + 24]
    end if
    m.stripTitle = m.top.findNode("stripTitle")
    m.stripMeta = m.top.findNode("stripMeta")
    if v.strip = true
        th = theme()
        m.stripTitle.font = font(t + 8, true)
        m.stripTitle.color = th.text
        m.stripTitle.width = gridW
        m.stripTitle.translation = [96, v.top + v.h + 22]
        m.stripMeta.font = font(int(t * 0.8))
        m.stripMeta.color = th.muted
        m.stripMeta.width = gridW
        m.stripMeta.translation = [96, v.top + v.h + 22 + int((t + 8) * 1.32) + 4]
        m.stripTitle.visible = true
        m.stripMeta.visible = true
    end if
    m.rail.translation = [v.rail.cx, v.top]
    m.rail.avail = 1010 - v.top
end sub

sub onSelect()
    c = m.top.content.getChild(m.grid.itemSelected)
    m.top.action = { do: "open", kind: c.kind, i: c.idx }
end sub

sub jumpTo(c as string)
    if m.top.letters.doesExist(c)
        m.grid.jumpToItem = m.top.letters[c]
        onItemFocused()
    end if
end sub

sub onLetter()
    jumpTo(m.rail.selected)
    m.grid.setFocus(true)
end sub

sub onRailExit()
    m.grid.setFocus(true)
end sub

function takeFocus(params = invalid as dynamic) as boolean
    m.grid.setFocus(true)
    return true
end function

' progress bars may have changed after playback
function refresh(params = invalid as dynamic) as boolean
    if m.top.kind = "show" or m.top.content = invalid then return true
    for i = 0 to m.top.content.getChildCount() - 1
        c = m.top.content.getChild(i)
        c.progress = progressFrac(c.k)
    end for
    return true
end function

function onKeyEvent(key as string, press as boolean) as boolean
    if not press then return false
    if m.grid.hasFocus()
        if key = "right"
            m.rail.callFunc("enter", m.rail.current)
            return true
        else if key = "fastforward" or key = "rewind"
            cur = letterAt(m.grid.itemFocused)
            for i = 0 to m.order.count() - 1
                if m.order[i] = cur
                    j = i + 1
                    if key = "rewind" then j = i - 1
                    if j >= 0 and j < m.order.count() then jumpTo(m.order[j])
                    exit for
                end if
            end for
            return true
        end if
    end if
    return false
end function
