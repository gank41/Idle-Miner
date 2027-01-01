import AppKit
import Sparkle

// Exercise MinerApp itself, including the default BuiltInUpdater and the real
// profile launch path. The fixture contains no engine or supervisor binaries.
@MainActor final class IntelSparkleFixture: MinerApp {
    private let mode = Bundle.main.object(forInfoDictionaryKey: "FixtureMode") as! String
    private let build = Bundle.main.object(forInfoDictionaryKey: "CFBundleVersion") as! String
    private var checking = false
    private var approved = false
    private var observedDownload = false
    private var poller: Timer?

    override var statisticsNetworkingEnabled: Bool { false }
    override func environmentSample() -> Environment {
        var sample = Environment()
        sample.onAC = false
        return sample
    }

    private func report(_ name: String, _ details: [String: Any] = [:]) {
        var row = details
        row["event"] = name
        row["pid"] = getpid()
        row["build"] = build
        row["path"] = Bundle.main.bundleURL.path
        let url = baseFolder.appendingPathComponent("\(name)-\(getpid()).json")
        try! JSONSerialization.data(withJSONObject: row).write(to: url, options: .atomic)
    }

    private func fail(_ reason: String) -> Never {
        report("error", ["reason": reason])
        exit(1)
    }
    override func alert(_ text: String) { fail(text) }

    override func applicationDidFinishLaunching(_ note: Notification) {
        precondition(baseFolder.path == Bundle.main.object(forInfoDictionaryKey: "FixtureState") as! String)
        let stopDuringRelaunch = build == "20" && mode == "stop-on-reopen"
        let marker = baseFolder.appendingPathComponent("primary-stopped")
        if stopDuringRelaunch && profileName != "default" {
            // Hold both new peers before startup, after the primary has
            // already decided to resume ETH and queued the launch.
            let deadline = ProcessInfo.processInfo.systemUptime + 10
            while !FileManager.default.fileExists(atPath: marker.path) {
                guard ProcessInfo.processInfo.systemUptime < deadline else { fail("Missing primary stop") }
                Thread.sleep(forTimeInterval: 0.02)
            }
        }
        super.applicationDidFinishLaunching(note)
        if stopDuringRelaunch && profileName == "default" {
            guard enabled else { fail("The primary did not resume before Stop All") }
            select("Stop All Mining", from: unifiedMenu)
            guard !enabled else { fail("Stop All did not stop the primary") }
            try! Data().write(to: marker)
        }
        guard !engine.running, desiredThreads == 0, fatalError == nil else { fail("Unexpected engine state") }
        report("startup", ["coin": settings.coin, "enabled": enabled,
                           "resume": UpdateResumeBroker.capability(in: CommandLine.arguments) != nil,
                           "sparkle": Bundle(for: SPUUpdater.self).bundleURL.path])
        if build == "19", profileName == "default" {
            poller = Timer.scheduledTimer(withTimeInterval: 0.1, repeats: true) { [weak self] _ in
                MainActor.assumeIsolated { self?.poll() }
            }
        }
    }

    private func select(_ title: String, from menu: NSMenu?) {
        guard let menu, let item = menu.item(withTitle: title), item.isEnabled else { fail("Missing command \(title)") }
        menu.performActionForItem(at: menu.index(of: item))
    }

    private func views(_ root: NSView) -> [NSView] { [root] + root.subviews.flatMap(views) }

    private func poll() {
        if !checking {
            let peers = sharedMenuStore?.snapshots() ?? []
            guard mode == "wrong-edition" || (peers.contains { $0.coin == "ETH" && $0.enabled } &&
                                             peers.contains { $0.coin == "DOGE" && !$0.enabled }) else { return }
            checking = true
            select("Check for Updates…", from: unifiedMenu)
            return
        }
        guard let window = NSApp.windows.first(where: { $0.title == "Idle Miner Update" && $0.isVisible }),
              let driver = window.delegate as? UpdateUserDriver, let content = window.contentView else { return }
        let all = views(content)
        switch driver.state.phase {
        case .available where !approved:
            guard mode != "wrong-edition" else { fail("Apple silicon package offered on Intel") }
            guard let button = all.compactMap({ $0 as? NSButton }).first(where: {
                $0.accessibilityIdentifier() == "update-install-now" && !$0.isHidden && $0.isEnabled
            }), button.title == "Download and Install Now" else { fail("Install control unavailable") }
            approved = true
            report("approved", ["installed": driver.state.installedVersion, "latest": driver.state.latestVersion ?? ""])
            button.performClick(nil)
        case .downloading where !observedDownload:
            guard FileManager.default.fileExists(atPath: baseFolder.appendingPathComponent("downloading").path) else { return }
            observedDownload = true
            let receipt = baseFolder.appendingPathComponent("UpdateResume/receipt.json")
            guard let before = try? Data(contentsOf: receipt), !enabled else { fail("Expected pending resume") }
            // Catch a launch before it can race the installer. Reopening peers
            // in the newly installed app always uses the real NSWorkspace.
            profileLaunchHandler = { [weak self] coin, _ in self?.fail("Unexpected launch of \(coin)") }
            for title in ["Mining Stats…", "Settings…"] {
                select(title, from: sharedCurrencyRows["LTC"]?.submenu)
                guard (try? Data(contentsOf: receipt)) == before else { fail("\(title) changed the handoff") }
            }
            if mode == "stop-all" { select("Stop All Mining", from: unifiedMenu) }
            report("continue", ["stopAll": mode == "stop-all"])
        case .finished:
            let status = all.compactMap { $0 as? NSTextField }.first { $0.accessibilityIdentifier() == "update-status" }
            let message = status?.stringValue ?? ""
            guard mode == "wrong-edition", message.contains("could not be verified for this Mac edition"),
                  enabled, !approved else { fail(message) }
            poller?.invalidate()
            report("rejected")
            all.compactMap { $0 as? NSButton }.first { $0.title == "Close" }?.performClick(nil)
        default: break
        }
    }
}

@main struct IntelSparkleMain {
    @MainActor static func main() {
        // LaunchServices does not retain custom environment variables on
        // Sparkle relaunch or on the restored peer launches.
        let state = Bundle.main.object(forInfoDictionaryKey: "FixtureState") as! String
        precondition(setenv("IDLE_MINER_STATE", state, 1) == 0)
        let app = NSApplication.shared
        let delegate = IntelSparkleFixture()
        app.delegate = delegate
        app.setActivationPolicy(.accessory)
        withExtendedLifetime(delegate) { app.run() }
    }
}
