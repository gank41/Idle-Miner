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
        precondition(unifiedMenu != nil && unifiedMenu?.item(withTitle: "Check for Updates…")?.action == #selector(checkForUpdates))
        precondition(builtInUpdater.responds(to: NSSelectorFromString("updater:shouldProceedWithUpdate:updateCheck:error:")))
        precondition(MacUpdateChannel.identifier == "local.jeff.idleminer.intel")
        precondition(MacUpdateChannel.feed == "https://idleminer.app/updates/intel-appcast.xml")
        let url = "https://idleminer.app/downloads/v1.9.6/Idle-Miner-1.9.6-Intel-Monterey-b19.dmg"
        precondition(MacUpdateChannel.accepts(url: URL(string: url), version:"1.9.6",build:"19"))
        for bad in [url.replacingOccurrences(of:"Intel-Monterey-b19",with:"macOS"),url.replacingOccurrences(of:"b19",with:"b20"),url+"?archive=macOS",url.replacingOccurrences(of:"https:",with:"http:"),url.replacingOccurrences(of:"idleminer.app",with:"example.org")] {
            precondition(!MacUpdateChannel.accepts(url:URL(string:bad),version:"1.9.6",build:"19"))
        }
        print("PASS: Intel-only signed update route and Sparkle validation delegate")
        showSettings()
        precondition(automaticUpdateCheck.state == .off && !automaticUpdateFrequency.isEnabled)
        precondition(automaticUpdateFrequency.itemTitles == ["Daily","Weekly"])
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
