// Token Pop: a small pixel-art window that floats over everything and shows Claude Code token use.
import SwiftUI
import AppKit
import ServiceManagement

func short(_ n: Int) -> String {
    let d = Double(n)
    if n >= 999_500_000 { return String(format: "%.1fB", d / 1e9) }
    if n >= 999_500 { let m = d / 1e6; return String(format: m < 99.95 ? "%.1fM" : "%.0fM", m) }
    if n >= 1000 { let k = d / 1e3; return String(format: k < 9.95 ? "%.1fK" : "%.0fK", k) }
    return "\(n)"
}
/// "claude-opus-5-6" becomes "Opus 5.6".
func modelName(_ s: String) -> String {
    let p = s.replacingOccurrences(of: "claude-", with: "").components(separatedBy: "-").filter { $0.count < 8 || $0.contains(where: \.isLetter) }
    guard let f = p.first else { return "-" }
    let v = p.dropFirst().joined(separator: "."); return f.capitalized + (v.isEmpty ? "" : " " + v)
}

/// All sizes and colors, worked out from the chosen size and two colors.
struct Look {
    let u: CGFloat                       // one block. Everything is drawn on this grid, so all the pixels match.
    let shell, shine, shade, line, screen, slot, text, soft: Color
    let fine, low, out: (Color, Color, Color, Color)       // fill, top edge, bottom edge, words
    init(_ c: Choices) {
        u = 3 * c.size; let m = c.main, k = c.back, dark = k.light < 0.45
        shell = m.color; shine = m.mix(.white, 0.36).color; shade = m.mix(.black, 0.2).color; line = m.mix(.black, 0.58).color
        screen = k.color; slot = k.mix(m, 0.24).color
        let t = dark ? RGB.white.mix(m, 0.07) : RGB.black.mix(m, 0.18); text = t.color; soft = t.mix(dark ? m : k, dark ? 0.36 : 0.26).color
        func set(_ b: RGB) -> (Color, Color, Color, Color) { (b.color, b.mix(.white, 0.5).color, b.mix(.black, 0.24).color, (dark ? b.mix(.white, 0.42) : b.mix(.black, 0.5)).color) }
        fine = set(m.mix(.white, 0.12)); low = set(RGB(0xFFCB4D)); out = set(RGB(0xFF5252))
    }
    func font(_ n: CGFloat = 1) -> Font { .custom("Departure Mono", fixedSize: 11 * n * u / 3) }       // drawn on an 11-point grid
    func block(_ g: GraphicsContext, _ x: Int, _ y: Int, _ w: Int, _ h: Int, _ c: Color) {
        g.fill(Path(CGRect(x: CGFloat(x) * u, y: CGFloat(y) * u, width: CGFloat(w) * u, height: CGFloat(h) * u)), with: .color(c), style: FillStyle(antialiased: false))
    }
    /// A box with stepped round corners.
    func stepped(_ g: GraphicsContext, _ x: Int, _ y: Int, _ w: Int, _ h: Int, _ r: Int, _ c: Color) {
        for row in 0..<h {
            let e = min(row, h - 1 - row), i = e >= r ? 0 : r - Int((Double(r * r) - pow(Double(r) - Double(e) - 0.5, 2)).squareRoot().rounded())
            block(g, x + i, y + row, w - 2 * i, 1, c)
        }
    }
}

/// The case, with a dark screen set into it. Each corner is rounder than the one inside it by the gap between them.
struct Shell: View {
    let l: Look, w: Int, h: Int
    var body: some View {
        Canvas { g, _ in
            l.stepped(g, 0, 0, w, h, 6, l.line); l.stepped(g, 1, 1, w - 2, h - 2, 5, l.shade); l.stepped(g, 1, 1, w - 2, h - 3, 5, l.shine)
            l.stepped(g, 1, 2, w - 2, h - 4, 5, l.shell); l.stepped(g, 2, 2, w - 4, h - 4, 4, l.screen)
        }
    }
}

/// It walks while tokens are being used, and naps when nothing is happening.
struct Critter: View {
    let l: Look, frame: Int, awake: Bool
    static let wide = 16, high = 13
    static func draw(_ g: GraphicsContext, _ l: Look, _ frame: Int, _ awake: Bool, x ox: Int = 0, y oy: Int = 0, floor: Bool = true) {
        let stepping = awake && frame % 2 == 1, y = oy + (stepping ? 0 : 1), feet = oy + 12
        func b(_ x: Int, _ yy: Int, _ w: Int, _ h: Int, _ c: Color) { l.block(g, ox + x, yy, w, h, c) }
        for (n, x) in [4, 6, 9, 11].enumerated() { let lifted = awake && (n + frame) % 2 == 0; b(x, y + 8, 1, feet - (y + 8) - (lifted ? 1 : 0), l.shade) }
        b(3, y, 10, 8, l.shell); b(3, y, 10, 1, l.shine); b(3, y, 1, 6, l.shine); b(12, y + 1, 1, 7, l.shade); b(3, y + 7, 10, 1, l.shade)
        let a = y + (stepping ? 3 : 4), z = y + (stepping ? 5 : 4)
        b(1, a, 2, 2, l.shade); b(1, a, 2, 1, l.shell); b(13, z, 2, 2, l.shade); b(13, z, 2, 1, l.shell)
        if awake && frame % 9 != 7 { b(5, y + 2, 1, 2, l.line); b(10, y + 2, 1, 2, l.line) }       // eyes, with a blink now and then
        else { b(5, y + 3, 2, 1, l.line); b(9, y + 3, 2, 1, l.line) }
        b(4, y + 5, 1, 1, l.fine.1); b(11, y + 5, 1, 1, l.fine.1)                                   // cheeks
        if !awake, frame % 4 > 0 { if frame % 4 == 1 { b(13, oy + 2, 1, 1, l.soft) } else { b(13, oy, 3, 1, l.soft); b(15, oy + 1, 1, 1, l.soft); b(14, oy + 2, 1, 1, l.soft); b(13, oy + 3, 3, 1, l.soft) } }
        if floor { for x in 0..<wide where (x + (awake ? frame : 0)) % 4 != 0 { b(x, feet, 1, 1, l.slot) } }       // the ground slides by
    }
    var body: some View { Canvas { g, _ in Critter.draw(g, l, frame, awake) }.frame(width: CGFloat(Self.wide) * l.u, height: CGFloat(Self.high) * l.u).accessibilityHidden(true) }
}

final class Model: ObservableObject { @Published var s = Snapshot(); @Published var hover = false; var now = Date(); let steps = Steps() }
/// The creature's steps are kept apart, so only the creature is redrawn when it moves.
final class Steps: ObservableObject { @Published var frame = 0 }
struct Walker: View { @ObservedObject var steps: Steps; let l: Look, awake: Bool; var body: some View { Critter(l: l, frame: steps.frame, awake: awake) } }

struct Pop: View {
    @ObservedObject var m: Model
    @ObservedObject var set: Settings
    var open: () -> Void, close: () -> Void
    static let wide = 75, inner = 63
    /// The buttons sit beside the speed. If something else is on top, they get a strip of their own.
    static func strip(_ c: Choices) -> Int { c.items.first == .speed ? 0 : 8 }
    /// Room for the resize grip when the last row has a number at its right end.
    static func foot(_ c: Choices) -> Int { !c.locked && c.items.last.map { rows($0, c) == 5 } == true ? 3 : 0 }
    static func rows(_ i: Item, _ c: Choices) -> Int { [.chat, .today, .days7].contains(i) && !c.reread ? 5 : i.tall }
    static func tall(_ c: Choices) -> Int { let n = c.items; return 12 + strip(c) + foot(c) + n.reduce(0) { $0 + rows($1, c) } + 3 * max(0, n.count - 1) + (n.isEmpty ? 1 : 0) }
    static func size(_ c: Choices) -> CGSize { CGSize(width: Double(wide) * 3 * c.size, height: Double(tall(c)) * 3 * c.size) }

    var body: some View {
        let c = set.c, l = Look(c), h = Self.tall(c)
        VStack(alignment: .leading, spacing: 3 * l.u) {
            ForEach(c.items) { i in row(i, l).frame(width: CGFloat(Self.inner) * l.u, height: CGFloat(Self.rows(i, c)) * l.u, alignment: .topLeading).help(i.hint).accessibilityElement(children: .combine) }
        }
        .font(l.font())
        .padding(.leading, 6 * l.u).padding(.top, CGFloat(6 + Self.strip(c)) * l.u)
        .frame(width: CGFloat(Self.wide) * l.u, height: CGFloat(h) * l.u, alignment: .topLeading)
        .background(Shell(l: l, w: Self.wide, h: h))
        .overlay(alignment: .topTrailing) {
            HStack(spacing: l.u) { key(l, "Customize", [(3, 1), (3, 5), (1, 3), (5, 3), (2, 2), (4, 2), (2, 4), (4, 4), (3, 2), (2, 3), (4, 3), (3, 4)], open); key(l, "Turn off Token Pop", [(2, 2), (4, 2), (3, 3), (2, 4), (4, 4), (1, 1), (5, 1), (1, 5), (5, 5)], close) }
                .padding(.top, 4 * l.u).padding(.trailing, 4 * l.u)
        }
        .overlay(alignment: .topLeading) {                                    // the grip for resizing
            if !c.locked { Canvas { g, _ in for (x, y) in [(4, 7), (5, 6), (6, 5), (7, 4), (6, 7), (7, 6)] { l.block(g, Self.wide - 12 + x, h - 12 + y, 1, 1, m.hover ? l.shine : l.soft.opacity(0.6)) } }.allowsHitTesting(false) }
        }
        .opacity(c.solid)
    }

    private func key(_ l: Look, _ name: String, _ dots: [(Int, Int)], _ act: @escaping () -> Void) -> some View {
        Button(action: act) {
            Canvas { g, _ in
                if m.hover { l.stepped(g, 0, 0, 7, 7, 1, l.shell); l.block(g, 1, 0, 5, 1, l.shine); l.block(g, 1, 6, 5, 1, l.shade) }
                for (x, y) in dots { l.block(g, x, y, 1, 1, m.hover ? l.line : l.soft.opacity(0.6)) }
            }.frame(width: 7 * l.u, height: 7 * l.u).contentShape(Rectangle())
        }.buttonStyle(.plain).help(name).accessibilityLabel(name)
    }

    @ViewBuilder private func row(_ i: Item, _ l: Look) -> some View {
        switch i {
        case .speed:
            HStack(alignment: .top, spacing: 4 * l.u) {
                if set.c.creature { Walker(steps: m.steps, l: l, awake: m.s.perSecond > 0) }
                VStack(alignment: .leading, spacing: 0) {
                    Text(m.s.perSecond > 0 && m.s.perSecond < 1 ? "<1" : short(Int(m.s.perSecond.rounded()))).font(l.font(3)).foregroundStyle(l.text).frame(height: 9 * l.u)
                    Text("tokens a second").foregroundStyle(l.soft).frame(height: 5 * l.u)
                }
            }
        case .graph:
            let top = max(1, m.s.bars.max() ?? 1)
            VStack(alignment: .leading, spacing: 0) {
                line(l, "Last 20 min", short(m.s.bars.reduce(0, +)), l.text)
                Canvas { g, _ in
                    for (n, v) in m.s.bars.enumerated() {
                        let x = n * 4, h = v == 0 ? 0 : max(1, Int((Double(v) / Double(top) * 9).rounded()))
                        l.block(g, x, 10, 3, 1, l.slot)
                        if h > 0 { l.block(g, x, 10 - h, 3, h, l.fine.0); l.block(g, x, 10 - h, 3, 1, l.fine.1); l.block(g, x, 9, 3, 1, h > 1 ? l.fine.2 : l.fine.0) }
                    }
                }.frame(width: CGFloat(Self.inner) * l.u, height: 11 * l.u)
            }
        case .chat: total(l, "This chat", m.s.chat, m.s.hasChat ? nil : "No chat yet")
        case .today: total(l, "Today, all chats", m.s.today, nil)
        case .days7: total(l, "Last 7 days", m.s.days7, nil)
        case .model: line(l, "Model", modelName(m.s.model), l.text)
        case .written: line(l, "Written today", short(m.s.today.out), l.text)
        case .running: line(l, "Working now", "\(m.s.running) chat\(m.s.running == 1 ? "" : "s")", l.text)
        case .full:
            let f = m.s.full ?? 0, k = f < 60 ? l.fine : f < 85 ? l.low : l.out
            gauge(l, "Chat fullness", m.s.full.map { "\(Int($0.rounded()))% full" }, f, k, m.s.hasChat ? "Holds \(short(m.s.inChat)) now" : "No chat yet")
        case .five: limit(l, "5-hour limit", m.s.five, false)
        case .week: limit(l, "Weekly limit", m.s.week, true)
        }
    }
    private func line(_ l: Look, _ a: String, _ b: String, _ c: Color) -> some View {
        HStack(spacing: 0) { Text(a).foregroundStyle(l.text); Spacer(minLength: 0); Text(b).foregroundStyle(c) }.lineLimit(1).frame(height: 5 * l.u)
    }
    private func total(_ l: Look, _ name: String, _ t: Sum, _ none: String?) -> some View {
        VStack(alignment: .leading, spacing: 0) {
            line(l, name, none == nil ? short(t.new) : "-", l.text)
            if set.c.reread { Text(none ?? "plus \(short(t.reread)) re-read").foregroundStyle(l.soft).frame(height: 5 * l.u) }
        }
    }
    private func time(_ d: Date, _ t: String) -> String { let f = DateFormatter(); f.setLocalizedDateFormatFromTemplate(t); return f.string(from: d).replacingOccurrences(of: "\u{202F}", with: " ") }
    private func limit(_ l: Look, _ name: String, _ v: Limit?, _ week: Bool) -> some View {
        let left = v?.left ?? 0, note: String
        if let v { note = v.resets <= m.now ? "Full again" : m.now.timeIntervalSince(v.seen) > 900 ? "Last checked \(time(v.seen, "j:mm"))" : "Resets \(time(v.resets, week ? "EEE j:mm" : "j:mm"))" } else { note = "Not known yet" }
        return gauge(l, name, v.map { _ in "\(Int(left.rounded(.down)))% left" }, left, left > 40 ? l.fine : left > 15 ? l.low : l.out, note)
    }
    /// 16 cells, each 3 blocks wide with a gap of 1.
    private func gauge(_ l: Look, _ name: String, _ value: String?, _ percent: Double, _ k: (Color, Color, Color, Color), _ note: String) -> some View {
        VStack(alignment: .leading, spacing: 0) {
            line(l, name, value ?? "-", value == nil ? l.soft : k.3)
            Canvas { g, _ in
                let full = percent > 0 ? max(1, Int((min(100, percent) / 100 * 48).rounded())) : 0
                for n in 0..<48 { let x = n + n / 3; l.block(g, x, 1, 1, 4, l.slot); if n < full { l.block(g, x, 1, 1, 1, k.1); l.block(g, x, 2, 1, 2, k.0); l.block(g, x, 4, 1, 1, k.2) } }
            }.frame(width: CGFloat(Self.inner) * l.u, height: 6 * l.u)
            Text(note).foregroundStyle(l.soft).lineLimit(1).frame(height: 5 * l.u)
        }
    }
}

/// The picture for the app's icon.
struct IconArt: View { var body: some View { let l = Look(Choices()); Canvas { g, _ in l.stepped(g, 1, 1, 22, 22, 5, l.shell); l.stepped(g, 2, 2, 20, 20, 4, l.screen); Critter.draw(g, l, 0, true, x: 4, y: 5, floor: false) }.frame(width: 72, height: 72) } }

final class FloatPanel: NSPanel {
    var canDrag: () -> Bool = { true }, isCorner: (NSPoint) -> Bool = { _ in false }, resize: (CGFloat) -> Void = { _ in }, menuMaker: () -> NSMenu = { NSMenu() }, isKey: (NSPoint) -> Bool = { _ in false }
    override var canBecomeKey: Bool { false }
    override func sendEvent(_ e: NSEvent) {
        switch e.type {
        case .leftMouseDown where isCorner(e.locationInWindow) && canDrag():
            let extra = frame.width - e.locationInWindow.x                   // keeps the corner under the pointer
            while let n = nextEvent(matching: [.leftMouseDragged, .leftMouseUp]), n.type != .leftMouseUp { resize(n.locationInWindow.x + extra) }
        case .leftMouseDown where !isKey(e.locationInWindow): if canDrag() { performDrag(with: e) }
        case .rightMouseDown: if let v = contentView { NSMenu.popUpContextMenu(menuMaker(), with: e, for: v) }
        default: super.sendEvent(e)
        }
    }
}
final class Host<V: View>: NSHostingView<V> {
    var hover: (Bool) -> Void = { _ in }
    private var area: NSTrackingArea?
    override func acceptsFirstMouse(for e: NSEvent?) -> Bool { true }
    override func updateTrackingAreas() { super.updateTrackingAreas(); if let area { removeTrackingArea(area) }; area = NSTrackingArea(rect: .zero, options: [.mouseEnteredAndExited, .activeAlways, .inVisibleRect], owner: self); addTrackingArea(area!) }
    override func mouseEntered(with e: NSEvent) { super.mouseEntered(with: e); if e.trackingArea === area { hover(true) } }
    override func mouseExited(with e: NSEvent) { super.mouseExited(with: e); if e.trackingArea === area { hover(false) } }
}

final class App: NSObject, NSApplicationDelegate, NSWindowDelegate {
    let model = Model(), queue = DispatchQueue(label: "reader", qos: .utility), reader: Reader, set: Settings, real: Bool
    var panel: FloatPanel!, window: NSWindow?, timers: [Timer] = [], busy = false, asked = Date.distantPast, asking: Process?, beat = 0, placing = false
    init(reader: Reader, set: Settings, real: Bool) { self.reader = reader; self.set = set; self.real = real }

    func applicationDidFinishLaunching(_ n: Notification) {
        let host = Host(rootView: Pop(m: model, set: set, open: { [weak self] in self?.customize() }, close: { [weak self] in self?.turnOff() }))
        host.sizingOptions = []; host.hover = { [model] in model.hover = $0 }
        panel = FloatPanel(contentRect: NSRect(origin: .zero, size: Pop.size(set.c)), styleMask: [.borderless, .nonactivatingPanel], backing: .buffered, defer: false)
        panel.title = "Token Pop"; panel.contentView = host; panel.isOpaque = false; panel.backgroundColor = .clear; panel.hasShadow = true
        panel.level = .statusBar; panel.hidesOnDeactivate = false; panel.allowsToolTipsWhenApplicationIsInactive = true
        panel.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary, .stationary, .ignoresCycle]
        panel.canDrag = { [set] in !set.c.locked }; panel.menuMaker = { [weak self] in self?.menu() ?? NSMenu() }
        panel.isKey = { [weak self] p in guard let self else { return false }; let u = 3 * self.set.c.size, s = self.panel.frame.size; return p.x > s.width - 19 * u && p.x < s.width - 4 * u && p.y < s.height - 4 * u && p.y > s.height - 11 * u }
        panel.isCorner = { [weak self] p in guard let self else { return false }; let u = 9 * 3 * self.set.c.size; return p.x > self.panel.frame.width - u && p.y < u }
        panel.resize = { [weak self] w in                                    // the top left corner stays put
            guard let self else { return }; var c = self.set.c; let f = self.panel.frame
            c.size = Choices.snap(w / (Double(Pop.wide) * 3)); if c.size == self.set.c.size { return }
            c.spot = nil; c.place = CGPoint(x: f.minX, y: f.maxY); self.set.c = c; self.place()
        }
        place(); set.changed = { [weak self] in DispatchQueue.main.async { self?.place() } }
        let center = NotificationCenter.default
        center.addObserver(forName: NSWindow.didMoveNotification, object: panel, queue: .main) { [weak self] _ in
            guard let self, !self.placing else { return }; var c = self.set.c; c.spot = nil; c.place = CGPoint(x: self.panel.frame.minX, y: self.panel.frame.maxY); self.set.c = c }
        center.addObserver(forName: NSApplication.didChangeScreenParametersNotification, object: nil, queue: .main) { [weak self] _ in self?.place() }
        panel.orderFrontRegardless()
        if real { try? SMAppService.mainApp.register() }                      // comes back after a restart
        set.login = SMAppService.mainApp.status == .enabled
        every(1) { [weak self] in self?.tick(); self?.checkLimits() }
        every(0.33) { [weak self] in                                          // still if the Mac is set to reduce motion
            guard let self, self.set.c.creature, !NSWorkspace.shared.accessibilityDisplayShouldReduceMotion else { return }
            self.beat += 1; if self.model.s.perSecond > 0 || self.beat % 4 == 0 { self.model.steps.frame += 1 } }
        tick(); NSApp.mainMenu = mainMenu()
    }
    private func every(_ t: Double, _ f: @escaping () -> Void) { let x = Timer(timeInterval: t, repeats: true) { _ in f() }; x.tolerance = t * 0.15; RunLoop.main.add(x, forMode: .common); timers.append(x) }
    private func tick() {
        if busy { return }; busy = true; let want = set.c.shown.contains(.days7)
        queue.async { [self] in let s = reader.read(days7: want); DispatchQueue.main.async { 
            let now = Date(), minute = Int(now.timeIntervalSince1970 / 60) != Int(self.model.now.timeIntervalSince1970 / 60)
            if s != self.model.s || minute { self.model.now = now; self.model.s = s }           // redraw only when something changed
            self.busy = false
         } }
    }
    /// Asks Claude Code for its own /usage report: once a minute while tokens are being used, every 5 minutes otherwise.
    private func checkLimits() {
        let busy = model.s.perSecond > 0, now = Date(), over = [model.s.five, model.s.week].contains { $0.map { $0.resets > asked && $0.resets < now } ?? false }
        guard real, asking == nil, !set.c.shown.isDisjoint(with: [.five, .week]), now.timeIntervalSince(asked) > (busy ? 60 : 300) || over || now < asked,
              let script = Bundle.main.path(forResource: "limits", ofType: "py"), let claude = Self.claude() else { return }
        asked = now; let p = Process(); p.executableURL = URL(fileURLWithPath: "/usr/bin/python3"); p.arguments = [script, "--check", claude]
        p.standardOutput = FileHandle.nullDevice; p.standardError = FileHandle.nullDevice; p.qualityOfService = .utility
        p.terminationHandler = { [weak self] _ in DispatchQueue.main.async { self?.asking = nil } }
        if (try? p.run()) != nil { asking = p }
    }
    static func claude() -> String? {
        let home = NSHomeDirectory()
        return [UserDefaults.standard.string(forKey: "claude") ?? "", home + "/.local/bin/claude", "/opt/homebrew/bin/claude", "/usr/local/bin/claude", home + "/.claude/local/claude", home + "/.npm-global/bin/claude"].first { !$0.isEmpty && FileManager.default.isExecutableFile(atPath: $0) }
    }
    /// Sizes the window and puts it in its spot, always fully on a screen.
    func place() {
        placing = true; defer { placing = false }
        let c = set.c, s = Pop.size(c), gap = 12.0
        var screen = panel.isVisible ? panel.screen : nil
        if let p = c.place { screen = NSScreen.screens.first { $0.frame.insetBy(dx: -1, dy: -1).contains(p) } ?? screen }
        guard let v = (screen ?? NSScreen.main)?.visibleFrame else { return }
        var o: CGPoint
        if let n = c.spot {
            let across: CGFloat = (v.width - s.width - 2 * gap) / 2, down: CGFloat = (v.height - s.height - 2 * gap) / 2
            o = CGPoint(x: v.minX + gap + across * CGFloat(n % 3), y: v.maxY - gap - s.height - down * CGFloat(n / 3))
        }
        else { let p = c.place ?? CGPoint(x: v.maxX, y: v.maxY); o = CGPoint(x: p.x, y: p.y - s.height) }
        o.x = max(v.minX, min(o.x, v.maxX - s.width)); o.y = min(v.maxY - s.height, max(o.y, v.minY))
        panel.setFrame(NSRect(x: o.x.rounded(), y: o.y.rounded(), width: s.width, height: s.height), display: true); panel.invalidateShadow()
    }
    @objc func customize() {
        if window == nil {
            let w = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 440, height: 640), styleMask: [.titled, .closable, .miniaturizable], backing: .buffered, defer: false)
            w.title = "Customize Token Pop"; w.isReleasedWhenClosed = false; w.delegate = self; w.center()
            w.contentView = NSHostingView(rootView: Customize(s: set, setLogin: { [weak self] in self?.login($0) }, turnOff: { [weak self] in self?.turnOff() })); window = w
        }
        set.login = SMAppService.mainApp.status == .enabled
        NSApp.setActivationPolicy(.regular); NSApp.activate(ignoringOtherApps: true); window?.makeKeyAndOrderFront(nil)
    }
    func windowWillClose(_ n: Notification) { NSColorPanel.shared.close(); NSApp.setActivationPolicy(.accessory) }
    func applicationShouldHandleReopen(_ a: NSApplication, hasVisibleWindows: Bool) -> Bool { customize(); return false }
    private func login(_ on: Bool) { if real { on ? try? SMAppService.mainApp.register() : try? SMAppService.mainApp.unregister() }; set.login = SMAppService.mainApp.status == .enabled }
    @objc func turnOff() { if real { try? SMAppService.mainApp.unregister() }; NSApp.terminate(nil) }
    private func menu() -> NSMenu {
        let m = NSMenu(); m.addItem(withTitle: "Customize…", action: #selector(customize), keyEquivalent: "").target = self
        m.addItem(.separator()); m.addItem(withTitle: "Turn off Token Pop", action: #selector(turnOff), keyEquivalent: "").target = self; return m
    }
    private func mainMenu() -> NSMenu {
        let bar = NSMenu(), a = NSMenu(), i = NSMenuItem()
        a.addItem(withTitle: "Customize…", action: #selector(customize), keyEquivalent: ",").target = self
        a.addItem(withTitle: "Close Window", action: #selector(NSWindow.performClose(_:)), keyEquivalent: "w")
        a.addItem(.separator()); a.addItem(withTitle: "Turn off Token Pop", action: #selector(turnOff), keyEquivalent: "q").target = self
        i.submenu = a; bar.addItem(i); return bar
    }
}

@main struct Main {
    @MainActor static func main() {
        let a = CommandLine.arguments, home = FileManager.default.homeDirectoryForCurrentUser
        func arg(_ k: String) -> String? { a.firstIndex(of: k).flatMap { $0 + 1 < a.count ? a[$0 + 1] : nil } }
        let reader = Reader(root: arg("--root").map { URL(fileURLWithPath: $0) } ?? (UserDefaults.standard.string(forKey: "claudeFolder").map { URL(fileURLWithPath: $0) } ?? home.appendingPathComponent(".claude")).appendingPathComponent("projects"),
                            statusFile: arg("--status").map { URL(fileURLWithPath: $0) } ?? home.appendingPathComponent("Library/Application Support/Token Pop/limits.json"))
        if runTests(a, arg, reader) { return }
        let d = App(reader: reader, set: Settings(.standard), real: true), app = NSApplication.shared
        app.delegate = d; app.setActivationPolicy(.accessory); withExtendedLifetime(d) { app.run() }
    }
}
