sub init()
    t = theme()
    m.backdrop = m.top.findNode("backdrop")
    m.title = m.top.findNode("title")
    m.title.font = font(56, true)
    m.title.color = t.text
    m.meta = m.top.findNode("meta")
    m.meta.font = font(25)
    m.meta.color = t.muted
    m.overview = m.top.findNode("overview")
    m.overview.font = font(24)
    m.overview.color = t.text
    m.overview.lineSpacing = 6
    m.tags = m.top.findNode("tags")
    m.tags.font = font(22)
    m.tags.color = t.muted
    m.seasons = m.top.findNode("seasons")
    m.seasons.font = font(26)
    m.seasons.focusedFont = font(26, true)
    m.seasons.color = t.muted
    m.seasons.focusedColor = t.bg
    m.episodes = m.top.findNode("episodes")
    m.choice = m.top.findNode("choice")
    m.choiceTitle = m.top.findNode("choiceTitle")
    m.choiceTitle.font = font(30, true)
    m.choiceTitle.color = t.text
    m.choiceButtons = m.top.findNode("choiceButtons")
    m.choiceButtons.observeField("selected", "onChoice")
    m.seasons.observeField("itemFocused", "onSeasonFocused")
    m.episodes.observeField("itemSelected", "onEpisode")
    m.seasons.observeField("itemSelected", "onSeasonSelected")
    m.global.observeField("palette", "onPalette")
    onPalette()
end sub

sub onPalette()
    m.seasons.focusBitmapBlendColor = accent()
end sub

sub draw()
    it = m.top.item
    if it.backdrop <> "" then m.backdrop.uri = m.top.root + it.backdrop
    m.title.text = it.title
    m.meta.text = metaLine(it) + "  ·  " + it.count.toStr() + " episodes"
    m.overview.text = it.overview
    m.tags.text = tagLine(it)
    m.tags.translation = [96, 212 + m.overview.boundingRect().height + 14]
    sc = CreateObject("roSGNode", "ContentNode")
    for each se in it.seasons
        c = sc.createChild("ContentNode")
        c.title = "  " + LCase(se.title)
    end for
    m.seasons.content = sc
    ' open on the next episode to watch
    m.cur = nextUp()
    m.seasons.jumpToItem = m.cur.s
    showSeason(m.cur.s)
    m.episodes.jumpToItem = m.cur.e
end sub

' first part-watched episode, else the one after the last watched, else s1e1
function nextUp() as object
    it = m.top.item
    best = { s: 0, e: 0 }
    bestT = -1
    for si = 0 to it.seasons.count() - 1
        eps = it.seasons[si].episodes
        for ei = 0 to eps.count() - 1
            pr = progressGet(eps[ei].k)
            if pr <> invalid and pr.t > bestT
                bestT = pr.t
                best = { s: si, e: ei }
                if pr.w = true
                    if ei + 1 < eps.count()
                        best = { s: si, e: ei + 1 }
                    else if si + 1 < it.seasons.count()
                        best = { s: si + 1, e: 0 }
                    end if
                end if
            end if
        end for
    end for
    return best
end function

sub showSeason(si as integer)
    m.si = si
    se = m.top.item.seasons[si]
    ec = CreateObject("roSGNode", "ContentNode")
    for each ep in se.episodes
        c = ec.createChild("ContentNode")
        c.addFields({ progress: progressFrac(ep.k) })
        num = "e" + ep.e.toStr()
        if ep.e2 > 0 then num = num + "–" + ep.e2.toStr()
        c.title = num + "   " + ep.title
        bits = []
        if ep.runtime > 0 then bits.push(fmtDuration(ep.runtime))
        if ep.aired <> "" then bits.push(ep.aired)
        if isWatched(ep.k) then bits.push("watched")
        if ep.playable = false then bits.push("may not play: " + ep.why)
        c.shortDescriptionLine1 = bits.join("  ·  ")
        c.description = ep.overview
        if ep.still <> "" then c.HDPosterUrl = m.top.root + ep.still
    end for
    m.episodes.content = ec
end sub

sub onSeasonFocused()
    if m.seasons.itemFocused <> m.si then showSeason(m.seasons.itemFocused)
end sub

sub onSeasonSelected()
    m.episodes.setFocus(true)
end sub

sub onEpisode()
    m.ei = m.episodes.itemSelected
    ep = m.top.item.seasons[m.si].episodes[m.ei]
    pr = progressGet(ep.k)
    if pr <> invalid and pr.w <> true and pr.p >= 60
        m.resumeAt = pr.p
        m.choiceTitle.text = "s" + ep.s.toStr() + " · e" + ep.e.toStr() + "  " + ep.title
        m.choiceButtons.buttons = [{ id: "resume", label: "resume " + fmtClock(pr.p) }, { id: "start", label: "from start" }]
        ' centre the buttons
        w = 0
        for each b in m.choiceButtons.buttons
            w = w + Len(b.label) * 16 + 64 + 20
        end for
        m.choiceButtons.translation = [int((1920 - w + 20) / 2), 500]
        m.choice.visible = true
        m.choiceButtons.focusIndex = 0
        m.choiceButtons.setFocus(true)
    else
        playEp(0)
    end if
end sub

sub onChoice()
    from = 0
    if m.choiceButtons.selected = "resume" then from = m.resumeAt
    m.choice.visible = false
    m.episodes.setFocus(true)
    playEp(from)
end sub

sub playEp(from as integer)
    m.top.action = { do: "play", kind: "episode", i: m.top.idx, s: m.si, e: m.ei, from: from }
end sub

function refresh(params = invalid as dynamic) as boolean
    if m.si = invalid then return true
    keep = m.episodes.itemFocused
    showSeason(m.si)
    m.episodes.jumpToItem = keep
    return true
end function

function takeFocus(params = invalid as dynamic) as boolean
    m.episodes.setFocus(true)
    return true
end function

function onKeyEvent(key as string, press as boolean) as boolean
    if not press then return false
    if m.choice.visible
        if key = "back"
            m.choice.visible = false
            m.episodes.setFocus(true)
            return true
        end if
        return false
    end if
    if key = "left" and m.episodes.hasFocus()
        m.seasons.setFocus(true)
        return true
    else if key = "right" and m.seasons.hasFocus()
        m.episodes.setFocus(true)
        return true
    else if key = "OK" and m.seasons.hasFocus()
        m.episodes.setFocus(true)
        return true
    end if
    return false
end function
