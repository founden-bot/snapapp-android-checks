// Plays someone with a folder of photos: drags it from a desk onto SnapApp Resize with a real mouse, makes the choices, and saves,
// while the screen is filmed. The folder on the desk and the drag are real; the app is the one that is released.
// driver <seconds before the first move> <the folder with photos> <the folder to save in>. Exit 1 when something is not as it should be.
import AppKit
import Carbon.HIToolbox

if CommandLine.arguments.contains("--display") {   // the largest wide picture this Mac's display can show
    let id = CGMainDisplayID(), all = (CGDisplayCopyAllDisplayModes(id, [kCGDisplayShowDuplicateLowResolutionModes: true] as CFDictionary) as? [CGDisplayMode]) ?? []
    print("modes", Set(all.map { "\($0.width)x\($0.height)@\($0.pixelWidth / max(1, $0.width))" }).sorted().joined(separator: " "))
    func rank(_ m: CGDisplayMode) -> Int { (m.width * 9 == m.height * 16 ? 100_000 : 0) - abs(m.width - 1600) + (m.pixelWidth >= 1920 ? 20_000 : 0) + (m.width > 1920 || m.width < 1280 ? -10_000 : 0) }
    if let best = all.filter({ $0.isUsableForDesktopGUI() }).max(by: { rank($0) < rank($1) }) {
        var c: CGDisplayConfigRef?; CGBeginDisplayConfiguration(&c); CGConfigureDisplayWithDisplayMode(c, id, best, nil); let e = CGCompleteDisplayConfiguration(c, .permanently)
        print("display \(best.width)x\(best.height), \(best.pixelWidth) pixels wide, \(e == .success ? "set" : "refused")")
    }
    exit(0)
}
if CommandLine.arguments.contains("--key-s") {   // Command-S for the app in front
    let s = CGEventSource(stateID: .hidSystemState)
    for down in [true, false] { let e = CGEvent(keyboardEventSource: s, virtualKey: CGKeyCode(kVK_ANSI_S), keyDown: down); e?.flags = .maskCommand; e?.post(tap: .cghidEventTap); Thread.sleep(forTimeInterval: 0.05) }
    print("front app:", NSWorkspace.shared.frontmostApplication?.localizedName ?? "none"); exit(0)
}
let photos = URL(fileURLWithPath: CommandLine.arguments[2]), out = URL(fileURLWithPath: CommandLine.arguments[3])

/// The desk behind the app, with the folder on it, which is a real file to whoever takes the drag.
final class Desk: NSView, NSDraggingSource {
    let icon: NSImage = { let i = NSWorkspace.shared.icon(forFile: photos.path); i.size = NSSize(width: 104, height: 104); return i }()
    let place = NSRect(x: 208, y: 520, width: 104, height: 104)
    override func draw(_ dirty: NSRect) {
        NSColor(srgbRed: 0.86, green: 0.91, blue: 0.97, alpha: 1).setFill(); bounds.fill(); icon.draw(in: place)
        let name = NSAttributedString(string: photos.lastPathComponent, attributes: [.font: NSFont.systemFont(ofSize: 15, weight: .medium), .foregroundColor: NSColor(srgbRed: 0.05, green: 0.1, blue: 0.18, alpha: 1)]); name.draw(at: NSPoint(x: place.midX - name.size().width / 2, y: place.minY - 24))
    }
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }
    override func mouseDown(with event: NSEvent) {
        guard place.contains(convert(event.locationInWindow, from: nil)) else { return }
        let item = NSDraggingItem(pasteboardWriter: photos as NSURL); item.setDraggingFrame(place, contents: icon); beginDraggingSession(with: [item], event: event, source: self)
    }
    func draggingSession(_ s: NSDraggingSession, sourceOperationMaskFor c: NSDraggingContext) -> NSDragOperation { .copy }
    func draggingSession(_ s: NSDraggingSession, endedAt p: NSPoint, operation: NSDragOperation) { print("DRAG ended with", operation.rawValue); fflush(stdout) }
}
let app = NSApplication.shared; app.setActivationPolicy(.accessory)
let frame = NSScreen.screens[0].frame, k: CGFloat = 1
let window = NSWindow(contentRect: frame, styleMask: .borderless, backing: .buffered, defer: false); window.level = NSWindow.Level(rawValue: NSWindow.Level.normal.rawValue - 1)
window.contentView = Desk(frame: frame); window.setFrame(frame, display: true); window.orderFront(nil); app.finishLaunching()
print("screen \(Int(frame.width))x\(Int(frame.height)), may post events: \(CGPreflightPostEventAccess())"); fflush(stdout)

// The hand: a thread of its own, so the slides keep drawing.
let source = CGEventSource(stateID: .hidSystemState)
var at = CGPoint(x: 1500, y: 700)
func p(_ x: CGFloat, _ y: CGFloat) -> CGPoint { CGPoint(x: x * k, y: y * k) }
func send(_ type: CGEventType, _ point: CGPoint) { CGEvent(mouseEventSource: source, mouseType: type, mouseCursorPosition: point, mouseButton: .left)?.post(tap: .cghidEventTap) }
func rest(_ s: Double) { Thread.sleep(forTimeInterval: s) }
func ease(_ t: Double) -> Double { t * t * (3 - 2 * t) }
func move(_ to: CGPoint, _ seconds: Double = 0.4) { let from = at, n = max(2, Int(seconds * 90)); for i in 1...n { let t = CGFloat(ease(Double(i) / Double(n))); at = CGPoint(x: from.x + (to.x - from.x) * t, y: from.y + (to.y - from.y) * t); send(.mouseMoved, at); rest(1.0 / 90) } }
func click() { send(.leftMouseDown, at); rest(0.05); send(.leftMouseUp, at) }
func drag(_ points: [CGPoint], _ seconds: Double) {
    move(points[0], 0.35); send(.leftMouseDown, at); let n = max(2, Int(seconds * 90))
    for i in 1...n { let t = ease(Double(i) / Double(n)) * Double(points.count - 1), j = min(points.count - 2, Int(t)), f = CGFloat(t - Double(j)); at = CGPoint(x: points[j].x + (points[j + 1].x - points[j].x) * f, y: points[j].y + (points[j + 1].y - points[j].y) * f); send(.leftMouseDragged, at); rest(1.0 / 90) }
    send(.leftMouseUp, at)
}
func key(_ code: Int, _ flags: CGEventFlags = []) { for down in [true, false] { let e = CGEvent(keyboardEventSource: source, virtualKey: CGKeyCode(code), keyDown: down); e?.flags = flags; e?.post(tap: .cghidEventTap); rest(0.03) } }
func type(_ words: String) { for c in words { for down in [true, false] { let e = CGEvent(keyboardEventSource: source, virtualKey: 0, keyDown: down); var u = Array(String(c).utf16); e?.flags = []; e?.keyboardSetUnicodeString(stringLength: u.count, unicodeString: &u); e?.post(tap: .cghidEventTap) }; rest(0.09) } }
var failed = false
/// Waits for that many finished files: a test Mac that films while it saves takes its time.
func until(_ n: Int) { let end = Date().addingTimeInterval(45); while saved().count < n, Date() < end { rest(0.2) }; print("\(n) files at", Date().timeIntervalSince1970); fflush(stdout) }
func check(_ what: String, _ held: Bool, _ more: String = "") { if !held { failed = true }; print(held ? "PASS" : "FAIL", what, more); fflush(stdout) }
/// The app's windows on the screen: their names and places.
func windows() -> [(String, CGRect)] { ((CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as? [[String: Any]]) ?? []).filter { ($0[kCGWindowOwnerName as String] as? String) == "SnapApp Resize" }.map { (($0[kCGWindowName as String] as? String) ?? "", CGRect(dictionaryRepresentation: $0[kCGWindowBounds as String] as! CFDictionary) ?? .zero) } }
func shot(_ name: String) { let p = Process(); p.executableURL = URL(fileURLWithPath: "/usr/sbin/screencapture"); p.arguments = ["-x", "out/\(name).png"]; try? p.run(); p.waitUntilExit() }
func saved() -> [String] { ((try? FileManager.default.contentsOfDirectory(atPath: out.path)) ?? []).filter { !$0.hasPrefix(".") }.sorted() }

Thread.detachNewThread {
    send(.mouseMoved, at); rest(Double(CommandLine.arguments[1]) ?? 3)
    let start = Date(); print("START \(start.timeIntervalSince1970)"); fflush(stdout)
    guard let w = windows().map(\.1).max(by: { $0.width < $1.width }) else { check("the app has its window", false); exit(1) }
    print("window \(w)")
    // Places in the window, measured from its right edge and its top, as the app lays them out.
    func r(_ right: CGFloat, _ top: CGFloat) -> CGPoint { CGPoint(x: w.maxX - right, y: w.minY + top) }
    move(CGPoint(x: 260, y: frame.height - 572), 0.7); rest(0.25)
    send(.leftMouseDown, at); rest(0.12); let from = at, to = CGPoint(x: w.minX + w.width * 0.42, y: w.midY)
    for i in 1...110 { let t = CGFloat(ease(Double(i) / 110)); at = CGPoint(x: from.x + (to.x - from.x) * t, y: from.y + (to.y - from.y) * t); send(.leftMouseDragged, at); rest(1.0 / 90) }
    rest(0.25); send(.leftMouseUp, at); rest(1.6); if CommandLine.arguments.contains("--shots") { shot("1-dropped") }
    move(CGPoint(x: w.minX + 90, y: w.minY + 472), 0.5); click(); rest(0.9)
    move(r(218, 210), 0.6); click(); rest(0.7)
    move(r(219, 338), 0.45); click(); rest(0.4); move(r(150, 370), 0.3); click(); rest(0.15); type("© Anna Berg"); rest(1.0)
    move(r(78, 564), 0.6); click(); rest(0.8)
    move(r(290, 485), 0.5); click(); rest(1.5); click(); rest(0.6); move(r(36, 564), 0.5); click(); rest(0.6)
    move(CGPoint(x: w.minX + 90, y: w.minY + 184), 0.6); click(); rest(1.3); move(CGPoint(x: w.minX + 90, y: w.minY + 125), 0.4); click(); rest(1.3); move(CGPoint(x: w.minX + 90, y: w.minY + 356), 0.4); click(); rest(1.4)
    print("END \(Date().timeIntervalSince(start)) s"); fflush(stdout); if CommandLine.arguments.contains("--shots") { shot("2-chosen") }
    // Saving for the first time asks for a folder: typed into macOS's own panel.
    move(CGPoint(x: w.maxX - 74, y: w.maxY - 29), 0.6); click(); rest(2.5); print("PANEL \(Date().timeIntervalSince(start)) s")
    key(kVK_ANSI_G, [.maskCommand, .maskShift]); rest(1.2); type(out.path); rest(1.2); key(kVK_Return); rest(1.5); key(kVK_Return); print("SAVING \(Date().timeIntervalSince(start)) s"); until(8); rest(2)
    let one = saved(); check("Save All writes the 8 pictures", one.count == 8, one.joined(separator: " "))
    let sizes = one.compactMap { NSImageRep(contentsOf: out.appendingPathComponent($0)).map { "\($0.pixelsWide)x\($0.pixelsHigh)" } }; check("each 1600 pixels wide", sizes.count == 8 && sizes.allSatisfy { $0 == "1600x1063" }, sizes.joined(separator: " ")); check("each a JPG", one.allSatisfy { $0.hasSuffix(".jpg") })
    key(kVK_ANSI_S, .maskCommand); until(16); rest(2); let two = saved(); check("Command-S saves again without asking, beside the first ones", two.count == 16, "\(two.count) files")
    key(kVK_ANSI_S, .maskCommand); rest(0.5); key(kVK_ANSI_Q, .maskCommand); until(24); rest(3); let three = saved()
    check("Command-Q during a save: the pictures are finished first", three.count == 24 && three.allSatisfy { NSImageRep(contentsOf: out.appendingPathComponent($0))?.pixelsWide == 1600 }, "\(three.count) files"); check("and then it ends", windows().isEmpty)
    exit(failed ? 1 : 0)
}
app.run()
