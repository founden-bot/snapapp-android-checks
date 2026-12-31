import ScreenCaptureKit
import AppKit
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
let box = NSWindow(contentRect: NSRect(x: 10, y: 120, width: 400, height: 300), styleMask: [.titled,.closable], backing: .buffered, defer: false)
box.title = "Window proof"
box.backgroundColor = NSColor(srgbRed: 0.1, green: 0.64, blue: 0.42, alpha: 1)
let label = NSTextField(labelWithString: "Travel receipt     27.50")
label.font = .systemFont(ofSize: 24, weight: .semibold)
label.textColor = .white
label.frame = NSRect(x: 38, y: 145, width: 320, height: 50)
box.contentView?.addSubview(label)
box.makeKeyAndOrderFront(nil)
app.activate(ignoringOtherApps: true)

class Trial:NSObject, SCStreamOutput, SCStreamDelegate, SCContentSharingPickerObserver {
    var stream:SCStream?
    var count=0
    var started=false
    var captured:(Int,Int)?
    var finishing=false
    let picker=SCContentSharingPicker.shared
    func ask() {
        var config=SCContentSharingPickerConfiguration()
        config.allowedPickerModes=[.singleWindow]
        config.allowsChangingSelectedContent = CommandLine.arguments.contains("default")
        picker.defaultConfiguration=config
        picker.add(self)
        picker.isActive=true
        NSLog("TEST: request %d authorized %@",count+1,String(CGPreflightScreenCaptureAccess()))
        picker.present(using:.window)
    }
    func end(_ width:Int, _ height:Int) {
        count+=1
        picker.remove(self)
        picker.isActive=false
        stream=nil
        finishing=false
        started=false
        captured=nil
        NSLog("TEST: finished %d %d %d authorized %@",count,width,height,String(CGPreflightScreenCaptureAccess()))
        guard count<3 else {return}
        DispatchQueue.main.asyncAfter(deadline:.now()+7){self.ask()}
    }
    func fail(_ error:Error?) { NSLog("TEST: problem %@",error?.localizedDescription ?? "no image") }
    func contentSharingPicker(_ picker:SCContentSharingPicker,didCancelFor stream:SCStream?) { NSLog("TEST: cancelled") }
    func contentSharingPickerStartDidFailWithError(_ error:Error) { fail(error) }
    func contentSharingPicker(_ picker:SCContentSharingPicker,didUpdateWith f:SCContentFilter,for stream:SCStream?) {
        guard f.style == .window else{return}
        DispatchQueue.main.async {
            guard self.stream == nil, stream == nil else {return}
            let config=SCStreamConfiguration()
            config.width=Int(f.contentRect.width * CGFloat(f.pointPixelScale))
            config.height=Int(f.contentRect.height * CGFloat(f.pointPixelScale))
            config.ignoreShadowsSingleWindow=true
            config.showsCursor=false
            config.capturesAudio=false
            config.pixelFormat=kCVPixelFormatType_32BGRA
            let s=SCStream(filter:f,configuration:config,delegate:self)
            self.stream=s
            do {
                try s.addStreamOutput(self,type:.screen,sampleHandlerQueue:.main)
                s.startCapture{ e in
                    if let e {self.fail(e);return}
                    DispatchQueue.main.async {
                        guard s === self.stream else{return}
                        NSLog("TEST: started %d",self.count+1)
                        self.started=true
                        self.stopIfReady(s)
                    }
                }
            }catch{self.fail(error)}
        }
    }
    func stream(_ s: SCStream,didOutputSampleBuffer sample:CMSampleBuffer,of type:SCStreamOutputType){
        guard s===stream, !finishing, captured==nil, let b=sample.imageBuffer,
            let attrs=(CMSampleBufferGetSampleAttachmentsArray(sample,createIfNecessary:false) as? [[SCStreamFrameInfo:Any]])?.first,
            let status=attrs[.status] as? Int, SCFrameStatus(rawValue:status) == .complete else{return}
        NSLog("TEST: frame %d",count+1)
        captured=(CVPixelBufferGetWidth(b),CVPixelBufferGetHeight(b))
        stopIfReady(s)
    }
    func stopIfReady(_ s:SCStream) {
        guard started, let (w,h)=captured, !finishing else {return}
        finishing=true
        s.stopCapture{e in
            if let e {self.fail(e)}
            DispatchQueue.main.async {
                try? s.removeStreamOutput(self,type:.screen)
                self.end(w,h)
            }
        }
    }
    func stream(_ s:SCStream,didStopWithError error:Error) {fail(error)}
}
let trial=Trial()
if CommandLine.arguments.contains("trial"){
    box.orderOut(nil)
    DispatchQueue.main.asyncAfter(deadline:.now()+1){trial.ask()}
}
app.run()
