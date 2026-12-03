sub init()
    t = theme()
    m.video = m.top.findNode("video")
    m.video.observeField("position", "onPosition")
    m.video.observeField("state", "onState")
    m.video.observeField("contentIndex", "onIndex")
    m.error = m.top.findNode("error")
    et = m.top.findNode("errTitle")
    et.font = font(40, true)
    et.color = t.text
    m.errBody = m.top.findNode("errBody")
    m.errBody.font = font(24)
    m.errBody.color = t.muted
    m.lastSaved = 0
    m.cur = 0
    m.global.observeField("palette", "onPalette")
    onPalette()
end sub

sub onPalette()
    a = accent()
    ' trick-play bar colours
    m.video.trickPlayBar.filledBarBlendColor = a
    m.video.bufferingBar.filledBarBlendColor = a
    m.video.retrievingBar.filledBarBlendColor = a
end sub

function streamFormat(url as string) as string
    ext = LCase(Right(url, 4))
    if ext = ".mkv" then return "mkv"
    if ext = ".mov" then return "mp4"
    if ext = "webm" then return "mkv"
    return "mp4"
end function

sub start()
    r = m.top.request
    m.items = r.items
    root = CreateObject("roSGNode", "ContentNode")
    for each it in r.items
        c = root.createChild("ContentNode")
        c.url = it.url
        c.streamFormat = streamFormat(it.url)
        c.title = it.title
        c.secondaryTitle = it.line2
    end for
    if r.items.count() > 1
        m.video.content = root
        m.video.contentIsPlaylist = true
    else
        m.video.content = root.getChild(0)
    end if
    if r.from <> invalid and r.from > 0 then m.video.seek = r.from
    m.video.control = "play"
end sub

sub onIndex()
    save()
    m.cur = m.video.contentIndex
    if m.cur < 0 then m.cur = 0
    m.lastSaved = 0
end sub

sub onPosition()
    p = m.video.position
    if Abs(p - m.lastSaved) >= 10 then save()
end sub

sub save()
    if m.items = invalid or m.cur >= m.items.count() then return
    it = m.items[m.cur]
    p = int(m.video.position)
    d = int(m.video.duration)
    if d <= 0 then d = it.d
    if p < 5 then return
    progressSet(it.k, p, d)
    m.lastSaved = p
    ' an episode just finished: remember the next one for "continue watching"
    req = m.top.request
    if req.show <> "" and d > 0 and p > d * 0.92
        if m.cur + 1 < m.items.count()
            nx = m.items[m.cur + 1]
            upNextSet(req.show, nx.s, nx.e)
        else
            upNextClear(req.show)
        end if
    end if
end sub

sub onState()
    s = m.video.state
    if s = "finished"
        save()
        m.top.action = { do: "back" }
    else if s = "error"
        m.error.visible = true
        m.errBody.text = m.video.errorMsg + chr(10) + chr(10) + "press back"
    end if
end sub

function finish(params = invalid as dynamic) as boolean
    save()
    m.video.control = "stop"
    return true
end function

function takeFocus(params = invalid as dynamic) as boolean
    m.video.setFocus(true)
    return true
end function

function refresh(params = invalid as dynamic) as boolean
    return true
end function
