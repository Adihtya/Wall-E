//
//  WallE.swift — native macOS shell for wall-e (Step 29)
//  Menu-bar app that talks to the wall-e daemon via localhost HTTP.
//  Build: swiftc WallE.swift -framework Cocoa -framework ApplicationServices -o WallE
//

import Cocoa
import ApplicationServices

/// Sends an HTTP request to the wall-e daemon and returns the response string.
func wallERequest(path: String, body: [String: Any]? = nil) -> String {
    guard let url = URL(string: "http://127.0.0.1:8765\(path)") else { return "bad url" }
    var request = URLRequest(url: url)
    request.httpMethod = body == nil ? "GET" : "POST"
    request.setValue("application/json", forHTTPHeaderField: "Content-Type")
    if let body = body {
        request.httpBody = try? JSONSerialization.data(withJSONObject: body)
    }
    let sem = DispatchSemaphore(value: 0)
    var result = ""
    URLSession.shared.dataTask(with: request) { data, _, _ in
        if let data = data, let str = String(data: data, encoding: .utf8) {
            result = str
        }
        sem.signal()
    }.resume()
    sem.wait()
    return result
}

/// Click at screen coordinates via CoreGraphics.
func clickAt(x: Int, y: Int) {
    let loc = CGPoint(x: CGFloat(x), y: CGFloat(y))
    CGWarpMouseCursorPosition(loc)
    let down = CGEvent(mouseEventSource: nil, mouseType: .leftMouseDown, mouseCursorPosition: loc, mouseButton: .left)
    down?.post(tap: .cghidEventTap)
    let up = CGEvent(mouseEventSource: nil, mouseType: .leftMouseUp, mouseCursorPosition: loc, mouseButton: .left)
    up?.post(tap: .cghidEventTap)
}

/// Type a string via CoreGraphics keyboard events.
func typeText(_ text: String) {
    let src = CGEventSource(stateID: .combinedSessionState)
    for char in text {
        if let key = keyCodeForChar(char) {
            let down = CGEvent(keyboardEventSource: src, virtualKey: key, keyDown: true)
            let up = CGEvent(keyboardEventSource: src, virtualKey: key, keyDown: false)
            down?.post(tap: .cghidEventTap)
            up?.post(tap: .cghidEventTap)
        }
    }
}

func keyCodeForChar(_ c: Character) -> CGKeyCode? {
    switch c {
    case "a": return 0
    case "b": return 11
    case "c": return 8
    case "d": return 2
    case "e": return 14
    case "f": return 3
    case "g": return 5
    case "h": return 4
    case "i": return 34
    case "j": return 38
    case "k": return 40
    case "l": return 37
    case "m": return 46
    case "n": return 45
    case "o": return 31
    case "p": return 35
    case "q": return 12
    case "r": return 15
    case "s": return 1
    case "t": return 17
    case "u": return 32
    case "v": return 9
    case "w": return 13
    case "x": return 7
    case "y": return 16
    case "z": return 6
    case " ": return 49
    case "\n": return 36
    default: return nil
    }
}

class AppDelegate: NSObject, NSApplicationDelegate {
    var statusItem: NSStatusItem!

    func applicationDidFinishLaunching(_ notification: Notification) {
        statusItem = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        if let button = statusItem.button {
            button.title = "🤖 wall-e"
        }
        let menu = NSMenu()
        menu.addItem(NSMenuItem(title: "Status", action: #selector(showStatus), keyEquivalent: "s"))
        menu.addItem(NSMenuItem.separator())
        menu.addItem(NSMenuItem(title: "Quit", action: #selector(quit), keyEquivalent: "q"))
        statusItem.menu = menu
        print("wall-e shell running. Menu bar icon installed.")
    }

    @objc func showStatus() {
        let resp = wallERequest(path: "/status")
        let alert = NSAlert()
        alert.messageText = "wall-e status"
        alert.informativeText = resp
        alert.runModal()
    }

    @objc func quit() {
        NSApp.terminate(nil)
    }
}

let delegate = AppDelegate()
let app = NSApplication.shared
app.delegate = delegate
app.setActivationPolicy(.accessory)
app.activate(ignoringOtherApps: true)
NSApp.run()
