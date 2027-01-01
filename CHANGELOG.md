# Changes

## 1.9.7 — build 20

- Stop All Mining cancels pending restarts, including late currency windows. A normal successful update still restores enabled currencies.
- Both Mac editions protect an update in progress when you open another currency. Updates appear in the Dock and app menus. Each edition keeps separate check times and notifications.
- Linux clears stale balances when you disable pool reporting, releases retired tray menus and Settings dialogs, and samples sensors less often while stopped. Starting still requires a fresh reading.
- A new Intel integration test checks installer selection and relaunch. Website builds retain the original and all numbered Intel downloads and checksums.

## 1.9.6 — Intel Mac build 19

Add a signed Intel update feed for Monterey and later. After one manual upgrade from build 18, choose **Check for Updates** in the ₿ menu or enable daily or weekly checks in Settings. You choose when to install. Successful in-app updates restore the currencies that were enabled. Apple silicon and Linux remain on build 18.

## 1.9.6 — build 18

Add an Intel Mac edition for macOS 12 Monterey or later with manual updates and support for macOS Login Items. Reduce background disk writes on Mac and Linux. Fix shared menu status and resource use on Mac, protect paused sessions during benchmark requests, and improve Linux power detection. See [release notes](docs/releases/v1.9.6.md).

## 1.9.5 — build 17

Fix the Linux engine build on Fedora with OpenSSL 4. Installer diagnostics now expand in the Linux update window. See [release notes](docs/releases/v1.9.5.md).

## 1.9.4 — build 16

Start All Mining in the Mac and Linux menus enables mining for each currency with a valid saved wallet. Stop All Mining also cancels pending group launches. Linux gains group stop in its window and tray menus and can open a missing currency when its usual process slot is occupied. Tray refreshes reuse unchanged icons. See [release notes](docs/releases/v1.9.4.md).

## 1.9.3 — build 15

Optional Daily/Weekly signed update checks notify when a new release is available while Idle Miner is open. Checks default off, coordinate across currency instances and never download, install or pause mining. Settings and the updater share selective preference controls. The branded Mac update window follows native light/dark appearance and keeps current-version notes collapsed. See [release notes](docs/releases/v1.9.3.md).

## 1.9.2 — build 14

Up-to-date checks now open a compact window with the installed/latest versions, a short status, and Close. Optional Release Notes expand or collapse on demand. Available updates still show their changes before installation. This applies to Mac and Linux and preserves existing signed installation and currency restoration. See [release notes](docs/releases/v1.9.2.md).

## 1.9.1 — build 13

Successful built-in updates restore the currencies that were enabled before updating, including automatic mining temporarily paused by idle or safety conditions. Manually stopped currencies stay stopped. Normal limits and safety checks still apply; Boost and offline benchmarks are not restored. Actual sign-ins continue to follow Start at Login and its separate mining checkbox. Ordinary manual openings stay stopped. The state handoff is private, short-lived, bound to the installed location/build and consumed once.

The first transition from 1.9 may remain stopped because the older updater did not capture this state. See [release notes](docs/releases/v1.9.1.md).

## 1.9 — build 12

**Check for Updates…** now shows installed/latest versions and plain-text release notes inside the app, with **Close** and **Download and Install Now**. Mac uses Sparkle 2.10.1 with signed feeds and archives; Linux verifies the signed manifest and archive and builds a staged replacement before stopping the installed copy. Installation preserves wallet settings and reopens stopped. Checks run only when requested.

Version 1.8 and earlier need one manual install of 1.9 to gain built-in installation. See the [1.9 release notes](docs/releases/v1.9.md) for verification limits.

## 1.8 — build 11

The website, installers, corresponding source downloads, and update information now live at [idleminer.app](https://idleminer.app/) on Cloudflare Pages. The GitHub repository remains available for source and issues.

Currency instances now share one menu bar icon on Mac and one tray icon on Linux and a manual **Check for Updates…** command. A check offers release notes and the matching installer; users install updates themselves after quitting every currency instance. Wallet addresses and mining settings are not included in update requests.

See the [release notes](docs/releases/v1.8.md) for downloads and verification limits.

## 1.7 — build 10

Added Ethereum (ETH) payout addresses, mixed-case EIP-55 checksum validation, ETH reporting and currency profiles. Mining remains CPU RandomX through unMineable; Ethereum is not mined directly. Confirm the provider payout network matches the receiving wallet's ETH network.

Added **Start at Login and Start Mining configured currencies**, off by default beneath Start at Login. With both enabled, actual login launches start each valid saved currency within the shared CPU limit and safety checks. Manual openings and Start at Login alone remain stopped. Turning off Start at Login clears the mining opt-in.

See the [release notes](docs/releases/v1.7.md) for downloads and current verification limits.

## 1.6.1 — build 9

Mining Stats opens larger and can be resized. Mac Stats remembers its chosen size while the app remains open. Scrolling remains available on smaller screens.

See the [release notes](docs/releases/v1.6.1.md) for downloads and platform verification limits.

## 1.6 — build 8

Added saved BTC/LTC/DOGE wallets, currency switching, separate currency instances sharing a CPU limit, Dock/taskbar and menu bar/tray visibility, and session/uptime clocks. Improved coordination and thread changes between instances.

## Earlier releases

Introduced automatic idle-aware mining, timed Boost, status colors, mining and provider statistics, login controls, and Mac/Linux distribution packages.
