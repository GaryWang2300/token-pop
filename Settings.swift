// What can be customized, and the window for doing it.
import SwiftUI
import AppKit
import ServiceManagement

enum Item: String, Codable, CaseIterable, Identifiable {
    case speed, graph, chat, full, model, today, written, days7, running, five, week
    var id: String { rawValue }
    var title: String {
        switch self {
        case .speed: "Tokens a second"; case .graph: "Last 20 minutes graph"; case .chat: "This chat"; case .full: "How full this chat is"
        case .model: "Model in use"; case .today: "Today, all chats"; case .written: "Written by Claude today"; case .days7: "Last 7 days"
        case .running: "Chats working now"; case .five: "5-hour limit"; case .week: "Weekly limit"
        }
    }
    var hint: String {
        switch self {
        case .speed: "New tokens from every chat, averaged over the last minute. It jumps when Claude finishes a step."
        case .graph: "New tokens from every chat over the last 20 minutes. The newest are on the right."
        case .chat: "The chat you typed in last, with its helpers. Claude re-reads the chat at every step, and those tokens count for much less."
        case .full: "How much of its memory this chat has used. Long chats cost more at every step. Only terminal chats show a percentage."
        case .model: "The model that answered last in this chat."
        case .today: "Every Claude Code chat on this Mac since midnight, helpers and background chats too. It starts again at 00:00."
        case .written: "Only what Claude wrote and thought since midnight, not what it read."
        case .days7: "Every Claude Code chat on this Mac in the last 7 days."
        case .running: "Chats that finished a step in the last minute."
        case .five: "What is left of your plan's 5-hour limit, from Claude Code's own /usage report. That report shows what is used, so 11% used there is 89% left here."
        case .week: "What is left of your plan's weekly limit, from Claude Code's own /usage report. It covers your whole plan, not just this Mac."
        }
    }
    /// Height in blocks.
    var tall: Int { switch self { case .speed: 14; case .graph, .five, .week, .full: 16; case .chat, .today, .days7: 10; case .model, .written, .running: 5 } }
}

struct RGB: Codable, Equatable {
    var r, g, b: Double
    init(_ r: Double, _ g: Double, _ b: Double) { (self.r, self.g, self.b) = (r, g, b) }
    init(_ h: UInt32) { self.init(Double(h >> 16 & 255) / 255, Double(h >> 8 & 255) / 255, Double(h & 255) / 255) }
    init(_ c: Color) { let n = NSColor(c).usingColorSpace(.sRGB) ?? .orange; self.init(n.redComponent, n.greenComponent, n.blueComponent) }
    var color: Color { Color(.sRGB, red: r, green: g, blue: b) }
    func mix(_ o: RGB, _ t: Double) -> RGB { RGB(r + (o.r - r) * t, g + (o.g - g) * t, b + (o.b - b) * t) }
    var light: Double { 0.2126 * r + 0.7152 * g + 0.0722 * b }
    static let white = RGB(0xFFFFFF), black = RGB(0x000000)
}

struct Theme: Identifiable { let name: String, main: RGB, back: RGB; var id: String { name }
    static let all = [Theme(name: "Claude", main: RGB(0xD97757), back: .black), Theme(name: "Mint", main: RGB(0x3FBF8F), back: RGB(0x06140F)), Theme(name: "Ocean", main: RGB(0x4A90E8), back: RGB(0x071226)),
        Theme(name: "Grape", main: RGB(0x9B72E0), back: RGB(0x130A22)), Theme(name: "Candy", main: RGB(0xEE6FA6), back: RGB(0x220A17)), Theme(name: "Paper", main: RGB(0xD97757), back: RGB(0xFAF3EC))] }

struct Choices: Codable, Equatable {
    var order = Item.allCases, shown: Set<Item> = [.speed, .chat, .today, .five, .week]
    var size = 1.0, main = Theme.all[0].main, back = Theme.all[0].back, solid = 1.0
    var creature = true, reread = true, locked = false
    var spot: Int? = 2                     // 0...8, rows from the top left; nil means dragged somewhere
    var place: CGPoint?
    var items: [Item] { order.filter(shown.contains) }
    /// Sizes go up in sixths, so every block is a whole number of screen pixels.
    static func snap(_ s: Double) -> Double { (min(4, max(2.0 / 3, s)) * 6).rounded() / 6 }
}

final class Settings: ObservableObject {
    private let store: UserDefaults
    @Published var c: Choices { didSet { if c != oldValue { if let d = try? JSONEncoder().encode(c) { store.set(d, forKey: "choices") }; changed?() } } }
    @Published var login = false
    var changed: (() -> Void)?
    init(_ s: UserDefaults) {
        store = s; c = s.data(forKey: "choices").flatMap { try? JSONDecoder().decode(Choices.self, from: $0) } ?? Choices()
        for i in Item.allCases where !c.order.contains(i) { c.order.append(i) }        // info added in a later version
    }
}

struct Customize: View {
    @ObservedObject var s: Settings
    var setLogin: (Bool) -> Void, turnOff: () -> Void, tall: CGFloat = 640
    private func move(_ i: Item, _ by: Int) { guard let a = s.c.order.firstIndex(of: i), s.c.order.indices.contains(a + by) else { return }; s.c.order.swapAt(a, a + by) }
    private static let spots = ["Top left", "Top middle", "Top right", "Middle left", "Center", "Middle right", "Bottom left", "Bottom middle", "Bottom right"]

    var body: some View {
        Form {
            Section {
                ForEach(s.c.order) { i in
                    HStack(spacing: 10) {
                        Toggle(isOn: Binding(get: { s.c.shown.contains(i) }, set: { if $0 { s.c.shown.insert(i) } else { s.c.shown.remove(i) } })) { Text(i.title) }.toggleStyle(.checkbox)
                        Spacer()
                        Button { move(i, -1) } label: { Image(systemName: "chevron.up").frame(width: 20, height: 16) }.disabled(i == s.c.order.first).accessibilityLabel("Move \(i.title) up")
                        Button { move(i, 1) } label: { Image(systemName: "chevron.down").frame(width: 20, height: 16) }.disabled(i == s.c.order.last).accessibilityLabel("Move \(i.title) down")
                    }.help(i.hint)
                }
                Toggle("Show re-read tokens under the totals", isOn: $s.c.reread)
            } header: { Text("Info") } footer: { Text("Tick what you want. The arrows change the order.").foregroundStyle(.secondary) }

            Section {
                LabeledContent("Size") {
                    Slider(value: Binding(get: { s.c.size }, set: { s.c.size = Choices.snap($0) }), in: (2.0 / 3)...4).accessibilityLabel("Size")
                    Text("\(Int((s.c.size * 100).rounded()))%").monospacedDigit().frame(width: 44, alignment: .trailing)
                }
            } header: { Text("Size") } footer: { Text("You can also drag its bottom right corner.").foregroundStyle(.secondary) }

            Section("Color") {
                HStack(spacing: 8) {
                    ForEach(Theme.all) { t in
                        let on = s.c.main == t.main && s.c.back == t.back
                        Button { s.c.main = t.main; s.c.back = t.back } label: {
                            VStack(spacing: 5) {
                                RoundedRectangle(cornerRadius: 8).fill(t.back.color).overlay(RoundedRectangle(cornerRadius: 8).strokeBorder(t.main.color, lineWidth: 4)).frame(height: 34)
                                Text(t.name).font(.caption).fontWeight(on ? .bold : .regular)
                            }.frame(maxWidth: .infinity).contentShape(Rectangle())
                        }.buttonStyle(.plain).accessibilityAddTraits(on ? .isSelected : [])
                    }
                }
                ColorPicker("Main color", selection: Binding(get: { s.c.main.color }, set: { s.c.main = RGB($0) }), supportsOpacity: false)
                ColorPicker("Background", selection: Binding(get: { s.c.back.color }, set: { s.c.back = RGB($0) }), supportsOpacity: false)
                LabeledContent("See-through") { Slider(value: Binding(get: { 1 - s.c.solid }, set: { s.c.solid = 1 - $0 }), in: 0...0.7) }
                Toggle("Show the little creature", isOn: $s.c.creature)
            }

            Section {
                LabeledContent("Put it at") {
                    Grid(horizontalSpacing: 4, verticalSpacing: 4) {
                        ForEach(0..<3) { y in GridRow { ForEach(0..<3) { x in
                            let n = y * 3 + x
                            Button { s.c.spot = n; s.c.place = nil } label: { RoundedRectangle(cornerRadius: 3).fill(s.c.spot == n ? s.c.main.color : Color.secondary.opacity(0.3)).frame(width: 34, height: 22).contentShape(Rectangle()) }
                                .buttonStyle(.plain).help(Self.spots[n]).accessibilityLabel(Self.spots[n]).accessibilityAddTraits(s.c.spot == n ? .isSelected : [])
                        } } }
                    }
                }
                Toggle("Lock its place and size", isOn: $s.c.locked)
            } header: { Text("Position") } footer: { Text("You can also drag it anywhere.").foregroundStyle(.secondary) }

            Section {
                Toggle("Open when I log in", isOn: Binding(get: { s.login }, set: setLogin))
                HStack { Button("Reset everything") { s.c = Choices() }; Spacer(); Button("Turn off Token Pop", role: .destructive, action: turnOff) }
            }
        }
        .formStyle(.grouped).frame(width: 440, height: tall)
    }
}
