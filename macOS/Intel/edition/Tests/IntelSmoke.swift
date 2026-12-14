import AppKit

// This test uses the real Intel resources and a disposable settings directory.
@MainActor final class IntelFixture: MinerApp {
    override var statisticsNetworkingEnabled: Bool { false }
    override var engineResources: URL {
        URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
    }
    var watchdog: Timer?
    var sawHashing = false
    let deadline = Date().addingTimeInterval(100)

    override func applicationDidFinishLaunching(_ note: Notification) {
        precondition(ProcessInfo.processInfo.environment["IDLE_MINER_STATE"] != nil)
        super.applicationDidFinishLaunching(note)
        precondition(!enabled && !engine.running && settings.address.isEmpty)
        precondition(statusItem.button?.title == "₿" && sharedCurrencyRows.count == 4)
        precondition(unifiedMenu != nil && unifiedMenu?.item(withTitle: "Check for Updates…") == nil)
        showSettings()
        precondition(window?.isVisible == true && walletFields.count == 4)
        window?.orderOut(nil)
        showAbout()
        precondition(aboutWindow?.isVisible == true)
        aboutWindow?.orderOut(nil)
        showStatistics()
        precondition(statsWindow?.window.isVisible == true)
        statsWindow?.window.orderOut(nil)
        print("PASS: stopped launch, currency menu, Settings, About, Mining Stats")
        let item = NSMenuItem()
        item.tag = 1
        startBenchmark(item)
        precondition(engine.running && !enabled)
        watchdog = Timer.scheduledTimer(withTimeInterval: 0.4, repeats: true) { [weak self] _ in
            MainActor.assumeIsolated { self?.sampleBenchmark() }
        }
    }

    func sampleBenchmark() {
        if let error = fatalError {
            print("Engine failed:", error)
            exit(1)
        }
        if Date() > deadline {
            print("Offline benchmark timed out")
            stopMining()
            exit(1)
        }
        if !sawHashing, let rate = localStats.currentRate(), rate > 0 {
            precondition(engine.threads == 1 && localStats.accepted == 0 && localStats.offline)
            print("PASS: Intel offline engine measured", rate, "H/s")
            sawHashing = true
            stopMining()
        } else if sawHashing && !engine.running {
            precondition(!enabled && benchmarkDeadline == nil)
            watchdog?.invalidate()
            print("PASS: Stop reaped the engine and ended the benchmark")
            quitApp()
        }
    }
}

@main struct IntelSmoke {
    @MainActor static func main() {
        let application = NSApplication.shared
        let fixture = IntelFixture()
        application.delegate = fixture
        application.setActivationPolicy(.accessory)
        withExtendedLifetime(fixture) { application.run() }
    }
}
