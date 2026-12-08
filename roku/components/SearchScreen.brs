sub init()
    t = theme()
    m.kb = m.top.findNode("kb")
    m.results = m.top.findNode("results")
    m.hint = m.top.findNode("hint")
    m.hint.font = font(26)
    m.hint.color = t.muted
    m.hint.lineSpacing = 8
    m.hint.text = "type a title, actor, director, year, genre or tag." + chr(10) + chr(10) + "right arrow jumps to the results."
    m.count = m.top.findNode("count")
    m.count.font = font(24)
    m.count.color = t.muted
    m.kb.observeField("text", "onText")
    m.results.observeField("itemSelected", "onSelect")
    m.kb.textEditBox.textColor = t.text
    m.kb.textEditBox.hintTextColor = t.muted
    m.kb.textEditBox.hintText = "search"
    if m.kb.textEditBox.voiceEnabled <> true then m.kb.textEditBox.voiceEnabled = true
    m.voice = m.top.findNode("voice")
    m.voice.font = font(22)
    m.voice.color = t.muted
    m.voice.lineSpacing = 6
    m.online = invalid
    m.netTimer = m.top.findNode("netTimer")
    m.netTimer.observeField("fire", "checkNet")
    m.top.observeField("visible", "onVisible")
    checkNet()
    m.netTimer.control = "start"
    m.global.observeField("palette", "onPalette")
    onPalette()
end sub

sub onPalette()
    t = theme()
    p = CreateObject("roSGNode", "RSGPalette")
    p.colors = { KeyboardColor: t.panel, PrimaryTextColor: t.text, SecondaryItemColor: t.muted, FocusColor: accent(), FocusItemColor: t.bg }
    m.kb.palette = p
end sub

' Voice always stays on (Roku shows its own message if it can't reach its servers); this only tells
' people when there's no internet so they know to type. Checked every 5 s while search is showing.
sub checkNet()
    online = CreateObject("roDeviceInfo").GetInternetStatus()
    if m.online <> invalid and online = m.online then return
    m.online = online
    if online
        m.voice.text = "voice: hold the mic button on the remote and say a title, a name or a tag."
    else
        m.voice.text = "no internet right now, so voice search won't work. type with the keyboard instead."
    end if
end sub

sub onVisible()
    if m.top.visible
        checkNet()
        m.netTimer.control = "start"
    else
        m.netTimer.control = "stop"
    end if
end sub

sub onText()
    q = foldQuery(m.kb.text)
    if q = ""
        m.results.content = CreateObject("roSGNode", "ContentNode")
        m.hint.visible = true
        m.count.text = ""
        return
    end if
    words = q.split(" ")
    hits = []
    exact = "|" + q + "|"
    for each it in m.top.index
        if it.tg <> invalid and Instr(1, it.tg, exact) > 0 then hits.push({ key: "0" + it.sk, it: it })
    end for
    isTag = hits.count() > 0
    for each it in m.top.index
        if isTag then exit for
        hay = " " + it.s + " "
        ok = true
        for each w in words
            if Instr(1, hay, " " + w) = 0
                ok = false
                exit for
            end if
        end for
        if ok
            score = 1
            if Left(it.ft, Len(q)) = q or Left(it.sk, Len(q)) = q
                score = 3
            else if Instr(1, " " + it.ft, " " + words[0]) > 0
                score = 2
            end if
            hits.push({ key: (9 - score).toStr() + it.sk, it: it })
        end if
    end for
    hits.sortBy("key")
    root = CreateObject("roSGNode", "ContentNode")
    for each h in hits
        if root.getChildCount() >= 60 and not isTag then exit for
        it = h.it
        c = root.createChild("ContentNode")
        c.addFields({ kind: it.kind, idx: it.i, k: "", playable: it.playable, progress: 0.0, line2: "" })
        c.title = it.title
        yr = ""
        if it.year > 0 then yr = it.year.toStr()
        if it.kind = "show" then yr = yr + "  ·  tv"
        if it.kind = "home" then yr = yr + "  ·  family"
        c.line2 = yr
        if it.thumb <> "" then c.HDPosterUrl = m.top.root + it.thumb
    end for
    m.results.content = root
    m.hint.visible = false
    n = hits.count()
    if isTag
        unit = " titles"
        if n = 1 then unit = " title"
        m.count.text = n.toStr() + unit + " tagged " + chr(34) + m.kb.text + chr(34)
    else if n = 0
        m.count.text = "nothing matches " + chr(34) + m.kb.text + chr(34)
    else if n = 1
        m.count.text = "1 match"
    else if n > 60
        m.count.text = n.toStr() + " matches — showing the best 60"
    else
        m.count.text = n.toStr() + " matches"
    end if
end sub

' opened from a tag pill: type the tag in and start on the results
sub onQuery()
    m.kb.text = m.top.query
    m.wasResults = true
end sub

sub onSelect()
    c = m.results.content.getChild(m.results.itemSelected)
    m.top.action = { do: "open", kind: c.kind, i: c.idx }
end sub

function takeFocus(params = invalid as dynamic) as boolean
    if m.results.content <> invalid and m.results.content.getChildCount() > 0 and m.wasResults = true
        m.results.setFocus(true)
    else
        m.kb.setFocus(true)
    end if
    return true
end function

function refresh(params = invalid as dynamic) as boolean
    return true
end function

function onKeyEvent(key as string, press as boolean) as boolean
    if not press then return false
    if key = "right" and m.kb.isInFocusChain() and m.results.content <> invalid and m.results.content.getChildCount() > 0
        m.results.setFocus(true)
        m.wasResults = true
        return true
    else if key = "left" and m.results.hasFocus()
        m.kb.setFocus(true)
        m.wasResults = false
        return true
    end if
    return false
end function
