import AppKit

extension MinerApp {
 func addUpdateItem(to menu:NSMenu) {
  updateMenuItems.add(add(builtInUpdater.menuTitle,#selector(checkForUpdates),to:menu))
 }
 func refreshUpdateMenuTitles() {
  let title=builtInUpdater.menuTitle
  for item in updateMenuItems.allObjects where item.title != title { item.title=title }
 }
 var defersProfileLaunch:Bool {
  updateBlocksMining || UpdateResumeStore(base:baseFolder).defersProfileLaunch(
   bundleURL:Bundle.main.bundleURL,build:Bundle.main.object(forInfoDictionaryKey:"CFBundleVersion") as? String ?? "",
   version:Bundle.main.object(forInfoDictionaryKey:"CFBundleShortVersionString") as? String ?? "",
   capability:UpdateResumeBroker.capability(in:CommandLine.arguments))
 }
 func restoreAfterUpdate(_ plan:UpdateResumePlan) {
  if plan.currencies[settings.coin]==true { startConfiguredCurrency(requested:plan.requested) }
  for coin in Settings.coins where coin != settings.coin && plan.currencies[coin] != nil {
   openCurrencyInstance(coin,startMining:plan.currencies[coin]==true,showStats:false,groupStart:plan.requested)
  }
 }
 @objc func checkForUpdates() { builtInUpdater.checkForUpdates() }
}
