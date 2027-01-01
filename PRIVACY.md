# Privacy and network connections

This describes Idle Miner **1.9.3 (build 15)**. Idle Miner runs locally and does not require an Idle Miner account. The app source contains no developer-operated analytics or telemetry service. Its mining and reporting features contact the third parties below; those services can observe your connection's IP address and the data sent to them.

## Wallet addresses

Idle Miner stores public native-network BTC, LTC, DOGE, and ETH Receive addresses and preferences in your user account. It does not need or store wallet passwords, private keys, or recovery phrases. An ETH `0x` address does not identify its payout network; confirm the provider and wallet networks match. A public address is not a secret key, but sharing it can reveal or link financial activity.

Saving a valid address on Mac allows the app to fetch unMineable statistics automatically, even while mining is stopped. This release has no Mac reporting opt-out switch. On Linux, Settings has **Read earnings from unMineable using my public receive address**, enabled by default; turning it off disables those address/account API queries. The Linux price query still runs. Starting mining sends the selected address to the pool regardless of that reporting checkbox. This also applies to mining started by your separate login-mining opt-in.

## Connections

| Service | Purpose and information sent |
| --- | --- |
| Idle Miner website, `idleminer.app` (Cloudflare hosting) | Starting with Intel build 19, Intel Macs request their own signed feed and Intel DMG. On all supported editions, choosing **Check for Updates…** fetches the signed release feed over HTTPS (Mac appcast; Linux manifest and detached signature). Selecting **Download and Install Now** downloads the signed platform package from the same host. Release notes appear inside the update window. The update request contains no wallet address, balance, mining log, or saved settings. Cloudflare can observe ordinary connection information, including IP address and request headers. Checks are manual by default. If you enable **Automatically check for updates**, a signed availability check runs daily or weekly while Idle Miner is open; it does not download an installer or pause mining. Native update notifications follow system permissions and settings. Installation requires choosing **Download and Install Now**. |
| Coinbase, `api.coinbase.com` | HTTPS GET requests for the selected currency's USD spot price. The wallet address is not included in this query. |
| unMineable, `api.unmineable.com` | HTTPS GET requests containing the public Receive address and selected currency, followed by account-statistics requests using the returned account identifier. Mac also requests worker information. |
| unMineable mining pool, `rx.unmineable.com:443` | TLS-protected Stratum mining connection. The pool login contains the currency, public Receive address, and a worker label (`IdleMiner` on Mac or `IdleMinerLinux` on Linux). The engine sends accepted-work submissions and receives mining jobs. |
| XMRig donation endpoints | The engine retains its configured 1% upstream developer donation. Its source prefers `donate.ssl.xmrig.com:443` using TLS and includes a non-TLS fallback at `donate.v2.xmrig.com:3333`. The donation login uses a hash derived from the pool login. Do not assume every engine connection is encrypted. |

The reporting clients use fixed HTTPS API hosts and reject redirects. Their GET requests read provider information; the app does not use them to initiate transfers or alter provider payout settings. Reporting typically refreshes every two minutes; manual refresh is throttled. Stopping mining does not by itself stop reporting while the app stays open.

**Pool Payouts** opens a provider page in your browser with the selected public address in the URL. Help links can open other external sites. Your browser and those sites follow their own privacy behavior.

The Linux installer can contact your distribution repositories to obtain system packages. It builds the included, checksum-checked XMRig source locally. OS services, package managers, browsers, and external providers have their own policies, which this project does not control.

## Local storage and system information

Shared wallet settings are stored in `~/Library/Application Support/Idle Miner/settings.json` on Mac and `~/.config/idle-miner/settings.json` on Linux. Other app files include profile coordination metadata, engine configurations, and bounded logs. Named currency profiles have separate configurations and logs. Local session graphs are kept in memory.

The app checks input-idle time, CPU load, available memory, sleep, and available battery/thermal information to control local mining. It does not record the keys you type or their contents. A VM or unsupported desktop can expose fewer useful sensors.

Logs and engine configurations can contain public addresses, worker/account details, and machine paths. Review and redact them before attaching them to a public issue. Release installers do not include the developer's wallet settings or user mining logs.

## Your controls

- **Stop** ends mining; **Quit** ends that app instance's mining and reporting.
- Disable Linux address reporting in Settings if desired. Saving Settings stops its mining session.
- On Intel Macs, adding Idle Miner to macOS Login Items opens it with mining stopped.
- On Apple silicon and Linux, **Start at Login** alone opens the default instance stopped. The separate **Start at Login and Start Mining configured currencies** checkbox is off by default. Enabling both authorizes actual login launches to start all valid saved BTC, LTC, DOGE, and ETH currency profiles, send their addresses to the pool, and consume CPU, memory, electricity, and network resources under the shared limit and safety checks. Manual opens remain stopped. Disabling Start at Login clears and disables the mining checkbox.
- Quit every instance before backing up or deleting local state. Removing the app does not automatically remove settings or logs.

A payout is handled by the provider and receiving wallet/exchange, not by Idle Miner. Check those services for their current privacy, payout, and deposit policies.

## Restoring mining after updates

The updater supports automatic resume on Intel starting with build 19 and on Apple silicon and Linux starting with version 1.9.1. It stores a short-lived, private local handoff containing currency identifiers and whether mining was enabled before an update. It contains no receive addresses, passwords, keys or recovery phrases and is not sent to the website. A successful update restart consumes it once. Manually stopped currencies stay stopped; resumed currencies still use the saved limits and safety rules. Ordinary manual openings stay stopped, and actual sign-ins follow the login settings.

## Optional update notifications

Automatic checks are off by default on all platforms. The original Intel build 18 has no built-in updater. The scheduler is shared by the currencies within an edition. Each Mac edition keeps its own schedule, availability and notification history. The scheduler records attempt times and release version/build identifiers to avoid duplicate checks and alerts across currency instances. It stores no wallet data. macOS notification permission is requested only after you enable the option. Available releases remain visible in the menu when notifications are unavailable. Notification text contains the release version only.
