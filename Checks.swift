// Ways to check the app from the terminal. The normal app never uses these.
import SwiftUI
import AppKit
import ServiceManagement

@MainActor func savePicture(_ v: some View, _ out: String, _ scale: CGFloat) {
    let r = ImageRenderer(content: v); r.scale = scale
    if let c = r.cgImage { try? NSBitmapImageRep(cgImage: c).representation(using: .png, properties: [:])?.write(to: URL(fileURLWithPath: out)) }
}
func pretend(_ k: String) -> Snapshot {
    var s = Snapshot(); if k == "empty" { return s }
    let big = k == "big", n = Date(), seen = big ? n.addingTimeInterval(-9000) : n
    s.perSecond = big ? 999_400 : 142; s.running = big ? 12 : 2; s.hasChat = true; s.model = big ? "claude-sonnet-5-6-20261001" : "claude-opus-5-6"; s.inChat = 228_000; s.full = big ? 93 : 34
    s.bars = (0..<16).map { [0, 900, 4000, 12000, 7000, 0, 2500, 9000][($0 * 5) % 8] }
    s.chat = big ? Sum(new: 123_456_789, reread: 98_765_432_100, out: 0) : Sum(new: 1_940_000, reread: 54_200_000, out: 0)
    s.today = big ? Sum(new: 987_654_321, reread: 98_765_432_100, out: 88_000_000) : Sum(new: 6_310_000, reread: 187_000_000, out: 912_000); s.days7 = s.today
    s.five = Limit(left: big ? 9 : 63, resets: n.addingTimeInterval(7000), seen: seen); s.week = Limit(left: big ? 32 : 81, resets: n.addingTimeInterval(300_000), seen: seen); return s
}

@MainActor func runTests(_ a: [String], _ arg: (String) -> String?, _ reader: Reader) -> Bool {
    if a.contains("--print") {
        let t = Date(), s = reader.read(days7: true), t1 = Date(); _ = reader.read(days7: true); let t2 = Date()
        print(String(format: "rate=%.2f", s.perSecond), "running=\(s.running) model=\(modelName(s.model)) inChat=\(s.inChat) full=\(s.full ?? -1) new=\(s.chat.new) reread=\(s.chat.reread) today=\(s.today.new) todayReread=\(s.today.reread) out=\(s.today.out) days7=\(s.days7.new) five=\(s.five?.left ?? -1) week=\(s.week?.left ?? -1) first=\(Int(t1.timeIntervalSince(t) * 1000))ms next=\(Int(t2.timeIntervalSince(t1) * 1000))ms"); return true
    }
    if a.contains("--watch") {
        while readLine() != nil { let s = reader.read(); print("\(Int((s.perSecond * 60).rounded())) \(s.chat.new) \(s.chat.reread) \(s.today.new) \(s.today.reread) \(s.running) \(s.inChat)"); fflush(stdout) }
        return true
    }
    if a.contains("--no-login") { try? SMAppService.mainApp.unregister(); return true }
    if a.contains("--login") { print("opens at login:", SMAppService.mainApp.status == .enabled); return true }
    let font = Bundle.main.url(forResource: "DepartureMono-1.500", withExtension: "otf"); if let font { CTFontManagerRegisterFontsForURL(font as CFURL, .process, nil) }
    let app = NSApplication.shared
    if let out = arg("--icon") { savePicture(IconArt(), out, 1024.0 / 72); return true }
    let suite = "local.token-pop.tests.\(getpid())", tests = UserDefaults(suiteName: suite)!; atexit { let n = "local.token-pop.tests.\(getpid())"; UserDefaults.standard.removePersistentDomain(forName: n) }
    let set = Settings(tests)
    if let t = Theme.all.first(where: { $0.name == arg("--theme") }) { set.c.main = t.main; set.c.back = t.back }
    if let i = arg("--items") { let l = i.split(separator: ",").compactMap { Item(rawValue: String($0)) }; set.c.shown = Set(l); set.c.order = l + Item.allCases.filter { !l.contains($0) } }
    if let z = arg("--size").flatMap(Double.init) { set.c.size = z }
    if a.contains("--plain") { set.c.reread = false; set.c.creature = false }
    if let out = arg("--picture") {
        let m = Model(); m.s = pretend(arg("--case") ?? "busy"); m.steps.frame = Int(arg("--frame") ?? "0") ?? 0; m.hover = a.contains("--hover")
        savePicture(Pop(m: m, set: set, open: {}, close: {}).padding(a.contains("--clear") ? 0 : 12).background(a.contains("--clear") ? Color.clear : Color.gray), out, 2); return true
    }
    if let out = arg("--customize-picture") {
        app.setActivationPolicy(.prohibited)
        let w = NSWindow(contentRect: NSRect(x: -9000, y: 0, width: 440, height: 1300), styleMask: [.borderless], backing: .buffered, defer: false)
        let v = NSHostingView(rootView: Customize(s: set, setLogin: { _ in }, turnOff: {}, tall: 1300)); w.contentView = v; w.orderBack(nil)
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) { v.layoutSubtreeIfNeeded(); if let r = v.bitmapImageRepForCachingDisplay(in: v.bounds) { v.cacheDisplay(in: v.bounds, to: r); try? r.representation(using: .png, properties: [:])?.write(to: URL(fileURLWithPath: out)) }; exit(0) }
        app.run(); return true
    }
    if a.contains("--try-window") {            // opens the real window for a few seconds with test settings, and uses it
        let logs = FileManager.default.temporaryDirectory.appendingPathComponent("token-pop-\(getpid())"); try? FileManager.default.createDirectory(at: logs, withIntermediateDirectories: true)
        func log(_ file: String, _ id: String, _ n: Int) {                       // a made-up reply, as Claude Code would write it
            let f = ISO8601DateFormatter(); f.formatOptions = [.withInternetDateTime, .withFractionalSeconds]; let u = logs.appendingPathComponent(file)
            let t = "{\"type\":\"assistant\",\"timestamp\":\"\(f.string(from: Date()))\",\"message\":{\"id\":\"\(id)\",\"usage\":{\"output_tokens\":\(n)}}}\n"
            if let h = try? FileHandle(forWritingTo: u) { h.seekToEndOfFile(); h.write(Data(t.utf8)); try? h.close() } else { try? Data(t.utf8).write(to: u) }
        }
        log("a.jsonl", "a1", 100)
        let d = App(reader: Reader(root: logs, statusFile: logs.appendingPathComponent("none")), set: set, real: false); app.delegate = d; app.setActivationPolicy(.accessory)
        func ok(_ n: String, _ c: Bool) { print(c ? "ok  " : "FAIL", n); fflush(stdout) }
        func after(_ t: Double, _ f: @escaping @MainActor @Sendable () -> Void) { DispatchQueue.main.asyncAfter(deadline: .now() + t, execute: f) }
        func click(_ dx: Double) { let u = 3 * set.c.size, p = NSPoint(x: d.panel.frame.width - dx * u, y: d.panel.frame.height - 7.5 * u)
            for t in [NSEvent.EventType.leftMouseDown, .leftMouseUp] { d.panel.sendEvent(NSEvent.mouseEvent(with: t, location: p, modifierFlags: [], timestamp: ProcessInfo.processInfo.systemUptime, windowNumber: d.panel.windowNumber, context: nil, eventNumber: 1, clickCount: 1, pressure: 1)!) } }
        after(1.0) {
            let p = d.panel!, v = p.screen!.visibleFrame
            ok("floats above other windows, on every desktop", p.level.rawValue >= NSWindow.Level.statusBar.rawValue && p.collectionBehavior.contains([.canJoinAllSpaces, .fullScreenAuxiliary]) && p.isVisible)
            ok("starts at the top right", abs(p.frame.maxX - v.maxX + 12) < 2 && abs(p.frame.maxY - v.maxY + 12) < 2)
            var all = true
            for z in [1.0, 1.5, 2, 3] { set.c.size = z; for n in 0..<9 { set.c.spot = n; d.place(); let f = p.frame; if abs(f.width - 225 * z) > 1 || f.minX < v.minX - 1 || f.maxX > v.maxX + 1 || (f.height <= v.height && (f.minY < v.minY - 1 || f.maxY > v.maxY + 1)) { all = false } } }
            ok("all 9 spots in all 4 sizes stay on the screen", all)
            set.c.size = 1; set.c.spot = 0; d.place(); let h = p.frame.height; set.c.shown.insert(.graph); d.place()
            ok("adding info makes it taller, keeping its corner", p.frame.height == h + 57 && abs(p.frame.minX - v.minX - 12) < 2 && abs(p.frame.maxY - v.maxY + 12) < 2)
            p.setFrameOrigin(NSPoint(x: v.minX + 300, y: v.minY + 200))
        }
        after(1.5) {
            ok("dragging is remembered", set.c.spot == nil && set.c.place?.x == d.panel.screen!.visibleFrame.minX + 300)
            ok("choices are saved", Settings(tests).c == set.c)
            let p = d.panel!, f = p.frame                                    // drag the corner 113 points to the right
            @MainActor func ev(_ t: NSEvent.EventType, _ x: CGFloat, _ y: CGFloat) -> NSEvent { NSEvent.mouseEvent(with: t, location: NSPoint(x: x, y: y), modifierFlags: [], timestamp: ProcessInfo.processInfo.systemUptime, windowNumber: p.windowNumber, context: nil, eventNumber: 2, clickCount: 1, pressure: 1)! }
            p.postEvent(ev(.leftMouseDragged, f.width + 107, -60), atStart: false); p.postEvent(ev(.leftMouseUp, f.width + 107, -60), atStart: false)
            p.sendEvent(ev(.leftMouseDown, f.width - 6, 6))
            ok("dragging the corner resizes it, top left stays put", set.c.size == 1.5 && abs(p.frame.width - 337.5) < 1.1 && p.frame.minX == f.minX && abs(p.frame.maxY - f.maxY) < 1.1)
            set.c.locked = true; p.postEvent(ev(.leftMouseDragged, 700, -60), atStart: false); p.postEvent(ev(.leftMouseUp, 700, -60), atStart: false); p.sendEvent(ev(.leftMouseDown, p.frame.width - 6, 6))
            ok("locked means no resizing", set.c.size == 1.5); set.c.locked = false
            for i in Item.allCases { set.c.shown = [i]; d.place() }; set.c.shown = []; d.place(); ok("any single item, or none, is fine", p.frame.height > 0 && p.isVisible)
            set.c.shown = [.speed, .five]; d.place()
            click(15.5)
        }
        after(1.6) { ok("counts what is there", d.model.s.today.new == 100); log("a.jsonl", "a2", 20); log("b.jsonl", "b1", 3) }
        after(2.95) { ok("a new reply and a new chat show within 1.35 seconds", d.model.s.today.new == 123) }
        after(2.3) { ok("gear opens Customize", d.window?.isVisible == true); d.window?.performClose(nil) }
        after(3.1) { try? FileManager.default.removeItem(at: logs); ok("Customize closes, Token Pop stays", d.window?.isVisible == false && d.panel.isVisible); print("     pressing X, it should quit"); fflush(stdout); click(7.5); after(1) { ok("X turns it off", false); exit(1) } }
        withExtendedLifetime(d) { app.run() }; return true
    }
    return false
}
