// Reads token counts from Claude Code's own logs on this Mac. Nothing here uses the internet.
import Foundation

struct Usage { var new = 0, reread = 0, out = 0; var at = Date.distantPast }

func parseDate(_ s: String) -> Date? {
    let f = ISO8601DateFormatter(); f.formatOptions = [.withInternetDateTime, .withFractionalSeconds]; return f.date(from: s)
}

/// One log file, read bit by bit as it grows.
final class LogFile {
    let url: URL
    private var offset: UInt64 = 0, rest = Data()
    private(set) var messages: [String: Usage] = [:]
    private(set) var lastTyped = Date.distantPast, latest = Date.distantPast, answered = Date.distantPast, model = "", inChat = 0     // inChat: how much the chat holds now
    init(_ u: URL) { url = u }
    private static let usageMark = Data("\"usage\"".utf8), humanMark = Data("\"human\"".utf8)
    private static let sideAgentMark = Data("The user is watching this terminal, so say in a few words".utf8)    // a helper started by a script, not by a person typing

    func update() {
        guard let h = try? FileHandle(forReadingFrom: url) else { return }
        defer { try? h.close() }
        let end = (try? h.seekToEnd()) ?? 0
        if end < offset { offset = 0; rest = Data(); messages = [:] }     // the file was rewritten
        guard end > offset, (try? h.seek(toOffset: offset)) != nil else { return }
        var more = true
        while more { autoreleasepool {                 // a piece at a time, so big logs don't fill up memory
            guard let d = try? h.read(upToCount: 1 << 20), !d.isEmpty else { more = false; return }
            offset += UInt64(d.count)
            var from = rest.count; rest.append(d)       // only look for line ends in the new part
            var start = 0
            while let nl = rest[from...].firstIndex(of: 10) { autoreleasepool { line(rest[start..<nl]) }; start = nl + 1; from = start }
            if start > 0 { rest = Data(rest[start...]) }
        } }
    }

    private func line(_ d: Data) {
        let hasUsage = d.range(of: Self.usageMark) != nil, typed = d.range(of: Self.humanMark) != nil
        guard hasUsage || typed, let j = try? JSONSerialization.jsonObject(with: d) as? [String: Any],
              let at = (j["timestamp"] as? String).flatMap(parseDate) else { return }
        let type = j["type"] as? String
        if type == "user", d.range(of: Self.sideAgentMark) == nil, (j["origin"] as? [String: Any])?["kind"] as? String == "human",
           !((j["entrypoint"] as? String) ?? "").hasPrefix("sdk") { lastTyped = max(lastTyped, at) }
        if type == "assistant", let m = j["message"] as? [String: Any], let u = m["usage"] as? [String: Any], let id = m["id"] as? String {
            func n(_ k: String) -> Int { (u[k] as? NSNumber)?.intValue ?? 0 }
            let out = n("output_tokens")
            let held = n("input_tokens") + n("cache_creation_input_tokens") + n("cache_read_input_tokens")
            latest = max(latest, at)
            if held > 0, at >= answered { answered = at; inChat = held; model = m["model"] as? String ?? "" }
            // One reply is logged in several pieces; the biggest count is the finished one.
            if let old = messages[id], old.out > out { return }
            messages[id] = Usage(new: n("input_tokens") + n("cache_creation_input_tokens") + out, reread: n("cache_read_input_tokens"), out: out, at: at)
        }
    }
}

struct Limit: Equatable { var left: Double, resets: Date, seen: Date }
struct Sum: Equatable { var new = 0, reread = 0, out = 0; static func + (a: Sum, b: Usage) -> Sum { Sum(new: a.new + b.new, reread: a.reread + b.reread, out: a.out + b.out) } }
struct Snapshot: Equatable {
    var perSecond = 0.0, bars = [Int](repeating: 0, count: 16), running = 0        // every chat
    var hasChat = false, chat = Sum(), model = "", inChat = 0, full: Double?           // the chat typed in last
    var today = Sum(), days7 = Sum()
    var five: Limit?, week: Limit?
}

final class Reader {
    let root: URL, statusFile: URL
    private var files: [String: LogFile] = [:], found: [(url: URL, changed: Date)] = [], listed = Date.distantPast
    init(root: URL, statusFile: URL) { self.root = root; self.statusFile = statusFile }

    private func log(_ u: URL) -> LogFile { let f = files[u.path] ?? LogFile(u); files[u.path] = f; f.update(); return f }
    private func look(_ now: Date) {          // new chats and helpers show up within a second too
        guard now.timeIntervalSince(listed) > 0.8 || now < listed else { return }
        listed = now
        let e = FileManager.default.enumerator(at: root, includingPropertiesForKeys: [.contentModificationDateKey])
        found = (e?.allObjects as? [URL] ?? []).filter { $0.pathExtension == "jsonl" }
            .map { ($0, (try? $0.resourceValues(forKeys: [.contentModificationDateKey]))?.contentModificationDate ?? .distantPast) }
    }
    /// Adds up replies since a moment. A reply that appears in two logs counts once.
    private func sum(_ logs: [LogFile], since: Date, _ now: Date) -> [Usage] {
        var seen: [String: Usage] = [:]
        for f in logs where f.latest >= since { for (id, u) in f.messages where u.at >= since && u.at <= now.addingTimeInterval(5) { if let o = seen[id], o.out >= u.out { continue }; seen[id] = u } }
        return Array(seen.values)
    }

    func read(now: Date = Date(), days7: Bool = false) -> Snapshot {
        var s = Snapshot(); look(now)
        let midnight = Calendar.current.startOfDay(for: now), half = now.addingTimeInterval(-12 * 3600)
        let main = found.filter { !$0.url.path.contains("/subagents/") && !$0.url.path.contains("/workflows/") }.sorted { $0.changed > $1.changed }
        var recent = main.filter { $0.changed > half }; if recent.isEmpty { recent = Array(main.prefix(3)) }
        let mainLogs = recent.map { log($0.url) }
        let fresh = found.filter { $0.changed >= min(midnight, now.addingTimeInterval(-1500)) }.map { log($0.url) }

        for u in sum(fresh, since: now.addingTimeInterval(-1200), now) {
            let age = max(0, now.timeIntervalSince(u.at)); if age < 60 { s.perSecond += Double(u.new) / 60 }
            s.bars[15 - min(15, Int(age / 75))] += u.new             // 16 bars of 75 seconds
        }
        s.running = mainLogs.filter { now.timeIntervalSince($0.latest) < 60 }.count
        s.today = sum(fresh, since: midnight, now).reduce(Sum(), +)
        if days7 { let from = now.addingTimeInterval(-7 * 86400); s.days7 = sum(found.filter { $0.changed >= from }.map { log($0.url) }, since: from, now).reduce(Sum(), +) }

        let saved = (try? Data(contentsOf: statusFile)).flatMap { try? JSONSerialization.jsonObject(with: $0) as? [String: Any] } ?? [:]
        func limit(_ k: String) -> Limit? {
            guard let w = saved[k] as? [String: Any], let used = w["used"] as? Double, let r = w["resets"] as? Double, let seen = w["seen"] as? Double else { return nil }
            let resets = Date(timeIntervalSince1970: r)
            return Limit(left: resets <= now ? 100 : min(100, max(0, 100 - used)), resets: resets, seen: Date(timeIntervalSince1970: seen))
        }
        s.five = limit("five_hour"); s.week = limit("seven_day")

        guard let chat = mainLogs.filter({ $0.lastTyped > .distantPast }).max(by: { $0.lastTyped < $1.lastTyped }) else { return s }
        let id = chat.url.deletingPathExtension().lastPathComponent, folder = chat.url.deletingPathExtension().path + "/"
        let helpers = found.filter { $0.url.path.hasPrefix(folder) || $0.url.resolvingSymlinksInPath().path.hasPrefix(folder) }.map { log($0.url) }
        s.hasChat = true; s.chat = sum([chat] + helpers, since: Date(timeIntervalSince1970: 0), now).reduce(Sum(), +)
        s.model = chat.model; s.inChat = chat.inChat
        s.full = ((saved["chats"] as? [String: Any])?[id] as? [String: Any])?["full"] as? Double
        return s
    }
}
