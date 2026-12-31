import AppKit
if CommandLine.arguments.contains("sample") {
    let path=CommandLine.arguments[2]
    let image=NSBitmapImageRep(data:try! Data(contentsOf:URL(fileURLWithPath:path)))!
    let color=image.colorAt(x:44,y:72)!.usingColorSpace(.sRGB)!
    print(image.pixelsWide,image.pixelsHigh,color.redComponent,color.greenComponent,color.blueComponent,color.alphaComponent)
    exit(0)
}
if CommandLine.arguments.contains("covered") {
    let image=NSBitmapImageRep(data:try! Data(contentsOf:URL(fileURLWithPath:CommandLine.arguments[2])))!
    let original=NSBitmapImageRep(data:try! Data(contentsOf:URL(fileURLWithPath:"out/selected.png")))!
    guard original.pixelsWide == image.pixelsWide && original.pixelsHigh == image.pixelsHigh else {exit(1)}
    let scale = image.pixelsWide / 400
    guard scale > 0 else {exit(1)}
    var digits = 0, label = 0
    // Test the actual white pixels of the synthetic receipt, allowing for OS font metrics.
    for y in (105*scale)..<(225*scale) {
        for x in (34*scale)..<(311*scale) {
            let before = original.colorAt(x:x,y:y)!.usingColorSpace(.sRGB)!
            guard before.redComponent>0.85 && before.greenComponent>0.85 && before.blueComponent>0.85 else {continue}
            let c = image.colorAt(x:x,y:y)!.usingColorSpace(.sRGB)!
            if x >= 205*scale {
                digits += 1
                guard c.redComponent<0.03 && c.greenComponent<0.03 && c.blueComponent<0.03 && c.alphaComponent>0.97 else {exit(1)}
            } else if x < 166*scale {
                label += 1
                guard c.redComponent>0.8 && c.greenComponent>0.8 && c.blueComponent>0.8 else {exit(1)}
            }
        }
    }
    guard digits>70 && label>120 else {exit(1)}
    print(digits, label)
    exit(0)
}
if CommandLine.arguments.contains("paste") {
    guard let tiff=NSPasteboard.general.data(forType:.tiff), let image=NSBitmapImageRep(data:tiff) else {exit(1)}
    try! image.representation(using:.png,properties:[:])!.write(to:URL(fileURLWithPath:"out/pasted.png"))
    print(image.pixelsWide,image.pixelsHigh)
    exit(0)
}
if CommandLine.arguments.contains("drag") {
    let args = CommandLine.arguments.dropFirst(2).map { Int($0)! }
    let shot=NSBitmapImageRep(data:try! Data(contentsOf:URL(fileURLWithPath:"out/before-drag.png")))!
    let scale = CGFloat(shot.pixelsWide)/CGDisplayBounds(CGMainDisplayID()).width
    let x = Int(CGFloat(args[0]+args[2]/2)*scale), y = Int(CGFloat(args[1]+args[3]/2)*scale)
    func green(_ x:Int, _ y:Int) -> Bool {
        guard let c=shot.colorAt(x:x,y:y)?.usingColorSpace(.sRGB) else {return false}
        return c.greenComponent>0.45 && c.blueComponent>0.3 && c.redComponent<0.24 && c.blueComponent<0.64
    }
    var l = x, r = x
    // Measure the actual canvas layout after the tool and any offer are visible.
    let scanY = y + Int(64*scale)
    while green(l, scanY) {l -= 1}
    while green(r, scanY) {r += 1}
    guard r-l>130 else {exit(1)}
    let sampleX=l+(r-l)/4
    let top=(Int(CGFloat(args[1]+88)*scale)...scanY).first {green(sampleX,$0)}!
    let bottom=(scanY...Int(CGFloat(args[1]+args[3]-32)*scale)).reversed().first {green(sampleX,$0)}!
    let area=CGRect(x:CGFloat(l)/scale,y:CGFloat(top)/scale,width:CGFloat(r-l)/scale,height:CGFloat(bottom-top)/scale)
    print("image",area)
    let src=CGEventSource(stateID:.hidSystemState)
    for i in -1...11 {
        let t:CGEventType = i == -1 ? .mouseMoved : (i == 0 ? .leftMouseDown : (i == 11 ? .leftMouseUp : .leftMouseDragged))
        let progress = CGFloat(max(0,min(i,10)))/10
        let p = CGPoint(x:area.minX+(0.49+0.24*progress)*area.width, y:area.minY+(0.29+0.22*progress)*area.height)
        let e=CGEvent(mouseEventSource:src, mouseType:t, mouseCursorPosition:p,mouseButton:.left)
        e?.setIntegerValueField(.mouseEventClickState,value:1)
        e?.post(tap:.cghidEventTap)
        Thread.sleep(forTimeInterval:0.06)
    }
    exit(0)
}
if CommandLine.arguments.contains("hover") {
    let point=CGPoint(x: Double(CommandLine.arguments[2])!,y: Double(CommandLine.arguments[3])!)
    let src=CGEventSource(stateID:.hidSystemState)
    let pos=CGEvent(source:nil)?.location ?? .zero
    for i in 1...15 {
        let t=CGFloat(i)/15.0
        let p=CGPoint(x:pos.x+(point.x-pos.x)*t, y:pos.y+(point.y-pos.y)*t)
        CGEvent(mouseEventSource:src, mouseType:.mouseMoved,mouseCursorPosition:p,mouseButton:.left)?.post(tap:.cghidEventTap)
        Thread.sleep(forTimeInterval:0.04)
    }
    exit(0)
}
if CommandLine.arguments.contains("target") {
    let point=CGPoint(x: Double(CommandLine.arguments[2])!,y: Double(CommandLine.arguments[3])!)
    let src=CGEventSource(stateID:.hidSystemState)
    for t:CGEventType in [.mouseMoved, .leftMouseDown,.leftMouseUp] {
        let e=CGEvent(mouseEventSource:src, mouseType:t, mouseCursorPosition:point,mouseButton:.left)
        e?.setIntegerValueField(.mouseEventClickState,value:1)
        e?.post(tap:.cghidEventTap)
        Thread.sleep(forTimeInterval:t == .mouseMoved ? 0.9 : 0.12)
    }
    exit(0)
}
if CommandLine.arguments.contains("windows") {
    let ws=CGWindowListCopyWindowInfo([.optionOnScreenOnly,.excludeDesktopElements], kCGNullWindowID) as? [[String:Any]] ?? []
    for row in ws {
        let owner=row["kCGWindowOwnerName"] as? String ?? ""
        if ["Window Server","Wallpaper","Dock"].contains(owner) {continue}
        print(owner,row["kCGWindowName"] ?? "",row["kCGWindowLayer"] ?? 0,row["kCGWindowBounds"] ?? "")
    }
    exit(0)
}
let app = NSApplication.shared
app.setActivationPolicy(.regular)
let box = NSWindow(contentRect: NSRect(x: 10, y: 120, width: 400, height: 300), styleMask: CommandLine.arguments.contains("resize") ? [.titled,.closable,.resizable] : [.titled,.closable], backing: .buffered, defer: false)
box.title = "Window proof"
box.backgroundColor = NSColor(srgbRed: 0.1, green: 0.64, blue: 0.42, alpha: 1)
let label = NSTextField(labelWithString: "Travel receipt     27.50")
label.font = .systemFont(ofSize: 24, weight: .semibold)
label.textColor = .white
label.frame = NSRect(x: 38, y: 145, width: 320, height: 50)
box.contentView?.addSubview(label)
box.makeKeyAndOrderFront(nil)
app.activate(ignoringOtherApps: true)
app.run()
