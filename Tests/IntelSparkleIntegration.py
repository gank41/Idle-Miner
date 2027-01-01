#!/usr/bin/env python3
"""Run in the prepared Intel tree with Vendor/Sparkle and a macOS GUI session.

Only the test copy of BuiltInUpdater has its origin changed. The real signed
feed requirement, filename selection, Sparkle delegate, user driver, broker,
profile coordination and MinerApp startup are exercised together.
"""
import http.server
import json
import os
from pathlib import Path
import plistlib
import shutil
import signal
import subprocess
import tempfile
import threading
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
SPARKLE = ROOT / "Vendor/Sparkle"
FEED = "/updates/intel-appcast.xml"
INTEL = "/downloads/v1.9.7/Idle-Miner-1.9.7-Intel-Monterey-b20.dmg"
SILICON = "/downloads/v1.9.7/Idle-Miner-1.9.7-macOS.dmg"
SETTINGS = json.dumps({"coin": "BTC", "pauseWhileActive": True, "idleThreads": 2,
                       "wallets": {"BTC": "1111111111111111111114oLvT2", "ETH": "0x" + "1" * 40}}).encode()


def run(*args):
    return subprocess.run(args, check=True, text=True, stdout=subprocess.PIPE, timeout=120).stdout.strip()


def compile_fixture(work, origin):
    sources = ROOT / "Sources"
    updater = (sources / "BuiltInUpdater.swift").read_text()
    assert "https://idleminer.app" + FEED in updater
    (work / "BuiltInUpdater.swift").write_text(updater.replace("https://idleminer.app", origin))
    swift = ["/usr/bin/swiftc", "-target", "x86_64-apple-macos12.0", "-module-cache-path", work / "cache",
             "-framework", "AppKit"]
    host = work / "IdleMiner"
    run(*swift, "-parse-as-library", "-framework", "IOKit", "-F", SPARKLE, "-framework", "Sparkle",
        "-Xlinker", "-rpath", "-Xlinker", "@executable_path/../Frameworks",
        *(p for p in sorted(sources.glob("*.swift")) if p.name not in ("main.swift", "BuiltInUpdater.swift")),
        work / "BuiltInUpdater.swift", ROOT / "Tests/IntelSparkleFixture.swift", "-o", host)
    # The new broker, reopened by Sparkle, also needs the isolated state path.
    main = (ROOT / "macOS/UpdateResumeBroker/main.swift").read_text()
    (work / "main.swift").write_text('''import Foundation
let fixture = Bundle.main.object(forInfoDictionaryKey:"FixtureState") as! String
precondition(setenv("IDLE_MINER_STATE", fixture, 1) == 0)
precondition(ProcessInfo.processInfo.environment["IDLE_MINER_STATE"] == fixture)
''' + main)
    broker = work / "IdleMinerUpdateResume"
    run(*swift, *(sources / name for name in ("Core.swift", "ProfileCoordination.swift", "UpdateResume.swift",
                                             "UpdateResumeBroker.swift")), work / "main.swift", "-o", broker)
    for binary in (host, broker):
        assert run("/usr/bin/lipo", "-archs", binary) == "x86_64"


def make_app(app, work, state, bundle_id, public, origin, build):
    info = plistlib.loads((ROOT / "macOS/Info.plist").read_bytes())
    assert info["CFBundleIdentifier"] == "local.jeff.idleminer.intel"
    assert info["SUFeedURL"] == "https://idleminer.app" + FEED
    assert info["SURequireSignedFeed"] and info["SUVerifyUpdateBeforeExtraction"]
    info.update(CFBundleIdentifier=bundle_id, CFBundleVersion=str(build),
                CFBundleShortVersionString="1.9.6" if build == 19 else "1.9.7",
                SUFeedURL=origin + FEED, SUPublicEDKey=public, FixtureState=str(state), FixtureMode=state.name)
    contents = app / "Contents"
    (contents / "MacOS").mkdir(parents=True)
    (contents / "Resources").mkdir()
    (contents / "Info.plist").write_bytes(plistlib.dumps(info))
    shutil.copy2(work / "IdleMiner", contents / "MacOS/IdleMiner")
    run("/usr/bin/ditto", SPARKLE / "Sparkle.framework", contents / "Frameworks/Sparkle.framework")
    broker = contents / "Helpers/Idle Miner Update Resume.app/Contents"
    (broker / "MacOS").mkdir(parents=True)
    shutil.copy2(work / "IdleMinerUpdateResume", broker / "MacOS/IdleMinerUpdateResume")
    (broker / "Info.plist").write_bytes(plistlib.dumps(dict(
        CFBundleIdentifier=bundle_id + ".update-resume", CFBundleExecutable="IdleMinerUpdateResume",
        CFBundleName="Idle Miner Update Resume", CFBundlePackageType="APPL", CFBundleVersion=str(build),
        CFBundleShortVersionString=info["CFBundleShortVersionString"], LSMinimumSystemVersion="12.0",
        LSUIElement=True, FixtureState=str(state))))
    for bundle in (broker.parent, app):
        run("/usr/bin/codesign", "--force", "--deep", "--sign", "-", bundle)
    run("/usr/bin/codesign", "--verify", "--deep", "--strict", app)


def publish(state, key, origin, artifact, route):
    sign = [SPARKLE / "bin/sign_update", "--ed-key-file", key]
    signature = run(*sign, "-p", artifact)
    feed = state / "intel-appcast.xml"
    feed.write_text(f'''<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0" xmlns:sparkle="http://www.andymatuschak.org/xml-namespaces/sparkle">
<channel><title>Intel updater test</title><item><title>Fixture 1.9.7</title>
<description sparkle:descriptionFormat="plain-text">Private signed fixture</description>
<sparkle:minimumSystemVersion>12.0</sparkle:minimumSystemVersion>
<enclosure url="{origin}{route}" sparkle:version="20" sparkle:shortVersionString="1.9.7"
sparkle:edSignature="{signature}" length="{artifact.stat().st_size}" type="application/octet-stream"/>
</item></channel></rss>''')
    run(*sign, feed)
    return {FEED: feed, route: artifact}


class Loopback(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.requests.append(self.path)
        file = self.server.files.get(self.path)
        if not file:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Length", str(file.stat().st_size))
        self.send_header("Content-Type", "application/xml" if self.path == FEED else "application/octet-stream")
        self.end_headers()
        with file.open("rb") as stream:
            if self.path == INTEL:
                # Pause mid-download until the controller has exercised both
                # closed-currency commands and any requested Stop All.
                self.wfile.write(stream.read(1024))
                state = file.parent
                (state / "downloading").touch()
                deadline = time.monotonic() + 20
                while not any(state.glob("continue-*.json")):
                    if time.monotonic() >= deadline:
                        return
                    time.sleep(0.05)
            shutil.copyfileobj(stream, self.wfile)


def events(state, name):
    return [json.loads(path.read_text()) for path in state.glob(name + "-*.json")]


def wait_for(state, condition):
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        errors = events(state, "error")
        if errors:
            raise AssertionError(errors)
        if condition():
            return
        time.sleep(0.1)
    raise AssertionError(f"{state.name} timed out. Startup events: {events(state, 'startup')}")


def cleanup(app):
    # LaunchServices owns the broker and the new processes. Match only this
    # unique disposable bundle, never a production app or a shared Sparkle PID.
    binaries = {str(app / "Contents/MacOS/IdleMiner"),
                str(app / "Contents/Helpers/Idle Miner Update Resume.app/Contents/MacOS/IdleMinerUpdateResume")}
    for line in run("/bin/ps", "-axww", "-o", "pid=,comm=").splitlines():
        parts = line.split(None, 1)
        if len(parts) == 2 and parts[1] in binaries:
            try:
                os.kill(int(parts[0]), signal.SIGTERM)
            except ProcessLookupError:
                pass


def exercise(work, server, origin, key, public, mode):
    state = work / mode
    state.mkdir()
    saved = state / "settings.json"
    saved.write_bytes(SETTINGS)
    installed = state / "Installed Copy/Intel Fixture.app"
    bundle_id = "local.jeff.idleminer.intelfixture." + uuid.uuid4().hex
    make_app(installed, work, state, bundle_id, public, origin, 19)
    wrong = mode == "wrong-edition"
    artifact = state / "test.dmg"
    if wrong:
        # Signed alternative in the Intel feed must be rejected before any
        # download or user approval. It need not contain an actual application.
        artifact.write_bytes(b"Apple silicon placeholder")
    else:
        stage = state / "Disk Image"
        make_app(stage / installed.name, work, state, bundle_id, public, origin, 20)
        run("/usr/bin/hdiutil", "create", "-srcfolder", stage, "-volname", "Intel Fixture", "-format", "UDZO", artifact)
    server.files = publish(state, key, origin, artifact, SILICON if wrong else INTEL)
    server.requests = []
    binary = installed / "Contents/MacOS/IdleMiner"
    processes = []
    try:
        processes.append(subprocess.Popen([binary, "--start-mining"]))
        wait_for(state, lambda: events(state, "startup"))
        if wrong:
            wait_for(state, lambda: events(state, "rejected"))
            assert server.requests == [FEED], server.requests
        else:
            processes.append(subprocess.Popen([binary, "--profile=ETH", "--start-mining"]))
            processes.append(subprocess.Popen([binary, "--profile=DOGE"]))
            wait_for(state, lambda: len(events(state, "startup")) >= 6)
            starts = events(state, "startup")
            for row in starts:
                assert Path(row["path"]).resolve() == installed.resolve(), row
                assert installed.resolve() / "Contents/Frameworks" in Path(row["sparkle"]).resolve().parents, row
            old = [row for row in starts if row["build"] == "19"]
            new = [row for row in starts if row["build"] == "20"]
            assert len(new) == len(old) == 3, starts
            assert {r["coin"]: r["enabled"] for r in old} == {"BTC": True, "ETH": True, "DOGE": False}, starts
            resume = mode == "resume"
            assert {r["coin"]: r["enabled"] for r in new} == {"BTC": resume, "ETH": resume, "DOGE": False}, starts
            assert [r["coin"] for r in new if r["resume"]] == ["BTC"], starts
            offer, = events(state, "approved")
            assert (offer["installed"], offer["latest"]) == ("1.9.6 (19)", "1.9.7 (20)"), offer
            action, = events(state, "continue")
            assert action["stopAll"] == (mode == "stop-all")
            assert (state / "primary-stopped").exists() == (mode == "stop-on-reopen")
            assert server.requests == [FEED, INTEL], server.requests
            assert all(p.poll() is not None for p in processes)
        info = plistlib.loads((installed / "Contents/Info.plist").read_bytes())
        assert info["CFBundleVersion"] == ("19" if wrong else "20")
        assert not (state / "UpdateResume/receipt.json").exists()
        assert saved.read_bytes() == SETTINGS
        print(f"PASS: Intel production Sparkle delegate, {mode}, requests {server.requests}", flush=True)
    finally:
        cleanup(installed)
        for process in processes:
            process.wait(timeout=5)


def main():
    with tempfile.TemporaryDirectory(prefix="idle-intel-sparkle-") as temp, \
            http.server.ThreadingHTTPServer(("127.0.0.1", 0), Loopback) as server:
        work = Path(temp).resolve()
        origin = f"http://127.0.0.1:{server.server_port}"
        compile_fixture(work, origin)
        key = work / "fixture.key"
        public = run("/usr/bin/swift", "-module-cache-path", work / "cache", "-e", """
import CryptoKit
import Foundation
let key = Curve25519.Signing.PrivateKey()
let path = CommandLine.arguments[1]
precondition(FileManager.default.createFile(atPath:path, contents:Data(key.rawRepresentation.base64EncodedString().utf8),
                                            attributes:[.posixPermissions:0o600]))
print(key.publicKey.rawRepresentation.base64EncodedString())
""", key)
        assert key.stat().st_mode & 0o777 == 0o600
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            for mode in ("wrong-edition", "resume", "stop-all", "stop-on-reopen"):
                exercise(work, server, origin, key, public, mode)
        finally:
            key.unlink(missing_ok=True)
            server.shutdown()


if __name__ == "__main__":
    main()
