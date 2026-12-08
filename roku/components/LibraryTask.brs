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
