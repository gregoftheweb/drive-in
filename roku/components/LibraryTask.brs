sub init()
    m.top.functionName = "loadLibrary"
end sub

sub loadLibrary()
    fs = CreateObject("roFileSystem")
    announced = ""
    while true
        root = ""
        for each v in fs.getVolumeList()
            if Left(v, 3) = "ext" and fs.exists(v + "/.drivein/library.json")
                root = v + "/"
                exit for
            end if
        end for
        if root <> "" then exit while
        status = "nodrive"
        for each v in fs.getVolumeList()
            if Left(v, 3) = "ext" then status = "nopackage"
        end for
        if status <> announced
            m.top.status = status
            announced = status
        end if
        sleep(2000)
    end while

    m.top.status = "loading"
    lib = ParseJson(ReadAsciiFile(root + ".drivein/library.json"))
    if lib = invalid or lib.schema = invalid
        m.top.status = "badpackage"
        return
    end if
    m.root = root

    m.top.movieContent = gridContent(lib.movies, "movie")
    m.top.showContent = gridContent(lib.shows, "show")
    if lib.home = invalid then lib.home = []          ' schema 1 drives have no family videos
    m.top.homeContent = gridContent(lib.home, "home")

    rows = []
    for each r in lib.rows
        row = CreateObject("roSGNode", "ContentNode")
        row.title = r.title
        src = lib.movies
        if r.type = "show" then src = lib.shows
        if r.type = "home" then src = lib.home
        for each i in r.items
            row.appendChild(card(src[i], r.type, i))
        end for
        rows.push(row)
    end for
    m.top.rowNodes = rows
    m.top.root = root
    m.top.lib = lib
    m.top.status = "ready"
end sub

function gridContent(items as object, kind as string) as object
    root = CreateObject("roSGNode", "ContentNode")
    for i = 0 to items.count() - 1
        root.appendChild(card(items[i], kind, i))
    end for
    return root
end function

' A poster card. Extra fields: kind, idx, k, playable, progress.
function card(it as object, kind as string, i as integer) as object
    c = CreateObject("roSGNode", "ContentNode")
    c.addFields({ kind: kind, idx: i, k: it.k, playable: true, progress: 0.0, line2: "" })
    c.title = it.title
    if it.year <> invalid and it.year > 0 then c.line2 = it.year.toStr()
    if kind = "home" and it.date <> invalid then c.line2 = it.date
    if kind = "home" and it.date = "" then c.line2 = "undated"
    if kind = "show" then c.line2 = c.line2 + "  ·  " + it.count.toStr() + " ep"
    if it.thumb <> "" then c.HDPosterUrl = m.root + it.thumb
    if it.backdrop <> "" then c.HDBackgroundImageUrl = m.root + it.backdrop
    c.description = it.overview
    c.shortDescriptionLine1 = metaLine(it)
    if it.playable <> invalid then c.playable = it.playable
    if kind <> "show" then c.progress = progressFrac(it.k)
    return c
end function
