sub init()
    t = theme()
    m.headingL = m.top.findNode("heading")
    m.headingL.font = font(44, true)
    m.headingL.color = t.text
    m.sub = m.top.findNode("sub")
    m.sub.font = font(24)
    m.sub.color = t.muted
    m.list = m.top.findNode("list")
    m.list.font = font(28)
    m.list.focusedFont = font(28, true)
    m.list.color = t.text
    m.list.focusedColor = t.bg
    m.list.observeField("itemSelected", "onSelect")
    m.global.observeField("palette", "onPalette")
    onPalette()
end sub

sub onPalette()
    m.list.focusBitmapBlendColor = accent()
end sub

sub build()
    m.headingL.text = m.top.heading
    root = CreateObject("roSGNode", "ContentNode")
    for i = 0 to m.top.tags.count() - 1
        c = root.createChild("ContentNode")
        n = 0
        if m.top.counts <> invalid and i < m.top.counts.count() then n = m.top.counts[i]
        unit = " titles"
        if n = 1 then unit = " title"
        c.title = "  " + tagTitle(m.top.tags[i]) + "   ·   " + n.toStr() + unit
    end for
    m.list.content = root
end sub

sub onSelect()
    m.top.action = { do: "tag", tag: m.top.tags[m.list.itemSelected] }
end sub

function takeFocus(params = invalid as dynamic) as boolean
    m.list.setFocus(true)
    return true
end function

function refresh(params = invalid as dynamic) as boolean
    return true
end function
