import Foundation

/// A `UserDefaults` that keeps its values in memory, for tests, previews and the gallery.
///
/// A `UserDefaults(suiteName:)` saves through macOS's settings service, which makes a file in ~/Library/Preferences for
/// each new name and keeps it: `removePersistentDomain` only empties it. This one never gets there.
///
/// The typed getters and setters and `@AppStorage` all go through the overrides below. A value is stored as a property
/// list, as the real one does, so what comes back is what a relaunched app would read. `register(defaults:)` and the
/// calls about domains are not covered.
public final class MemoryDefaults: UserDefaults, @unchecked Sendable {
    private let lock = NSLock()
    private var values: [String: Any] = [:]

    public init() {
        // The process's own domain, which nothing here reads or writes.
        super.init(suiteName: nil)!
    }

    override public func object(forKey defaultName: String) -> Any? {
        lock.withLock { values[defaultName] }
    }

    override public func set(_ value: Any?, forKey defaultName: String) {
        change(defaultName, to: value.map(Self.saved))
    }

    override public func removeObject(forKey defaultName: String) {
        change(defaultName, to: nil)
    }

    override public func dictionaryRepresentation() -> [String: Any] {
        lock.withLock { values }
    }

    /// Tells observers both ways, as the real one does: `@AppStorage` observes a plain key, but follows a key with a dot
    /// in it (all of Hook's) by the notification. Outside the lock, as they read the new value at once.
    private func change(_ key: String, to value: Any?) {
        willChangeValue(forKey: key)
        lock.withLock { values[key] = value }
        didChangeValue(forKey: key)
        NotificationCenter.default.post(name: UserDefaults.didChangeNotification, object: self)
    }

    private static func saved(_ value: Any) -> Any {
        guard let data = try? PropertyListSerialization.data(fromPropertyList: value, format: .binary, options: 0),
              let copy = try? PropertyListSerialization.propertyList(from: data, format: nil) else {
            preconditionFailure("UserDefaults can't save \(value): it is not a property list")
        }
        return copy
    }
}
