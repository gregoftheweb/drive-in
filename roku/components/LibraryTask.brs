sub init()
    m.top.functionName = "loadLibrary"
end sub

' Runs for the life of the app: wait for a drive, load it, then watch until it goes away, and repeat.
' Status: nodrive / nopackage / loading / badpackage / ready / removed.
sub loadLibrary()
    fs = CreateObject("roFileSystem")
    port = CreateObject("roMessagePort")
    fs.setMessagePort(port)             ' USB add/remove events wake the waits below early
    m.top.observeField("demo", port)    ' and so does the scene asking for the demo
    while true
        root = waitForDrive(fs, port)
        m.top.demo = false
        m.top.status = "loading"
        lib = ParseJson(ReadAsciiFile(root + ".drivein/library.json"))
        if lib = invalid or lib.schema = invalid
            m.top.status = "badpackage"
        else
            publish(lib, root)
            m.top.status = "ready"
        end if
        waitForRemoval(fs, port, root)
        m.top.status = "removed"
    end while
end sub

' the first USB volume with a Drive-In package, e.g. "ext1:/". Meanwhile, the demo if asked for.
function waitForDrive(fs as object, port as object) as string
    announced = ""
    while true
        for each v in fs.getVolumeList()
            if Left(v, 3) = "ext" and fs.exists(v + "/.drivein/library.json") then return v + "/"
        end for
        if m.top.demo
            if announced <> "demo"
                lib = ParseJson(ReadAsciiFile("pkg:/demo/library.json"))
                publish(lib, "pkg:/demo/")
                m.top.status = "ready"
                announced = "demo"
            end if
        else                                ' (an unprepared drive doesn't interrupt the demo)
            status = "nodrive"
            for each v in fs.getVolumeList()
                if Left(v, 3) = "ext" then status = "nopackage"
            end for
            if status <> announced
                m.top.status = status
                announced = status
            end if
        end if
        wait(2000, port)
    end while
    return ""
end function

' Returns once the drive (or its package) is gone. The add/remove events end the wait early; the
' timeout re-checks anyway, in case a box doesn't send them.
sub waitForRemoval(fs as object, port as object, root as string)
    while fs.exists(root + ".drivein/library.json")
        wait(3000, port)
    end while
end sub

sub publish(lib as object, root as string)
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
end sub

function gridContent(items as object, kind as string) as object
    root = CreateObject("roSGNode", "ContentNode")
    for i = 0 to items.count() - 1
        root.appendChild(card(items[i], kind, i))
    end for
    return root
end function
