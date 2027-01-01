import AppKit
import ServiceManagement

@MainActor final class ResumeLogin:LoginItemManaging {
 let status:SMAppService.Status = .enabled
 var launchedAtLogin:Bool { CommandLine.arguments.contains("--login") }
 func setEnabled(_ enabled:Bool)throws {}
 func openSystemSettings() {}
}
@MainActor final class ResumeStartupApp:MinerApp {
 var fixtureEnvironment=Environment()
 var opened=[String:[String]]()
 override var statisticsNetworkingEnabled:Bool { false }
 override func environmentSample()->Environment { fixtureEnvironment }
 override func alert(_ text:String) { Swift.fatalError("Unexpected alert: \(text)") }
 override func applicationDidFinishLaunching(_ notification:Notification) {
  loginManager=ResumeLogin()
  profileLaunchHandler={coin,args in self.opened[coin]=args}
  fixtureEnvironment.memoryPressure=true
  let before=try! Data(contentsOf:settingsURL)
  super.applicationDidFinishLaunching(notification)
  let args=CommandLine.arguments
  precondition(!args.contains("--expect-deferred"),"fresh manual target launch must yield to the broker")
  let lateStop=args.contains("--late-stop")
  if args.contains("--fixture-peer") {
   precondition(settings.coin=="DOGE" && enabled == !lateStop && !engine.running && desiredThreads==0,"delayed peer must honor the latest Stop All")
   precondition(opened.isEmpty && (try! Data(contentsOf:settingsURL))==before)
   print("PASS: real reopened peer with late Stop All = \(lateStop)")
   exit(0)
  }
  let scenario=CommandLine.arguments.contains("--login") ? (settings.startMiningAtLogin ? "login-on":"login-off") : CommandLine.arguments.contains("--manual") ? "manual":"update"
  switch scenario {
  case "update":
   precondition(settings.coin=="ETH" && enabled,"update restores named updater's switched currency intent")
   precondition(Set(opened.keys)==Set(["LTC","DOGE","BTC"]),"all currencies reopen")
   precondition(opened["DOGE"]?.contains(where:{$0.hasPrefix("--start-configured-mining=")})==true,"enabled peer receives a cancellable launch")
   for coin in ["BTC","LTC"] {
    precondition(opened[coin]?.contains(where:{$0.hasPrefix("--start")})==false,"stopped peers remain stopped")
   }
   if args.contains("--exercise-peer") {
    try! JSONEncoder().encode(opened["DOGE"]!).write(to:baseFolder.appendingPathComponent("peer.json"))
    if lateStop { stopAllCurrencies();precondition(!enabled && !engine.running) }
    exit(0)
   }
  case "login-on":
   precondition(settings.coin=="BTC" && enabled,"actual login applies configured login plan")
   precondition(Set(opened.keys)==Set(["LTC","DOGE","ETH"]) && opened.values.allSatisfy{$0.contains("--start-mining")},"login-on starts all configured currencies")
  default: precondition(!enabled && opened.isEmpty,"login-off/manual stays stopped")
  }
  if enabled {
   precondition(!engine.running && desiredThreads==0 && boost==nil && benchmarkDeadline==nil,"resume returns to automatic mode under memory safety guard")
   var samples=[Environment]()
   var active=Environment();active.idleSeconds=0;samples.append(active)
   var hot=Environment();hot.thermal=2;samples.append(hot)
   var battery=Environment();battery.onAC=false;samples.append(battery)
   var asleep=Environment();asleep.sleeping=true;samples.append(asleep)
   for sample in samples {
    fixtureEnvironment=sample;tick()
    precondition(enabled && !engine.running && desiredThreads==0,"ordinary idle, heat, battery and sleep guards remain authoritative")
   }
  }
  precondition(try! Data(contentsOf:settingsURL)==before,"startup preserves saved wallets and preferences")
  let receipt=baseFolder.appendingPathComponent("UpdateResume/receipt.json")
  let shouldRemain=args.contains("--fixture-armed") || args.contains("--login")
  precondition(FileManager.default.fileExists(atPath:receipt.path)==shouldRemain,"only the authenticated update relaunch consumes the handoff")
  let handoff=UpdateResumeStore(base:baseFolder)
  func begin() {
   try! handoff.begin(bundleURL:Bundle.main.bundleURL,sourceBuild:"20",targetBuild:"21",targetVersion:"1.9.8",primaryProfile:profileName,expected:[profileName:getpid()])
  }
  if scenario=="update" {
   // Open the menu before the delayed peer exists and leave it tracking as
   // that peer becomes enabled. The original item must stop the new peer.
   let tracking=unifiedMenu!
   menuWillOpen(tracking)
   let delayedStop=sharedCurrencyRows["LTC"]!.submenu!.item(withTitle:"Stop Mining")!
   do {
    let lease=try! ProfileCoordinator(base:baseFolder,profile:"LTC")
    defer { withExtendedLifetime(lease){} }
    let other=try! SharedMenuStore(base:baseFolder,profile:"LTC")
    try! other.publish(coin:"LTC",level:"inactive",enabled:true,lines:["Waiting for memory"])
    updateStatistics()
    precondition(unifiedMenu===tracking && sharedMenuTracking)
    precondition(NSApp.sendAction(delayedStop.action!,to:delayedStop.target,from:delayedStop))
    precondition(other.commands(coin:"LTC").map(\.action)==["stop"],"a tracked menu must resolve the newly enabled peer")
    let me=other.snapshots().first{$0.profile==profileName}!
    try! other.recordStopAll()
    try! other.send(me,action:"stop")
    let restart=Date().timeIntervalSince1970
    try! other.send(me,action:"startConfigured",now:restart)
    drainSharedMenuCommands()
    precondition(enabled && !engine.running && MiningStops(base:baseFolder).permits(restart,coin:settings.coin),"delivery of a queued stop must not invalidate a later Start All")
   }
   menuDidClose(tracking)
   updateStatistics()
   showAbout()
   let about=aboutWindow!.contentView!.subviews.first as! NSStackView
   let labels=about.arrangedSubviews.compactMap{ ($0 as? NSTextField)?.stringValue }
   precondition(labels.contains("Version 1.9.7 (20)") && labels.contains("© 2026–2027 Jeffry Zander"))
   aboutWindow?.orderOut(nil)
   begin()
   try! handoff.acknowledge(bundleURL:Bundle.main.bundleURL,sourceBuild:"20",profile:profileName,pid:getpid(),coin:settings.coin,enabled:automaticMiningIntent)
   stopSession()
   try! handoff.finalize()
   let approved=try! Data(contentsOf:receipt)
   opened.removeAll()
   let closed=sharedCurrencyRows["LTC"]!.submenu!
   for title in ["Mining Stats…","Settings…"] {
    let command=closed.item(withTitle:title)!
    precondition(NSApp.sendAction(command.action!,to:command.target,from:command))
    precondition(opened.isEmpty && (try! Data(contentsOf:receipt))==approved,"a closed currency must defer without changing the receipt")
   }
   stopAllCurrencies()
   let token=try! handoff.arm()
   let stopped=try! handoff.consume(bundleURL:Bundle.main.bundleURL,build:"21",version:"1.9.8",loginLaunch:false,capability:token)!
   restoreAfterUpdate(stopped)
   precondition(!enabled && !engine.running,"Stop All during download overrides capture")
   startMining();precondition(enabled && !engine.running)
   try! sharedMenuStore!.recordStopAll()
   precondition(!automaticMiningIntent,"a peer's Stop All immediately before approval wins even before its IPC arrives")
   begin();stopAllCurrencies();try! handoff.cancel()
   precondition(!enabled && !FileManager.default.fileExists(atPath:receipt.path),"cancelled update respects Stop All")
   openCurrencyInstance("LTC",startMining:false,showStats:true)
   precondition(opened["LTC"]?.contains("--show-stats")==true,"cancellation re-enables normal Stats launches")
  }
  stopMining();precondition(!automaticMiningIntent,"manually stopped session has no automatic intent")
  begin()
  pendingRestart=true;enabled=false
  precondition(automaticMiningIntent,"currency switch retains automatic intent while old worker exits")
  _=applicationShouldTerminate(NSApp)
  try! handoff.finalize();let token=try! handoff.arm()
  let switchingPlan=try! handoff.consume(bundleURL:Bundle.main.bundleURL,build:"21",version:"1.9.8",loginLaunch:false,capability:token)
  precondition(switchingPlan?.currencies[settings.coin]==true,"termination captures pending switched-currency restart before clearing state")
  print("PASS: real MinerApp \(scenario) startup, currency restoration, stopped peers, login precedence, Automatic safety guards and settings preservation")
  timer?.invalidate();statusItem.isVisible=false;coordinator=nil;exit(0)
 }
}
@main struct UpdateResumeStartupIntegration {
 @MainActor static func main()throws {
  let base=URL(fileURLWithPath:ProcessInfo.processInfo.environment["IDLE_MINER_STATE"]!)
  if CommandLine.arguments.contains("--fixture-prepare") {
  var settings=Settings();settings.coin="BTC";settings.address="1BoatSLRHtKNngkdXEeobR76b53LETtpyT";settings.pauseWhileActive=true
  settings.wallets=["BTC":settings.address,"LTC":"LKKHMBjCU89fyFNgSRprDoD8Jb25N8uWvd","DOGE":"D5ERdEN1gsouFSs7zsq7VYJxyWP6dP28H1","ETH":"0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed"]
  try settings.save(to:base.appendingPathComponent("settings.json"),startMiningAtLoginChange:!CommandLine.arguments.contains("--login-off"))
  if !CommandLine.arguments.contains("--manual") || CommandLine.arguments.contains("--fixture-armed") {
   let store=UpdateResumeStore(base:base)
   try store.begin(bundleURL:Bundle.main.bundleURL,sourceBuild:"18",targetBuild:"20",targetVersion:"1.9.7",primaryProfile:"DOGE",expected:["DOGE":11,"BTC":12,"ETH":13,"default":14])
   for (profile,pid,coin,enabled) in [("DOGE",Int32(11),"ETH",true),("BTC",12,"BTC",false),("ETH",13,"DOGE",true),("default",14,"LTC",false)] {
    try store.acknowledge(bundleURL:Bundle.main.bundleURL,sourceBuild:"18",profile:profile,pid:pid,coin:coin,enabled:enabled)
   }
   try store.finalize();let token=try store.arm();print(token.uuidString)
  }
  return
  }
  let app=NSApplication.shared;let delegate=ResumeStartupApp();app.delegate=delegate;app.setActivationPolicy(.accessory)
  withExtendedLifetime(delegate){app.run()}
 }
}
