#!/usr/bin/env python3
"""Compile and launch real MinerApp against private receipts and inert sensors.
No engine is launched: each enabled state stays behind a normal safety guard.
"""
import json
import os
from pathlib import Path
import plistlib
import subprocess
import tempfile
ROOT = Path(__file__).resolve().parents[1]
info = plistlib.loads((ROOT / "macOS/Info.plist").read_bytes())
assert (info["CFBundleShortVersionString"], info["CFBundleVersion"], info["LSMinimumSystemVersion"]) == ("1.9.7", "20", "14.0")
intel = ROOT / "macOS/Intel/edition/macOS/Info.plist"
if intel.exists():  # The standalone Apple silicon source archive can omit Intel.
    intel_info = plistlib.loads(intel.read_bytes())
    assert (intel_info["CFBundleShortVersionString"], intel_info["CFBundleVersion"], intel_info["LSMinimumSystemVersion"]) == ("1.9.7", "20", "12.0")
with tempfile.TemporaryDirectory(prefix="idle-resume-startup-", dir="/private/tmp") as work:
    work = Path(work)
    app = work / "Resume Startup.app"
    macos = app / "Contents/MacOS"
    macos.mkdir(parents=True)
    (app / "Contents/Resources").mkdir()
    with (app / "Contents/Info.plist").open("wb") as out:
        plistlib.dump({"CFBundleIdentifier": "local.jeff.idleminer.resumestartupfixture", "CFBundleExecutable": "ResumeFixture", "CFBundleVersion": info["CFBundleVersion"], "CFBundleShortVersionString": info["CFBundleShortVersionString"], "LSUIElement": True}, out)
    sources = [str(p) for p in sorted((ROOT / "Sources").glob("*.swift")) if p.name != "main.swift"]
    subprocess.run(["/usr/bin/swiftc", "-parse-as-library", "-module-cache-path", "/private/tmp/miner-swift-cache", "-framework", "AppKit", "-framework", "IOKit", "-F", str(ROOT / "Vendor/Sparkle"), "-framework", "Sparkle", "-Xlinker", "-rpath", "-Xlinker", str(ROOT / "Vendor/Sparkle"), *sources, str(ROOT / "Tests/UpdateResumeStartupIntegration.swift"), "-o", str(macos / "ResumeFixture")], check=True)
    for i, args in enumerate([[], ["--profile=DOGE"], ["--exercise-peer"], ["--exercise-peer", "--late-stop"], ["--manual"], ["--manual", "--fixture-armed"], ["--login"], ["--login", "--login-off", "--start-mining"]]):
        state = work / f"state-{i}"
        state.mkdir()
        env = {**os.environ, "IDLE_MINER_STATE": str(state)}
        prepared = subprocess.run([str(macos / "ResumeFixture"), "--fixture-prepare", *args], env=env, check=True, text=True, capture_output=True, timeout=20)
        capability = prepared.stdout.strip()
        if "--fixture-armed" in args:
            # A stale receipt after a failed install must allow a stopped manual launch.
            os.utime(state / "UpdateResume/receipt.json", (0, 0))
        elif not args:
            # A manual launch of the newly replaced target must leave the slot
            # and receipt available to the imminent authentic broker restart.
            receipt = state / "UpdateResume/receipt.json"
            before = receipt.read_bytes()
            subprocess.run([str(macos / "ResumeFixture"), "--manual", "--expect-deferred"], env=env, check=True, timeout=20)
            assert receipt.read_bytes() == before
            assert not (state / "Coordination/instance-default.json").exists()
        launch_args = [] if "--manual" in args else [f"--update-resume={capability}"]
        subprocess.run([str(macos / "ResumeFixture"), *args, *launch_args], env=env, check=True, timeout=20)
        if "--exercise-peer" in args:
            peer_args = json.loads((state / "peer.json").read_text())
            subprocess.run([str(macos / "ResumeFixture"), "--fixture-peer", *args, *peer_args], env=env, check=True, timeout=20)
