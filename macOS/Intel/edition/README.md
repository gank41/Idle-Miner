# Idle Miner 1.9.7 (20) for Intel Macs

This standalone edition targets x86_64 and macOS 12.0. Use Monterey’s Login Items to open the app at login. Choose Check for Updates from the ₿, application or Dock menu for signed Intel updates. Optional daily or weekly checks never install automatically. Normal launches open stopped.

## Build and test

Copy this Sources folder to a writable location. With a current Xcode toolchain that supports Intel Mac targets and macOS 12 deployment, run these commands in the copied folder.

    bash build.sh
    bash test.sh

The build verifies the pinned Sparkle 2.10.1 framework and official Intel XMRig download and writes an app to build/. Supply the same optional absolute output directory to both scripts for a new build. The scripts preserve existing app copies. To sign with a Developer ID Application identity in your Keychain, set IDLE_MINER_SIGN_IDENTITY before building. The default is local ad hoc signing. Notarization is a separate distribution step.

The test suite requires an interactive macOS session, power, enough free memory for RandomX, and Rosetta 2 on Apple silicon. It opens test windows and runs a short offline benchmark with temporary state. No wallet or pool login is required. For the separate Sparkle installation tests, run `IDLE_MINER_TEST_INTEL=1 python3 Tests/SparkleInstallIntegration.py` after building. Those tests use disposable apps, test-only keys and a loopback server.

## Architecture and licensing

The interface, supervisor and CPU engine use x86_64. Only the XMRig helper receives the executable-memory entitlement required by its Intel runtime code generator. The main app and the supervisor use the standard hardened runtime. No system security settings need to change.

The app is licensed under GPL-3.0. See LICENSE, THIRD-PARTY-NOTICES.md and vendor/xmrig-6.26.0.tar.gz for licensing and engine source.
