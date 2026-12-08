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
    ' memory warnings (certification monitoring): when the OS says memory is short, the scene drops the
    ' tab screens it keeps cached (they're rebuilt on the next visit)
    mem = CreateObject("roAppMemoryMonitor")
    mem.setMessagePort(port)
    mem.EnableMemoryWarningEvent(true)
    dev = CreateObject("roDeviceInfo")
    dev.setMessagePort(port)
    dev.EnableLowGeneralMemoryEvent(true)
    if args <> invalid and args.contentId <> invalid then scene.deepLink = { contentId: args.contentId, mediaType: args.mediaType }
    while true
        msg = wait(0, port)
        if type(msg) = "roSGScreenEvent" and msg.isScreenClosed() then return
        if type(msg) = "roAppMemoryNotificationEvent" or (type(msg) = "roDeviceInfoEvent" and msg.getInfo().generalMemoryLevel <> invalid)
            print "drive-in: memory warning: "; mem.GetMemoryLimitPercent(); "% of "; mem.GetChannelMemoryLimit(); ", "; mem.GetChannelAvailableMemory(); " KB free"
            scene.lowMemory = true
        end if
        if type(msg) = "roInputEvent" and msg.isInput()
            info = msg.getInfo()
            if info.contentId <> invalid then scene.deepLink = { contentId: info.contentId, mediaType: info.mediaType }
        end if
    end while
end sub
