# Install and use Idle Miner

Idle Miner uses spare CPU time to run the RandomX mining algorithm. unMineable handles the pool work and conversion into your chosen payout currency: Bitcoin (BTC), Litecoin (LTC), Dogecoin (DOGE), or Ethereum (ETH). Choosing BTC does not turn your CPU into a Bitcoin ASIC miner; it chooses how the provider accounts for and pays your rewards.

A public **Receive address** tells the provider where to send a payout. Idle Miner never needs a wallet login, password, recovery phrase, or private key. Mining uses electricity and produces heat; earnings are variable and may be lower than your costs.

## Download

Get the current packages from the [Idle Miner website](https://idleminer.app/#downloads). Choose the correct edition of **1.9.7 (build 20)**.

| Computer | Download |
| --- | --- |
| Apple silicon Mac, macOS 14 Sonoma or later | [Idle-Miner-1.9.7-macOS.dmg](https://idleminer.app/downloads/v1.9.7/Idle-Miner-1.9.7-macOS.dmg) |
| Intel Mac, macOS 12 Monterey or later | [Idle-Miner-1.9.7-Intel-Monterey-b20.dmg](https://idleminer.app/downloads/v1.9.7/Idle-Miner-1.9.7-Intel-Monterey-b20.dmg) |
| Supported 64-bit ARM or x86 Linux desktop | [Idle-Miner-1.9.7-Linux.tar.gz](https://idleminer.app/downloads/v1.9.7/Idle-Miner-1.9.7-Linux.tar.gz) |

The Linux download is a source installer that builds the engine on your computer. It needs Python/PySide6, Qt 6, KDE Frameworks 6 development packages, and compiler dependencies from your distribution repositories. Fedora, Fedora Asahi, and recent Ubuntu/Debian-family systems are supported by the installer; older releases may lack the required packages. Native Asahi operation has not been verified. See the [release notes](docs/releases/v1.9.7.md) for testing details.

## Install on a Mac

Open the Apple menu and choose [About This Mac](https://support.apple.com/en-us/116943). If you see **Chip**, download the Apple silicon DMG. If you see **Processor** with an Intel name, download the Intel DMG.

1. If you’re replacing an earlier copy, choose **Quit Idle Miner** from the ₿ menu first.
2. Open the downloaded DMG and drag **Idle Miner** to **Applications**.
3. Eject the disk image, then open **Idle Miner** from Applications.
4. Look for **₿** in the menu bar. The Dock icon is off by default. Click **₿ → Settings** to add your public Receive address.

On first launch, mining stays off until you choose **Start Mining** in a currency’s submenu or **Start All Mining** in the main menu. To test without a wallet on a fresh install, choose **₿ → Litecoin (LTC) → Offline Benchmark → 1 thread**. You can watch the hashrate in **Mining Stats**. The benchmark stops after 70 seconds and earns nothing.

If macOS displays a warning, review [Apple’s guidance](https://support.apple.com/en-us/102445) before continuing. If it says the app is damaged or will harm your computer, stop and investigate.

## Install on Linux

1. If updating, stop mining and quit **all** Idle Miner windows/profiles.
2. Extract `Idle-Miner-1.9.7-Linux.tar.gz`.
3. Open Terminal in the extracted `Idle-Miner-1.9.7-Linux` folder.
4. Run:

   ```sh
   bash install.sh
   ```

5. Allow several minutes for the build, then open **Idle Miner** from your application launcher.

Run the installer as your normal desktop user. It requests `sudo` only to install missing system dependencies; do not run the whole installer with `sudo`. Internet access is needed for those packages. The pinned XMRig source is included and checked before building. If your package manager is busy updating the OS, let that update finish and retry. Existing settings are preserved during reinstall.

## Set up a payout address

1. In a compatible wallet or exchange account, open **Receive** for the currency you want.
2. Copy that currency's public address on its **native network**. Check that the destination supports receiving that currency and any deposit requirements.
3. Open Idle Miner **Settings** and paste the address into its matching BTC, LTC, DOGE, or ETH field. Leave currencies you do not plan to use blank.
4. Choose the currency for this instance and save. Check the saved address against your wallet's Receive screen.
5. Select **Start Mining**.

Saving Settings stops this instance's mining session. Start it again when you are ready. See [Privacy](PRIVACY.md) before saving an address: reporting sends your public address to unMineable, and mining sends it in the pool login. The Mac reports automatically while open; Linux offers a reporting checkbox.

## Ethereum payouts

Ethereum uses [proof of stake rather than mining](https://ethereum.org/developers/docs/consensus-mechanisms/pow/mining/). Idle Miner uses CPU RandomX work; [unMineable converts credited rewards into ETH](https://unmineable.com/coins/ETH). Selecting ETH does not directly mine Ethereum.

Use a native ETH Receive address: `0x` followed by 40 hexadecimal characters (20 bytes). All-lowercase and all-uppercase hex addresses are accepted; mixed-case addresses must have a valid EIP-55 checksum. ENS names, payment URIs, and token contract addresses are not Receive-address substitutes. Validation checks address format, not ownership or deposit eligibility.

unMineable lists Ethereum as its default ETH payout network. Before mining, open **Pool Payouts** and confirm that the provider's selected network and your wallet or exchange's ETH Receive network match. The same `0x` format is used on multiple networks, so Idle Miner cannot infer a network from the address. Provider network choices are managed outside the app. Check current thresholds, fees, and deposit requirements there; do not choose a network solely for a lower threshold.

## Daily controls

| Control | What happens |
| --- | --- |
| **Start All Mining / Stop All Mining** | Start every currency with a valid saved receive address, or stop all currency instances from the main menu. The apps share the CPU limit and apply the usual idle and safety rules. |
| **Start Mining** | Enables automatic mining: lighter CPU use while you are active, more after five minutes idle. Settings can pause completely while active. |
| **Stop** | Ends the session and cancels a timed Boost. |
| **Boost** | Temporarily uses the shared configured CPU limit for 15/30 minutes or 1/6/12/24 hours, then returns to automatic mode. Safety checks still apply. |
| **End Boost** | Returns to automatic mode before the timer expires. |
| **Offline Benchmark** (Mac) or **Offline Test** (Linux) | Runs a short local test without connecting to a mining pool or earning rewards. |

Battery, heat, memory pressure, sustained CPU load, and system sleep can pause or reduce work. Idle Miner does not change sleep settings or keep the computer awake. Display sleep is different from system sleep: mining can continue while the display is off if the system remains awake. In a VM, guest activity and available sensors may not reflect the host; use modest CPU/RAM allocations and stop if responsiveness suffers.

The status color describes operation: **green** means confirmed work, **gray** means stopped, paused, or starting, and **red** means an engine, connection, or reporting issue. A working Offline Test is labeled as earning nothing. Green does not promise a payout or profit.

## Switch or run multiple currencies

Use **Switch Currency** to choose another saved address in the same instance. The old engine stops before the new one starts. If the session was running, automatic mining may resume for the new currency. A missing address opens Settings and leaves mining stopped.

Use **Open Another Currency** for a separate instance. It opens **stopped**: check its wallet and start it explicitly. Each instance has its own Stats, engine configuration, and logs. Only one engine may mine a given currency at a time.

All instances for the same OS user **share the total configured CPU/thread limit**. Opening a second currency does not double that limit. Capacity becomes available to other instances after an engine has actually stopped. Each engine needs its own RandomX dataset of roughly 2 GB; Linux checks for at least 3 GB of free memory before starting an engine. Additional currencies need additional memory.

## Read Mining Stats

| Item | Meaning |
| --- | --- |
| **Hashrate and graph** | Locally observed computing speed and recent session history. Gaps can reflect pauses, startup, or unavailable readings. |
| **Accepted shares** | Work accepted by the pool during this local session. They are not payments or a guarantee that all computation earned a reward. |
| **Pool balance** | The provider's reported unpaid balance for this currency/address. It can include other devices and earlier sessions. |
| **Worker status** | Provider-reported activity; where available it can include multiple workers using the address, and can lag local work. |
| **Coin price** | A Coinbase USD spot quote, not a profit calculation. Electricity costs are not deducted. |
| **Session began / elapsed** | Start date/time and elapsed session time, including automatic pauses. Elapsed time freezes on Stop; the next Start begins a new session. |
| **Hashing time** | Sampled time with fresh positive work, excluding startup and long sleep gaps. It is not a precise measure of total CPU work. |
| **App uptime** | Time this app instance has remained open. |

Pool reporting and prices may be delayed or unavailable. A failed query is not proof of a zero balance. Use **Pool Payouts** to inspect the provider's dashboard and current threshold, fees, payout settings, and any reported issue.

The provider sends a payout only when its current rules and configured payout settings allow it. Idle Miner does not transfer funds or change those settings. Check your wallet or exchange separately to confirm a deposit; pool credit or a payout status is not the same as a confirmed wallet receipt. There is no fixed earnings or payout-time promise.

Mining Stats can be resized by dragging an edge or corner. Small displays retain scrolling. On Mac, reopening Stats during the same app session preserves your chosen size.

## Visibility and login

On Mac, Settings lets you show a Dock icon, a menu bar icon, or both. The menu bar is the default. Currency instances share one ₿ menu bar icon. Click it to see the colored currency rows, then hover over a currency to see its summary and controls. Choose Mining Stats in that submenu for its full window. Keep at least one visibility option enabled.

On Linux, these options control the main window/taskbar and tray presence. Currency instances share one tray icon with controls for each currency. A desktop without a usable tray keeps the main window accessible. Closing hides the window only when a usable visible tray remains; otherwise it quits and stops mining. GNOME tray support depends on the desktop setup.

**Intel Mac.** On Monterey, open **System Preferences → Users & Groups**, select your account and open **Login Items**. Click **+** and add **Idle Miner** from Applications. The app opens with mining stopped.

On **Apple silicon and Linux**, **Start at Login** alone opens the default instance stopped. Directly beneath it, **Start at Login and Start Mining configured currencies** is a separate opt-in checkbox, off by default. When both are enabled, an actual login launch opens a profile and starts automatic mining for each valid saved BTC, LTC, DOGE, and ETH address. Currencies without a saved address are skipped. Invalid or unreadable settings require attention before automatic startup. It does not create wallets or copy an address into another currency.

All started profiles share your configured CPU limit and retain the usual safety checks. Each active engine can require its own roughly 2 GB dataset, so enabling several currencies increases memory, electricity, and heat use after login. Manual app openings remain stopped. Turning off **Start at Login** clears and disables the mining checkbox. You can still select **Start Mining** explicitly whenever ready.

## Check for updates

**Updating from 1.9.6?** To keep everything stopped, choose **Stop All Mining** before you begin the download. On Mac, wait for installation to finish before opening another currency. If an older Dock-only copy has no update command, first enable the menu bar icon in Settings.

**Intel Mac build 18 only.** Install build 20 manually once to get the built-in updater. Download the latest [Intel Mac DMG](https://idleminer.app/#intel), quit Idle Miner and repeat the [Mac installation steps](#install-on-a-mac). Your settings and saved wallets remain in your user account. Start mining again when you’re ready.

**Intel build 19 or later, Apple silicon and Linux.** Choose **Check for Updates…** from the app menu. Checks are manual unless you enable **Automatically check for updates** in Settings. Choose **Daily** or **Weekly**; this works while Idle Miner is open. macOS may ask permission for notifications after you opt in. Notifications follow your system settings; the menu also indicates an available update. Checking never pauses mining or downloads an installer. The update window shows your installed version, the latest version, and release notes inside the app. Choose **Close** to keep using your current version, or **Download and Install Now** to install the offered update. Neither checks nor downloads send wallet addresses, balances, logs, or settings.

Starting in 1.9.7, you can also check for updates from the Idle Miner app menu or by right-clicking the Dock icon. Each Mac edition tracks available releases and check times separately. Wait until the update finishes to open a closed currency’s Stats or Settings.

Each Mac edition uses Sparkle to verify a separate signed feed for its processor. The Intel edition accepts only Intel downloads. Choosing **Download and Install Now** authorizes interruption: before downloading, the updater stops matching currency instances and waits for their mining engines, keeping those engines stopped throughout the update. It verifies the downloaded disk image before extraction, replaces that actual app location, and restores the previous currency states after relaunch. Choosing **Close** before installation leaves mining unchanged; canceling after choosing installation leaves mining stopped. If the app location needs administrator access, macOS may show Sparkle's standard authorization prompt. Canceling authorization leaves your installed copy in place. You do not need to move an existing copy to Applications to update it.

Linux verifies the signed manifest and archive, then builds and checks the replacement in a staging directory before stopping your current instances. Installation replaces the existing application directory and keeps your existing launcher. A failed replacement restores the previous directory. The updater never runs a hidden sudo command; if dependencies or directory permissions prevent the update, it explains the problem and leaves the existing copy available. Resolve missing distribution dependencies through your normal package manager, or use the manual installer steps above. After a successful update, previously enabled currencies resume under the normal automatic and safety settings; manually stopped currencies stay stopped.

Saved wallets and settings remain in your user account. Optional daily/weekly checks only discover available updates. Downloads and installation always require **Download and Install Now**; they never run unattended. Update signatures authenticate publisher-provided bytes; they are separate from Apple's Developer ID and notarization checks.

**Updating from 1.8 or earlier:** install the current release once using the manual Mac or Linux steps above. Those older versions can offer a download but cannot perform this built-in installation. Subsequent compatible updates can use **Download and Install Now**. Manual packages remain available from [idleminer.app](https://idleminer.app/#downloads).

## Keep or remove your settings

Updates preserve the settings stored outside the app:

- macOS: `~/Library/Application Support/Idle Miner/settings.json`.
- Linux: `~/.config/idle-miner/settings.json`.

Quit every instance before backing up or changing these files. Settings, configuration, and logs can contain your public wallet addresses; do not post them unredacted.

To remove the app, first turn off **Start at Login** or remove Idle Miner from macOS Login Items, then quit every instance. On Mac, remove Idle Miner from Applications; keep or remove its Application Support folder separately. On Linux, the installed app is in `~/.local/share/idle-miner`, its launcher is `~/.local/bin/idle-miner`, and its desktop entry is `~/.local/share/applications/idle-miner.desktop`. Keep or remove the settings directory separately. Do not delete coordination locks while any instance is running.

For problems, include your OS, app version, and a description in a [GitHub issue](https://github.com/gank41/Idle-Miner/issues). Redact public addresses and other personal information from logs and screenshots first.

### Checking for updates in the app

When Idle Miner is current, Check for Updates shows the installed/latest versions and a short up-to-date message. Click **Release Notes** to expand or hide the optional changes. If a newer update is available, the changes open automatically with **Download and Install Now**.

## Mining after an update

After the one-time manual upgrade from Intel build 18, reopen the app and start the currencies you want to run.

On Intel starting with build 19, and on Apple silicon and Linux starting with version 1.9.1, a successful in-app update restores the currencies that were enabled beforehand. This includes automatic mining temporarily paused for activity, battery, temperature or memory. All thread limits and safety checks still apply. Currencies you manually stopped stay stopped. When updating from 1.9.7 or later, **Stop All Mining** also cancels pending restarts, including currencies still reopening. Boost timers and offline benchmarks are not restored.

On Intel, macOS Login Items opens the app with mining stopped. On Apple silicon and Linux, Start at Login and its mining checkbox control actual sign-ins. Opening the app normally still opens stopped. An update restart restores only the saved pre-update states, without enabling additional stopped currencies because the login checkbox is on.

The updater in 1.9 did not save this state. Updating from 1.9 to 1.9.1 may therefore still leave mining stopped once; subsequent updates from 1.9.1 can restore it automatically.
