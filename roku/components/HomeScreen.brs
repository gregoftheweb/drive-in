sub init()
    t = theme()
    m.list = m.top.findNode("rows")
    m.backdrop = m.top.findNode("backdrop")
    m.title = m.top.findNode("title")
    m.title.font = font(52, true)
    m.title.color = t.text
    m.meta = m.top.findNode("meta")
    m.meta.font = font(24)
    m.meta.color = t.muted
    m.overview = m.top.findNode("overview")
    m.overview.font = font(25)
    m.overview.color = t.text
    m.overview.lineSpacing = 6
    m.list.rowLabelFont = font(24, true)
    m.list.rowLabelColor = t.muted
    m.list.rowCounterFont = font(20)
    m.list.rowCounterColor = t.muted
    m.list.observeField("rowItemFocused", "onFocus")
    m.list.observeField("rowItemSelected", "onSelect")
    m.timer = m.top.findNode("heroTimer")
    m.timer.observeField("fire", "showHero")
    m.top.observeField("rows", "rebuild")
    m.lucky = m.top.findNode("lucky")
    m.lucky.buttons = [{ id: "lucky", label: "i'm feeling lucky" }]
    m.lucky.observeField("selected", "onLucky")
end sub

sub onLucky()
    m.luckyFocus = true
    m.top.action = { do: "lucky" }
end sub

sub rebuild()
    root = CreateObject("roSGNode", "ContentNode")
    if m.top.continueRow <> invalid and m.top.continueRow.getChildCount() > 0
        root.appendChild(m.top.continueRow)
    end if
    for each r in m.top.rows
        root.appendChild(r)
    end for
    m.list.content = root
    onFocus()
end sub

function focusedCard() as object
    f = m.list.rowItemFocused
    if f = invalid or m.list.content = invalid or f.count() < 2 then return invalid
    row = m.list.content.getChild(f[0])
    if row = invalid then return invalid
    return row.getChild(f[1])
end function

sub onFocus()
    m.timer.control = "stop"
    m.timer.control = "start"
end sub

sub showHero()
    c = focusedCard()
    if c = invalid then return
    m.backdrop.uri = c.HDBackgroundImageUrl
    m.title.text = c.title
    m.meta.text = c.shortDescriptionLine1
    m.overview.text = c.description
end sub

sub onSelect()
    c = focusedCard()
    if c = invalid then return
    m.top.action = { do: "open", kind: c.kind, i: c.idx }
end sub

function takeFocus(params = invalid as dynamic) as boolean
    if m.luckyFocus = true then m.lucky.setFocus(true) else m.list.setFocus(true)
    return true
end function

' Continue-watching row may have changed: rebuild, keep the user near where they were.
function refresh(params = invalid as dynamic) as boolean
    rebuild()
    return true
end function

' up from the first row -> lucky button; up again falls through to the scene (nav bar)
function onKeyEvent(key as string, press as boolean) as boolean
    if not press then return false
    if key = "up" and m.list.hasFocus()
        m.luckyFocus = true
        m.lucky.setFocus(true)
        return true
    else if key = "down" and m.lucky.isInFocusChain()
        m.luckyFocus = false
        m.list.setFocus(true)
        return true
    end if
    return false
end function
