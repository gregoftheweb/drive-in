' Drive-In: a movie + TV browser for a USB drive prepared by drivein_prep.py.
' args may carry a deep link (contentId = an item key from library.json, mediaType); roInput brings
' deep links while the app is already running. MainScene acts on them once the library is ready.
sub Main(args as dynamic)
    screen = CreateObject("roSGScreen")
    port = CreateObject("roMessagePort")
    screen.setMessagePort(port)
    scene = screen.CreateScene("MainScene")
    screen.show()
    input = CreateObject("roInput")
    input.setMessagePort(port)
    if args <> invalid and args.contentId <> invalid then scene.deepLink = { contentId: args.contentId, mediaType: args.mediaType }
    while true
        msg = wait(0, port)
        if type(msg) = "roSGScreenEvent" and msg.isScreenClosed() then return
        if type(msg) = "roInputEvent" and msg.isInput()
            info = msg.getInfo()
            if info.contentId <> invalid then scene.deepLink = { contentId: info.contentId, mediaType: info.mediaType }
        end if
    end while
end sub
