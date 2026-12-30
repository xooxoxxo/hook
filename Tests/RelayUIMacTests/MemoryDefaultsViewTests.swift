import AppKit
import RelayCore
import SwiftUI
import Testing

/// A view's `@AppStorage` follows `MemoryDefaults` as it follows the real settings.
@MainActor @Suite struct MemoryDefaultsViewTests {
    private final class Seen { var values: [Int] = [] }

    private struct Stored: View {
        @AppStorage private var value: Int
        let seen: Seen

        init(key: String, seen: Seen) {
            _value = AppStorage(wrappedValue: 0, key)
            self.seen = seen
        }

        var body: some View {
            seen.values.append(value)
            return Text("\(value)")
        }
    }

    /// SwiftUI follows a key with a dot in another way than one without.
    @Test(arguments: ["plain", "relay.queue.test"]) func aViewFollowsAChange(key: String) {
        let defaults = MemoryDefaults(), seen = Seen()
        let host = NSHostingView(rootView: Stored(key: key, seen: seen).defaultAppStorage(defaults))
        host.frame.size = CGSize(width: 50, height: 20)
        host.layoutSubtreeIfNeeded()
        #expect(seen.values.last == 0)
        defaults.set(3, forKey: key)
        RunLoop.main.run(until: Date().addingTimeInterval(0.05))
        host.layoutSubtreeIfNeeded()
        #expect(seen.values.last == 3)
        defaults.removeObject(forKey: key)
        RunLoop.main.run(until: Date().addingTimeInterval(0.05))
        host.layoutSubtreeIfNeeded()
        #expect(seen.values.last == 0)
    }
}
