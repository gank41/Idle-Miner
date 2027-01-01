# Idle Miner for Intel Macs

The Intel edition targets macOS 12 Monterey or later. Build 19 and later include **Check for Updates** and optional daily or weekly checks using a signed Intel feed. If you have build 18, replace it with build 20 manually once to get the updater. You can add the app to Login Items in macOS. It opens with mining stopped.

The [Intel disk image](https://idleminer.app/downloads/v1.9.7/Idle-Miner-1.9.7-Intel-Monterey-b20.dmg) includes the complete standalone project in **Sources**. To assemble that same project from the repository, run the following from the repository root. Choose a new folder for the output.

```bash
bash macOS/Intel/prepare.sh "$HOME/Idle Miner Intel 1.9.7"
cd "$HOME/Idle Miner Intel 1.9.7"
bash build.sh
bash test.sh
```

The preparation script combines the files in `edition/` with the shared application code, tests, icon, license and XMRig source archive. It does not modify the checkout. The build requires Xcode command-line tools with Intel Mac target support and downloads the pinned x86_64 engine and Sparkle framework. It verifies both checksums and creates `build/Idle Miner.app` without installing it.

Tests use temporary settings and an offline benchmark. They require a graphical session and, on Apple silicon, Rosetta 2. See the [standalone project notes](edition/README.md) for toolchain and build options.
