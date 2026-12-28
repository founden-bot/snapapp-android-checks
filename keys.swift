// keys <step> ...: a real keyboard for the app in front. cmd:<letter> | text:<words> | return | esc | wait:<seconds> | shot:<name> | app
import AppKit
import Carbon.HIToolbox
let source = CGEventSource(stateID: .hidSystemState), codes: [Character: Int] = ["s": kVK_ANSI_S, "f": kVK_ANSI_F, "g": kVK_ANSI_G, "e": kVK_ANSI_E, "0": kVK_ANSI_0, "=": kVK_ANSI_Equal, "G": kVK_ANSI_G, "q": kVK_ANSI_Q]
func key(_ code: Int, _ flags: CGEventFlags = []) { for down in [true, false] { let e = CGEvent(keyboardEventSource: source, virtualKey: CGKeyCode(code), keyDown: down); e?.flags = flags; e?.post(tap: .cghidEventTap); Thread.sleep(forTimeInterval: 0.04) } }
for step in CommandLine.arguments.dropFirst() {
    let part = step.split(separator: ":", maxSplits: 1).map(String.init), what = part.count > 1 ? part[1] : ""
    switch part[0] {
    case "cmd": key(codes[what.first!]!, what.first!.isUppercase ? [.maskCommand, .maskShift] : .maskCommand)
    case "text": for c in what { for down in [true, false] { let e = CGEvent(keyboardEventSource: source, virtualKey: 0, keyDown: down); var u = Array(String(c).utf16); e?.flags = []; e?.keyboardSetUnicodeString(stringLength: u.count, unicodeString: &u); e?.post(tap: .cghidEventTap) }; Thread.sleep(forTimeInterval: 0.05) }
    case "return": key(kVK_Return)
    case "esc": key(kVK_Escape)
    case "wait": Thread.sleep(forTimeInterval: Double(what) ?? 1)
    case "shot": let p = Process(); p.executableURL = URL(fileURLWithPath: "/usr/sbin/screencapture"); p.arguments = ["-x", "out/\(what).png"]; try? p.run(); p.waitUntilExit()
    case "app": print("front app:", NSWorkspace.shared.frontmostApplication?.localizedName ?? "none")
    default: print("?", step)
    }
    Thread.sleep(forTimeInterval: 0.25)
}
