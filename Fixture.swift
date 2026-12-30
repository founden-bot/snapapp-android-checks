import AppKit
import ScreenCaptureKit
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
class Probe: NSObject, SCContentSharingPickerObserver {
    func contentSharingPicker(_ picker: SCContentSharingPicker, didCancelFor stream: SCStream?) { NSLog("TEST: cancelled") }
    func contentSharingPickerStartDidFailWithError(_ error: Error) { NSLog("TEST: failed %@",error.localizedDescription) }
    func contentSharingPicker(_ picker: SCContentSharingPicker, didUpdateWith filter: SCContentFilter, for stream: SCStream?) { NSLog("TEST: chosen %@ %@ %@",String(describing:filter.style),NSStringFromRect(filter.contentRect),String(describing:filter.pointPixelScale)) }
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
