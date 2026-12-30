import Foundation
import Testing
@testable import RelayCore

/// `MemoryDefaults` has to behave as the real thing does, or the tests that use it prove nothing.
@Suite struct MemoryDefaultsTests {
    @Test func everyKindOfValueComesBack() {
        let defaults: UserDefaults = MemoryDefaults()
        defaults.set(true, forKey: "bool")
        defaults.set(7, forKey: "int")
        defaults.set(1.5, forKey: "double")
        defaults.set("text", forKey: "string")
        defaults.set(Data([1, 2]), forKey: "data")
        defaults.set(["a", "b"], forKey: "list")
        defaults.set(["a": 1], forKey: "map")
        defaults.set(Int64(bitPattern: .max), forKey: "seed")
        #expect(defaults.bool(forKey: "bool"))
        #expect(defaults.integer(forKey: "int") == 7)
        #expect(defaults.double(forKey: "double") == 1.5)
        #expect(defaults.string(forKey: "string") == "text")
        #expect(defaults.data(forKey: "data") == Data([1, 2]))
        #expect(defaults.stringArray(forKey: "list") == ["a", "b"])
        #expect(defaults.dictionary(forKey: "map") as? [String: Int] == ["a": 1])
        #expect(defaults.object(forKey: "seed") as? Int64 == -1)
    }

    @Test func aMissingOrRemovedValueReadsAsNone() {
        let defaults: UserDefaults = MemoryDefaults()
        #expect(defaults.object(forKey: "a") == nil)
        #expect(!defaults.bool(forKey: "a"))
        defaults.set(1, forKey: "a")
        defaults.removeObject(forKey: "a")
        #expect(defaults.object(forKey: "a") == nil)
        defaults.set("x", forKey: "b")
        defaults.set(nil as Any?, forKey: "b")
        #expect(defaults.object(forKey: "b") == nil)
    }

    /// The real one saves a copy: a later change to the caller's object isn't in the settings.
    @Test func aValueIsSavedAsACopy() {
        let defaults: UserDefaults = MemoryDefaults()
        let list = NSMutableArray(array: ["a"])
        defaults.set(list, forKey: "list")
        list.add("b")
        #expect(defaults.stringArray(forKey: "list") == ["a"])
    }

    /// The store's clean-up walks all keys, so the process's and the Mac's own must not be among them.
    @Test func allValuesAreItsOwnAndNoOthers() {
        let one: UserDefaults = MemoryDefaults(), other: UserDefaults = MemoryDefaults()
        one.set(1, forKey: "a")
        #expect(one.dictionaryRepresentation().keys.sorted() == ["a"])
        #expect(other.dictionaryRepresentation().isEmpty)
        #expect(other.object(forKey: "a") == nil)
    }

    @Test func nothingReachesTheMacsSettings() {
        let key = "hook.memory-defaults-test"
        MemoryDefaults().set("saved", forKey: key)
        #expect(CFPreferencesCopyAppValue(key as CFString, kCFPreferencesCurrentApplication) == nil)
    }
}
