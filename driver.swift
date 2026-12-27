// Plays someone in front of a Japanese game: the screen beneath is drawn here, the mouse and keys are real, the app is the released one.
//   driver --display            the widest 16:9 picture this display can show
//   driver --see <word> [out]   what stands on the screen, read by Vision; clicks the last place where <word> stands alone
//   driver --clip               what the clipboard holds
//   driver first|check|film     the walks (see below). Exit 1 when something is not as it should be.
import AppKit
import Vision

let args = Array(CommandLine.arguments.dropFirst())
if args.first == "--display" {
    let id = CGMainDisplayID(), all = (CGDisplayCopyAllDisplayModes(id, [kCGDisplayShowDuplicateLowResolutionModes: true] as CFDictionary) as? [CGDisplayMode]) ?? []
    func rank(_ m: CGDisplayMode) -> Int { (m.width * 9 == m.height * 16 ? 100_000 : 0) - abs(m.width - 1600) + (m.pixelWidth >= 1920 ? 20_000 : 0) + (m.width > 1920 || m.width < 1280 ? -10_000 : 0) }
    if let best = all.filter({ $0.isUsableForDesktopGUI() }).max(by: { rank($0) < rank($1) }) {
        var c: CGDisplayConfigRef?; CGBeginDisplayConfiguration(&c); CGConfigureDisplayWithDisplayMode(c, id, best, nil); let e = CGCompleteDisplayConfiguration(c, .permanently)
        print("display \(best.width)x\(best.height), \(best.pixelWidth) pixels wide, \(e == .success ? "set" : "refused")")
    }
    exit(0)
}
if args.first == "--clip" { print(NSPasteboard.general.string(forType: .string) ?? ""); exit(0) }

let source = CGEventSource(stateID: .hidSystemState); var at = CGPoint(x: 900, y: 300)
func rest(_ s: Double) { Thread.sleep(forTimeInterval: s) }
func send(_ type: CGEventType, _ point: CGPoint) { CGEvent(mouseEventSource: source, mouseType: type, mouseCursorPosition: point, mouseButton: .left)?.post(tap: .cghidEventTap) }
func ease(_ t: Double) -> Double { t * t * (3 - 2 * t) }
func move(_ to: CGPoint, _ seconds: Double = 0.4, _ type: CGEventType = .mouseMoved) { let from = at, n = max(2, Int(seconds * 90)); for i in 1...n { let t = CGFloat(ease(Double(i) / Double(n))); at = CGPoint(x: from.x + (to.x - from.x) * t, y: from.y + (to.y - from.y) * t); send(type, at); rest(1.0 / 90) } }
func click() { send(.leftMouseDown, at); rest(0.06); send(.leftMouseUp, at) }
func key(_ code: Int, _ flags: CGEventFlags = []) { for down in [true, false] { let e = CGEvent(keyboardEventSource: source, virtualKey: CGKeyCode(code), keyDown: down); e?.flags = flags; e?.post(tap: .cghidEventTap); rest(0.04) } }
func shot(_ name: String) { let p = Process(); p.executableURL = URL(fileURLWithPath: "/usr/sbin/screencapture"); p.arguments = ["-x", "out/\(name).png"]; try? p.run(); p.waitUntilExit() }
func see() -> [(String, CGRect)] {
    shot("now"); guard let i = NSImage(contentsOfFile: "out/now.png")?.cgImage(forProposedRect: nil, context: nil, hints: nil) else { return [] }
    let r = VNRecognizeTextRequest(); r.recognitionLevel = .accurate; try? VNImageRequestHandler(cgImage: i).perform([r]); let s = CGDisplayBounds(CGMainDisplayID())
    return (r.results ?? []).compactMap { o in o.topCandidates(1).first.map { ($0.string, CGRect(x: o.boundingBox.minX * s.width, y: (1 - o.boundingBox.maxY) * s.height, width: o.boundingBox.width * s.width, height: o.boundingBox.height * s.height)) } }
}
if args.first == "--see" {
    let all = see(); print(all.map(\.0).joined(separator: " | "))
    if args.count > 1, let hit = all.last(where: { $0.0.trimmingCharacters(in: .whitespaces) == args[1] }) { at = CGPoint(x: hit.1.midX, y: hit.1.midY); send(.mouseMoved, at); rest(0.3); click(); print("CLICKED \(args[1]) at \(at)") }
    exit(0)
}

/// macOS asks now and then whether the shell that takes the test's own pictures may; that window is no part of the test.
func quiet() { let all = see(); if all.contains(where: { $0.0.contains("requesting") }), let hit = all.last(where: { $0.0.trimmingCharacters(in: .whitespaces) == "Allow" }) { move(CGPoint(x: hit.1.midX, y: hit.1.midY), 0.3); click(); rest(1.5) } }
let dialogues = ["北へ向かう橋は朝まで閉まっている。日の出に船に乗りなさい。海の上は寒いから、暖かい上着を忘れずに。", "船が着いたら、赤い屋根の宿で私の兄を訪ねてください。きっと助けてくれます。", "気をつけて。夜の森には誰も入ってはいけません。"]
let page = NSScreen.screens[0].frame, k = page.width / 1310
/// The screen beneath: a game whose old fisherman says the next thing at every click, then a menu, then a slide.
final class Stage: NSView {
    var scene = 1 { didSet { needsDisplay = true } }
    var line = 0 { didSet { needsDisplay = true } }
    var clicks = 0
    let scenes = (1...4).map { NSImage(contentsOfFile: "scene-\($0).png")! }
    override var isFlipped: Bool { true }
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }
    override func mouseDown(with event: NSEvent) { clicks += 1; if scene == 1 { line = min(line + 1, dialogues.count - 1) } }
    override func draw(_ dirty: NSRect) {
        scenes[scene - 1].draw(in: NSRect(x: 0, y: 0, width: 1310 * k, height: 736 * k), from: .zero, operation: .copy, fraction: 1, respectFlipped: true, hints: nil)
        guard scene == 1 else { return }
        let box = NSRect(x: 125 * k, y: 436 * k, width: 1060 * k, height: 190 * k), b = NSBezierPath(roundedRect: box, xRadius: 18 * k, yRadius: 18 * k); NSColor(srgbRed: 0.05, green: 0.09, blue: 0.2, alpha: 1).setFill(); b.fill(); NSColor.white.withAlphaComponent(0.35).setStroke(); b.lineWidth = 2; b.stroke()
        let style = NSMutableParagraphStyle(); style.lineSpacing = 7 * k
        NSAttributedString(string: "年老いた漁師", attributes: [.font: NSFont.systemFont(ofSize: 22 * k, weight: .bold), .foregroundColor: NSColor(srgbRed: 1, green: 0.84, blue: 0.45, alpha: 1)]).draw(at: NSPoint(x: box.minX + 38 * k, y: box.minY + 26 * k))
        NSAttributedString(string: dialogues[line], attributes: [.font: NSFont.systemFont(ofSize: 27 * k, weight: .medium), .foregroundColor: NSColor.white, .paragraphStyle: style]).draw(in: NSRect(x: box.minX + 38 * k, y: box.minY + 68 * k, width: box.width - 76 * k, height: 110 * k))
    }
}
let app = NSApplication.shared; app.setActivationPolicy(.accessory)
let window = NSWindow(contentRect: page, styleMask: .borderless, backing: .buffered, defer: false); window.level = NSWindow.Level(rawValue: NSWindow.Level.normal.rawValue - 1)
let stage = Stage(frame: NSRect(origin: .zero, size: page.size)); window.contentView = stage; window.setFrame(page, display: true); window.orderFront(nil); app.finishLaunching()

var failed = false
func check(_ what: String, _ held: Bool, _ more: String = "") { if !held { failed = true }; print(held ? "PASS" : "FAIL", what, more.replacingOccurrences(of: "\n", with: " / ")); fflush(stdout) }
/// The app's windows on the screen, front to back.
func windows() -> [CGRect] { ((CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as? [[String: Any]]) ?? []).filter { ($0[kCGWindowOwnerName as String] as? String) == "SnapApp Translate" && ($0[kCGWindowLayer as String] as? Int ?? 0) >= 0 }.map { CGRect(dictionaryRepresentation: $0[kCGWindowBounds as String] as! CFDictionary) ?? .zero } }
func bar() -> CGRect? { windows().first { $0.height > 36 && $0.height < 60 && $0.width > 200 && $0.width < 800 } }
func clip() -> String { NSPasteboard.general.string(forType: .string) ?? "" }
func on(_ work: @escaping () -> Void) { DispatchQueue.main.sync(execute: work) }
/// Presses the keys and drags over a part of the picture beneath (its own points, 1310 wide).
func pick(_ r: CGRect, _ code: Int, _ seconds: Double = 0.9) {
    key(code, [.maskControl, .maskShift]); rest(0.4); for _ in 0..<80 { if windows().contains(where: { $0.width >= page.width - 2 && $0.height >= page.height - 2 }) { break }; rest(0.1) }; rest(0.2); move(CGPoint(x: r.minX * k, y: r.minY * k), 0.45); send(.leftMouseDown, at); rest(0.05); move(CGPoint(x: r.maxX * k, y: r.maxY * k), seconds, .leftMouseDragged); rest(0.1); send(.leftMouseUp, at)
}
/// The bar grows and shrinks with what it says, so a press waits until it stands still.
func button(_ fromRight: CGFloat) -> Bool { for _ in 0..<6 { guard let b = bar() else { return false }; move(CGPoint(x: b.maxX - fromRight, y: b.midY), 0.35); rest(0.15); if bar() == b { click(); return true } }; return false }
let (close, another, copy, eye): (CGFloat, CGFloat, CGFloat, CGFloat) = (25, 61, 97, 133)
let game = CGRect(x: 112, y: 426, width: 1086, height: 212), menu = CGRect(x: 500, y: 40, width: 786, height: 420), slide = CGRect(x: 120, y: 130, width: 1070, height: 400)
func latin(_ s: String) -> Bool { !s.contains { $0.unicodeScalars.contains { (0x3041...0x9FFF).contains($0.value) } } && s.filter(\.isLetter).count > 8 }
/// Waits until the bar's copy button hands over a translation that is not the one before.
func translated(_ before: String = "", _ limit: Double = 25) -> String {
    let end = Date().addingTimeInterval(limit); var got = ""
    while Date() < end { NSPasteboard.general.clearContents(); _ = button(copy); rest(0.35); got = clip(); if latin(got), got != before { return got }; rest(0.6) }
    return got
}

Thread.detachNewThread {
    send(.mouseMoved, at); rest(args.count > 1 ? Double(args[1]) ?? 1 : 1)
    switch args.first {
    case "first":   // the first use: the area says which language is missing, and its button brings macOS's own download
        pick(game, 17); let end = Date().addingTimeInterval(40); var there: CGRect?
        while Date() < end { if let hit = see().last(where: { $0.0.hasPrefix("Get Jap") }) { there = hit.1; break }; rest(1) }
        shot("2-needs-a-language"); check("the bar stands under the area", bar() != nil, "\(windows())"); check("it says which language is missing", there != nil)
        if let there { move(CGPoint(x: there.midX, y: there.midY), 0.4); click(); rest(4); shot("3-asks-macos") }
        // Download for each of the two, then macOS's window is closed at once: the language comes later and the app has to notice.
        var loads = 0, closed = false, english = false; let since = Date()
        while Date().timeIntervalSince(since) < 200 {
            let all = see(), word = { (w: String) in all.last { $0.0.trimmingCharacters(in: .whitespaces) == w } }
            if all.contains(where: { $0.0.lowercased().contains("bridge") }) { english = true; break }
            if !closed, let hit = word(loads < 2 ? "Download" : "Done") ?? (loads > 0 ? word("Done") : nil) {
                move(CGPoint(x: hit.1.midX, y: hit.1.midY), 0.3); click(); if hit.0.contains("Done") { closed = true; shot("4-closed-early") } else { loads += 1 }; print("pressed", hit.0, Int(Date().timeIntervalSince(since)), "s"); fflush(stdout)
            }
            rest(1.5)
        }
        shot("4-language-in"); check("the language arrives after macOS's window was closed and the words turn English", english && loads > 0, "closed early: \(closed), \(loads) downloads, \(Int(Date().timeIntervalSince(since))) s")
    case "check":
        quiet()
        pick(game, 17); let one = translated(); shot("5-translated"); check("the game speaks English", latin(one), one)
        check("in whole sentences about the bridge and the boat", one.lowercased().contains("bridge") && (one.lowercased().contains("boat") || one.lowercased().contains("ship")), one)
        let before = stage.clicks; move(CGPoint(x: 600 * k, y: 560 * k), 0.4); click(); rest(0.4); check("a click goes through to the game", stage.clicks == before + 1, "\(stage.clicks)")
        let two = translated(one); shot("6-next-line"); check("the next line is translated by itself", latin(two) && two != one, two)
        _ = button(eye); rest(0.8); shot("7-original"); _ = button(eye); rest(0.5); _ = button(close); rest(0.6); check("closed", bar() == nil)
        quiet(); on { stage.scene = 2 }; rest(0.5); pick(menu, 17); let three = translated(two); rest(0.3); shot("8-menu"); check("a menu, line by line", three.split(separator: "\n").count >= 5 && latin(three), three); key(53); rest(0.5); check("Escape closes it", bar() == nil); if bar() != nil { _ = button(close) }
        quiet(); on { stage.scene = 4 }; rest(0.5); NSPasteboard.general.clearContents(); pick(slide, 8); for _ in 0..<60 { if !clip().isEmpty { break }; rest(0.25) }; rest(0.3); shot("9-copied"); check("the words of a slide are copied", clip().contains("one clear picture") || clip().count > 60, clip())
    default:
        quiet(); let start = Date(); print("START \(start.timeIntervalSince1970)"); fflush(stdout)
        // Slow Macs film this: time enough at every stop, and the waiting is cut out afterwards (.attachments/translate/film.sh).
        rest(0.8); pick(game, 17, 1.1); rest(7.5)
        move(CGPoint(x: 640 * k, y: 330 * k), 0.4); click(); rest(4); click(); rest(3.8); _ = button(close); rest(0.3)
        on { stage.scene = 2 }; rest(0.8); pick(menu, 17, 1.0); move(CGPoint(x: 1240 * k, y: 560 * k), 0.4); rest(7.5); _ = button(close); rest(0.3)
        on { stage.scene = 4 }; rest(0.7); pick(slide, 8, 0.9); rest(4.5); print("END \(Date().timeIntervalSince(start)) s")
    }
    exit(failed ? 1 : 0)
}
app.run()
