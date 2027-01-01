#!/bin/bash
# Run from a writable source copy with Xcode's command-line tools.
set -euo pipefail
cd "$(dirname "$0")"
target=x86_64-apple-macos12.0
out="${1:-$PWD/build}"
mkdir -p "$out"
temp=$(mktemp -d "$out/.intel-build.XXXXXX")
trap 'rm -rf "$temp"' EXIT
app="$temp/Idle Miner.app"
bundle="$app/Contents"
zsh tools/fetch-sparkle.sh
mkdir -p "$bundle/MacOS" "$bundle/Resources" "$bundle/Frameworks"
ditto Vendor/Sparkle/Sparkle.framework "$bundle/Frameworks/Sparkle.framework"
cp macOS/Info.plist "$bundle/"
cp macOS/Resources/*.icns macOS/Resources/*.html macOS/Resources/*.txt "$bundle/Resources/"
if [[ -f macOS/Resources/xmrig ]]; then
  cp macOS/Resources/xmrig "$bundle/Resources/"
else
  curl -fsSL --retry 3 https://github.com/xmrig/xmrig/releases/download/v6.26.0/xmrig-6.26.0-macos-x64.tar.gz -o "$temp/engine.tar.gz"
  printf '%s  %s\n' 1da924b358c0089e361540c4a9e6f8b09538b29efeafa2379590e0f6db358ff4 "$temp/engine.tar.gz" | shasum -a 256 -c -
  tar -xzf "$temp/engine.tar.gz" -C "$bundle/Resources" --strip-components 1 xmrig-6.26.0/xmrig
fi
printf '%s  %s\n' 3bf7a353daa4af0f4d2aa4c5a0294fd14d3a330b0abf2e2e4dd23e14650aa527 "$bundle/Resources/xmrig" | shasum -a 256 -c -
swiftc -target "$target" -O -module-cache-path "$out/cache" -framework AppKit -framework IOKit -F Vendor/Sparkle -framework Sparkle -Xlinker -rpath -Xlinker @executable_path/../Frameworks Sources/*.swift -o "$bundle/MacOS/IdleMiner"
clang -target "$target" -Wall -Wextra -O2 Sources/supervisor.c -o "$bundle/Resources/miner-supervisor"
broker="$app/Contents/Helpers/Idle Miner Update Resume.app"
mkdir -p "$broker/Contents/MacOS"
/usr/bin/python3 - "macOS/Info.plist" "$broker/Contents/Info.plist" <<'PYINFO'
import plistlib,sys
with open(sys.argv[1],"rb") as source:
    host=plistlib.load(source)
info={"CFBundleIdentifier":host["CFBundleIdentifier"]+".update-resume","CFBundleExecutable":"IdleMinerUpdateResume","CFBundleName":"Idle Miner Update Resume","CFBundlePackageType":"APPL","CFBundleVersion":host["CFBundleVersion"],"CFBundleShortVersionString":host["CFBundleShortVersionString"],"LSMinimumSystemVersion":"12.0","LSUIElement":True}
with open(sys.argv[2],"wb") as target:
    plistlib.dump(info,target)
PYINFO
/usr/bin/swiftc -target "$target" -O -module-cache-path "$out/cache" -framework AppKit "Sources/Core.swift" "Sources/ProfileCoordination.swift" "Sources/UpdateResume.swift" "Sources/UpdateResumeBroker.swift" "macOS/UpdateResumeBroker/main.swift" -o "$broker/Contents/MacOS/IdleMinerUpdateResume"
sign=(/usr/bin/codesign --force --options runtime --sign "${IDLE_MINER_SIGN_IDENTITY:--}")
if [[ -n "${IDLE_MINER_SIGN_IDENTITY:-}" ]]; then sign+=(--timestamp); fi
framework="$bundle/Frameworks/Sparkle.framework/Versions/B"
for part in "$framework/XPCServices/Downloader.xpc" "$framework/XPCServices/Installer.xpc" "$framework/Updater.app" "$framework/Autoupdate" "$bundle/Frameworks/Sparkle.framework" "$broker"; do
  "${sign[@]}" "$part"
done
"${sign[@]}" --entitlements macOS/MiningEngine.entitlements "$bundle/Resources/xmrig"
"${sign[@]}" "$bundle/Resources/miner-supervisor"
"${sign[@]}" "$app"
codesign --verify --deep --strict "$app"
plutil -lint "$bundle/Info.plist"
for binary in "$broker/Contents/MacOS/IdleMinerUpdateResume" "$framework/Sparkle" "$bundle/MacOS/IdleMiner" "$bundle/Resources/xmrig" "$bundle/Resources/miner-supervisor"; do
  lipo -verify_arch x86_64 "$binary"
done
if [[ -e "$out/Idle Miner.app" ]]; then
  echo 'Choose a new output directory to preserve the existing app.' >&2
  exit 1
fi
mv "$app" "$out/"
