import AppKit
import ScreenCaptureKit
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
let box = NSWindow(contentRect: NSRect(x: 60, y: 120, width: 400, height: 300), styleMask: [.titled,.closable], backing: .buffered, defer: false)
box.title = "Window proof"
box.backgroundColor = NSColor(srgbRed: 0.1, green: 0.64, blue: 0.42, alpha: 1)
let label = NSTextField(labelWithString: "Travel receipt     27.50")
label.font = .systemFont(ofSize: 24, weight: .semibold)
label.textColor = .white
label.frame = NSRect(x: 38, y: 145, width: 320, height: 50)
box.contentView?.addSubview(label)
box.makeKeyAndOrderFront(nil)
app.activate(ignoringOtherApps: true)
class Probe: NSObject, SCContentSharingPickerObserver,SCStreamOutput,SCStreamDelegate {
    var active: SCStream?
    func stream(_ stream: SCStream, didOutputSampleBuffer sample: CMSampleBuffer, of type: SCStreamOutputType) {
        guard active === stream, sample.isValid, let b=sample.imageBuffer else {return}
        active=nil
        NSLog("TEST: got %d × %d",CVPixelBufferGetWidth(b),CVPixelBufferGetHeight(b))
        stream.stopCapture { _ in NSLog("TEST: stopped %@", String(describing: CGPreflightScreenCaptureAccess())) }
    }
    func stream(_ stream: SCStream, didStopWithError error: Error) { NSLog("TEST: lost %@",error.localizedDescription) }

    func contentSharingPicker(_ picker: SCContentSharingPicker, didCancelFor stream: SCStream?) { NSLog("TEST: cancelled") }
    func contentSharingPickerStartDidFailWithError(_ error: Error) { NSLog("TEST: failed %@",error.localizedDescription) }
    func contentSharingPicker(_ picker: SCContentSharingPicker, didUpdateWith filter: SCContentFilter, for stream: SCStream?) { NSLog("TEST: chosen %@ %@ %@",String(describing:filter.style),NSStringFromRect(filter.contentRect),String(describing:filter.pointPixelScale))
        let c=SCStreamConfiguration()
        c.width=Int(filter.contentRect.width*CGFloat(filter.pointPixelScale))
        c.height=Int(filter.contentRect.height*CGFloat(filter.pointPixelScale))
        c.showsCursor=false;c.capturesAudio=false;c.ignoreShadowsSingleWindow=true
        let live=SCStream(filter:filter,configuration:c,delegate:self)
        active=live
        do {
            try live.addStreamOutput(self,type:.screen,sampleHandlerQueue:.main)
            live.startCapture { e in NSLog("TEST: started %@",e?.localizedDescription ?? "OK") }
        } catch { NSLog("TEST: issue %@",error.localizedDescription) }
    }
}
let probe = Probe()
if CommandLine.arguments.contains("pick") {
    let picker=SCContentSharingPicker.shared
    var c=SCContentSharingPickerConfiguration()
    c.allowedPickerModes = [.singleWindow]
    c.allowsChangingSelectedContent=false
    picker.defaultConfiguration=c
    picker.add(probe)
    picker.isActive=true
    box.orderOut(nil)
    DispatchQueue.main.asyncAfter(deadline:.now()+0.35) {
        NSLog("TEST: before %@", String(describing:CGPreflightScreenCaptureAccess()))
        picker.present(using:.window)
    }
}
app.run()
