# Idle Miner for Intel Macs

The Intel edition targets macOS 12 Monterey or later. Updates are manual. You can add the app to Login Items in macOS. It opens with mining stopped.

The [Intel disk image](https://idleminer.app/downloads/v1.9.6/Idle-Miner-1.9.6-Intel-Monterey.dmg) includes the complete standalone project in **Sources**. To assemble that same project from the repository, use the **v1.9.6** tag and run the following from the repository root. Choose a new folder for the output.

```bash
bash macOS/Intel/prepare.sh "$HOME/Idle Miner Intel 1.9.6"
cd "$HOME/Idle Miner Intel 1.9.6"
bash build.sh
bash test.sh
```

The preparation script combines the files in `edition/` with the shared application code, tests, icon, license and XMRig source archive. It does not modify the checkout. The build requires Xcode command-line tools with Intel Mac target support and downloads the pinned x86_64 engine. It verifies the engine checksum and creates `build/Idle Miner.app` without installing it.

Tests use temporary settings and an offline benchmark. They require a graphical session and, on Apple silicon, Rosetta 2. See the [standalone project notes](edition/README.md) for toolchain and build options.
