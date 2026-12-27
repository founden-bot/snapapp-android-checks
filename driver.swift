// Plays a presenter: shows two slides over the whole screen and works SnapApp Draw with a real mouse and real keys, while the
// screen is filmed. The slides stand in for any app; what is drawn on them is the released app at work.
// driver <seconds before the first move>. Prints what it saw; exit 1 when the app did not answer.
import AppKit
import Carbon.HIToolbox
import SwiftUI

let blue = Color(red: 0, green: 0.459, blue: 0.871), ink = Color(red: 0.08, green: 0.11, blue: 0.18)

struct Chart: View {
    let values = [310, 342, 335, 398, 421, 640], names = ["Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    var body: some View {
        ZStack(alignment: .topLeading) {
            Color.white
            Text("2026").font(.system(size: 84, weight: .bold)).foregroundStyle(ink).offset(x: 275, y: 92)
            ForEach(0..<6, id: \.self) { i in
                let h = CGFloat(values[i]) * 0.95, x = 275 + CGFloat(i) * 240
                RoundedRectangle(cornerRadius: 12).fill(i == 5 ? blue : Color(red: 0.72, green: 0.82, blue: 0.93)).frame(width: 170, height: h).offset(x: x, y: 860 - h)
                Text(verbatim: "\(values[i])").font(.system(size: 42, weight: .semibold)).foregroundStyle(ink.opacity(0.8)).frame(width: 170).offset(x: x, y: 860 - h - 58)
                Text(names[i]).font(.system(size: 34)).foregroundStyle(ink.opacity(0.6)).frame(width: 170).offset(x: x, y: 878)
            }
        }
    }
}

struct Plan: View {
    private func box(_ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat, _ color: Color, _ r: CGFloat = 14) -> some View { RoundedRectangle(cornerRadius: r).fill(color).frame(width: w, height: h).offset(x: x, y: y) }
    var body: some View {
        let wall = ink, soft = Color(red: 0.80, green: 0.87, blue: 0.95), wood = Color(red: 0.90, green: 0.82, blue: 0.71), green = Color(red: 0.72, green: 0.86, blue: 0.75), floor = Color(red: 0.985, green: 0.98, blue: 0.965)
        ZStack(alignment: .topLeading) {
            Color.white
            box(460, 140, 1000, 740, floor, 4)
            // Living room: rug, sofa, table, plant, shelf.
            box(560, 300, 300, 330, Color(red: 0.93, green: 0.95, blue: 0.98)); box(500, 330, 110, 270, soft, 26); box(512, 345, 36, 240, soft.opacity(0.6), 14); box(690, 400, 120, 130, wood, 18)
            Circle().fill(green).frame(width: 84, height: 84).offset(x: 500, y: 180); box(520, 800, 380, 48, wood, 8)
            // Kitchen: counter, hob, sink, round table with chairs.
            box(994, 154, 452, 74, soft, 8); ForEach(0..<4, id: \.self) { i in Circle().stroke(wall.opacity(0.55), lineWidth: 4).frame(width: 22, height: 22).offset(x: 1040 + CGFloat(i % 2) * 34, y: 166 + CGFloat(i / 2) * 30) }
            box(1240, 170, 110, 42, .white, 12); Circle().fill(wood).frame(width: 130, height: 130).offset(x: 1280, y: 330)
            box(1322, 290, 46, 30, soft, 10); box(1322, 470, 46, 30, soft, 10); box(1240, 372, 30, 46, soft, 10)
            // Bedroom: bed, pillows, bedside table.
            box(1210, 600, 236, 240, soft, 18); box(1366, 618, 62, 92, .white, 14); box(1366, 730, 62, 92, .white, 14); box(1386, 545, 60, 44, wood, 8)
            // Walls, doors, windows.
            Path { p in
                p.move(to: CGPoint(x: 460, y: 640)); p.addLine(to: CGPoint(x: 460, y: 140)); p.addLine(to: CGPoint(x: 1460, y: 140)); p.addLine(to: CGPoint(x: 1460, y: 880)); p.addLine(to: CGPoint(x: 460, y: 880)); p.addLine(to: CGPoint(x: 460, y: 770))
                p.move(to: CGPoint(x: 980, y: 140)); p.addLine(to: CGPoint(x: 980, y: 330)); p.move(to: CGPoint(x: 980, y: 450)); p.addLine(to: CGPoint(x: 980, y: 660)); p.move(to: CGPoint(x: 980, y: 780)); p.addLine(to: CGPoint(x: 980, y: 880))
                p.move(to: CGPoint(x: 980, y: 520)); p.addLine(to: CGPoint(x: 1460, y: 520))
            }.stroke(wall, style: StrokeStyle(lineWidth: 16, lineCap: .square, lineJoin: .miter))
            box(600, 133, 230, 14, Color(red: 0.55, green: 0.78, blue: 0.98), 4); box(1130, 133, 200, 14, Color(red: 0.55, green: 0.78, blue: 0.98), 4); box(1453, 620, 14, 180, Color(red: 0.55, green: 0.78, blue: 0.98), 4)
        }
    }
}

final class Slides: ObservableObject { @Published var second = false; var clicks = 0 }
let slides = Slides()
struct Show: View {
    @ObservedObject var s = slides; let scale: CGFloat
    var body: some View { Group { if s.second { Plan() } else { Chart() } }.frame(width: 1920, height: 1080).scaleEffect(scale, anchor: .topLeading) }
}
// A click that comes through the app turns to the next slide, as in a slide show.
final class Window: NSWindow {
    override var canBecomeKey: Bool { true }
    override func sendEvent(_ e: NSEvent) { if e.type == .leftMouseDown { slides.clicks += 1; slides.second = true }; super.sendEvent(e) }
}

if let i = CommandLine.arguments.firstIndex(of: "--slides") {   // only the two slides, as pictures in a folder
    MainActor.assumeIsolated { for (n, v) in [("chart", AnyView(Chart())), ("plan", AnyView(Plan()))] { let r = ImageRenderer(content: v.frame(width: 1920, height: 1080)); if let c = r.cgImage { try? NSBitmapImageRep(cgImage: c).representation(using: .png, properties: [:])?.write(to: URL(fileURLWithPath: CommandLine.arguments[i + 1] + "/\(n).png")) } } }
    exit(0)
}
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
let app = NSApplication.shared; app.setActivationPolicy(.regular)
let frame = NSScreen.screens[0].frame, k = frame.width / 1920
let window = Window(contentRect: frame, styleMask: .borderless, backing: .buffered, defer: false)
window.contentView = NSHostingView(rootView: Show(scale: k).frame(width: frame.width, height: frame.height, alignment: .topLeading).clipped())
window.setFrame(frame, display: true); window.makeKeyAndOrderFront(nil)
app.finishLaunching(); app.activate(ignoringOtherApps: true); app.presentationOptions = [.hideDock, .hideMenuBar]
print("screen \(Int(frame.width))x\(Int(frame.height)) at \(NSScreen.screens[0].backingScaleFactor)x, may post events: \(CGPreflightPostEventAccess())"); fflush(stdout)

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
let both: CGEventFlags = [.maskControl, .maskShift]
/// Windows of the app that are on the screen now: with a drawing open the sheet and the bar, else none.
func sheets() -> Int { ((CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as? [[String: Any]]) ?? []).filter { ($0[kCGWindowOwnerName as String] as? String) == "SnapApp Draw" && (($0[kCGWindowLayer as String] as? Int) ?? 0) > 100 }.count }
var failed = false
func check(_ what: String, _ held: Bool) { if !held { failed = true }; print(held ? "PASS" : "FAIL", what); fflush(stdout) }

Thread.detachNewThread {
    send(.mouseMoved, at); rest(Double(CommandLine.arguments.dropFirst().first ?? "3") ?? 3)
    let start = Date(); print("START \(start.timeIntervalSince1970)"); fflush(stdout)
    move(p(1300, 640), 0.5); check("nothing on the screen before", sheets() == 0)
    key(kVK_ANSI_D, both); rest(0.7); check("Control-Shift-D opens the sheet and the bar", sheets() >= 2)
    key(kVK_ANSI_P); key(kVK_ANSI_1); key(kVK_ANSI_RightBracket); key(kVK_ANSI_RightBracket)
    let round = (0...60).map { i -> CGPoint in let a = Double(i) / 54 * 2 * .pi - 1.9, g = 1 + Double(i) * 0.0012; return p(1560 + CGFloat(cos(a) * 128 * g), 530 + CGFloat(sin(a) * 362 * g)) }
    drag(round, 1.3); rest(0.15); key(kVK_ANSI_A); drag([p(1070, 214), p(1418, 306)], 0.6); rest(0.1)
    key(kVK_ANSI_T); move(p(915, 204), 0.35); click(); rest(0.15); type("+52%"); rest(0.9)
    key(kVK_Escape); rest(0.25)   // ends the writing only
    check("the drawing stays while the text is finished", sheets() >= 2)
    key(kVK_ANSI_X); rest(0.35); key(kVK_ANSI_M); rest(0.25); move(p(1100, 560), 0.3); click(); rest(0.45)
    check("with M the click reaches the slides", slides.clicks == 1)
    key(kVK_ANSI_D, both); rest(0.45); key(kVK_ANSI_N)
    for at in [p(735, 710), p(1130, 330), p(1110, 700)] { move(at, 0.3); click(); rest(0.22) }
    key(kVK_ANSI_A); key(kVK_ANSI_5); drag([p(235, 705), p(452, 705)], 0.55); rest(0.6)
    key(kVK_ANSI_S); drag([p(990, 150), p(1452, 512)], 0.8); rest(1.2)
    key(kVK_ANSI_X); rest(0.2); key(kVK_ANSI_W); rest(0.45)
    key(kVK_ANSI_L); drag([p(560, 250), p(560, 760)], 0.4); drag([p(560, 760), p(1140, 760)], 0.4); drag([p(1140, 760), p(560, 250)], 0.45)
    key(kVK_ANSI_T); key(kVK_ANSI_6); move(p(1230, 440), 0.35); click(); rest(0.1); type("a² + b² = c²"); rest(0.3); key(kVK_Escape); rest(0.1)
    key(kVK_ANSI_H); key(kVK_ANSI_3); drag([p(1222, 440), p(1520, 440)], 0.55); rest(0.9)
    key(kVK_Escape); rest(0.5); check("Esc leaves nothing on the screen", sheets() == 0)
    key(kVK_ANSI_H, both); rest(0.2); move(p(1180, 700), 0.6); click(); rest(0.25); move(p(1230, 420), 0.6); click(); rest(0.25); move(p(720, 470), 0.6); click(); rest(0.35)
    check("Control-Shift-H shows the pointer's sheet", sheets() >= 1)
    key(kVK_ANSI_H, both); rest(0.5); check("and takes it away", sheets() == 0)
    check("no click was lost to the slides or gained", slides.clicks == 4)
    print("END \(Date().timeIntervalSince(start)) s"); fflush(stdout); exit(failed ? 1 : 0)
}
app.run()
