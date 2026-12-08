sub init()
    t = theme()
    m.grid = m.top.findNode("grid")
    m.rail = m.top.findNode("rail")
    m.headingL = m.top.findNode("heading")
    m.headingL.font = font(44, true)
    m.headingL.color = t.text
    m.countL = m.top.findNode("count")
    m.countL.font = font(24)
    m.countL.color = t.muted
    m.grid.observeField("itemSelected", "onSelect")
    m.grid.observeField("itemFocused", "onItemFocused")
    m.rail.observeField("selected", "onLetter")
    m.rail.observeField("exitLeft", "onRailExit")
end sub

sub onContent()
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
    m.countL.translation = [96 + Len(m.top.heading) * 27 + 28, 166]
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
