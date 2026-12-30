import Foundation
import Testing

/// No test, gallery scene or fixture may save settings on the Mac it runs on.
///
/// Each `UserDefaults(suiteName:)` with a name of its own is a new file in ~/Library/Preferences, and
/// `removePersistentDomain` doesn't delete it, so every run left settings files behind. Use `MemoryDefaults` instead.
@Suite struct SettingsFilesTests {
    private static let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
        .deletingLastPathComponent()

    /// Code that never runs in the app. The app itself uses `.standard` and no suite.
    private static let places = ["Tests", "Sources/RelayGallery", "Sources/RelayUIMac/Fixtures"]
    /// This file names what it looks for.
    private static let allowed = ["Tests/RelayCoreTests/SettingsFilesTests.swift"]

    /// A way to the Mac's settings: a suite, the process's own defaults, or a write past `UserDefaults`.
    private static let savesOnTheMac = try! NSRegularExpression(pattern:
        #"\bsuiteName\s*:|\bUserDefaults\s*(\(\s*\)|\.\s*(standard|init)\b)|\b\w*[dD]efaults\s*:\s*\.(standard|init)\b"#
        + #"|PersistentDomain\b|\bNSUserDefaults\b|\bCFPreferencesSet"#)

    static func offenders(in text: String, file: String) -> [String] {
        let source = text as NSString
        return savesOnTheMac.matches(in: text, range: NSRange(location: 0, length: source.length)).compactMap { match in
            let line = source.lineRange(for: NSRange(location: match.range.location, length: 0))
            let before = source.substring(with: NSRange(location: line.location, length: match.range.location - line.location))
            guard !before.contains("//") else { return nil }  // a comment
            let number = source.substring(to: match.range.location).components(separatedBy: "\n").count
            return "\(file):\(number): \(source.substring(with: line).trimmingCharacters(in: .whitespacesAndNewlines))"
        }
    }

    private static func swiftFiles(_ place: String) -> [String] {
        let files = FileManager.default.enumerator(atPath: root.appending(path: place).path)?.compactMap { $0 as? String }
        return (files ?? []).filter { $0.hasSuffix(".swift") }.map { "\(place)/\($0)" }
    }

    @Test func nothingOutsideTheAppSavesSettingsOnThisMac() throws {
        var found: [String] = []
        for place in Self.places {
            let files = Self.swiftFiles(place)
            #expect(!files.isEmpty, "\(place) has no Swift files: did it move?")
            for file in files where !Self.allowed.contains(file) {
                found += Self.offenders(in: try String(contentsOf: Self.root.appending(path: file), encoding: .utf8), file: file)
            }
        }
        #expect(found.isEmpty, "Use MemoryDefaults() here:\n\(found.joined(separator: "\n"))")
    }

    @Test(arguments: ["let d = UserDefaults(suiteName: name)!", "UserDefaults(\n    suiteName: name)", "let d: UserDefaults = .init(suiteName: \"a\")!",
                      "UserDefaults().set(1, forKey: \"a\")", "let d = UserDefaults.standard", "Store(defaults: .standard)",
                      "d.removePersistentDomain(forName: name)", "CFPreferencesSetAppValue(key, value, app)"])
    func theCheckFinds(_ code: String) {
        #expect(Self.offenders(in: code, file: "A.swift").count == 1)
    }

    @Test(arguments: ["let d = MemoryDefaults()", "Store(defaults: defaults)", "func f(_ d: UserDefaults) {}", "contrast: .standard",
                      "// UserDefaults.standard in the app", "SettingsTabID.defaultsKey"])
    func theCheckLeavesAlone(_ code: String) {
        #expect(Self.offenders(in: code, file: "A.swift").isEmpty)
    }
}
