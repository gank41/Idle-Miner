#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
out="${1:-$PWD/build}"
resources="$out/Idle Miner.app/Contents/Resources"
test -x "$resources/xmrig"
compile=(swiftc -target x86_64-apple-macos12.0 -parse-as-library -module-cache-path "$out/cache" -framework AppKit -framework IOKit -F Vendor/Sparkle -framework Sparkle -Xlinker -rpath -Xlinker "$PWD/Vendor/Sparkle")
common=(Sources/Core.swift Sources/ProfileCoordination.swift Sources/SessionClock.swift)
runTest() {
  local name=$1
  shift
  "${compile[@]}" "${common[@]}" "$@" "Tests/$name.swift" -o "$out/$name"
  "$out/$name" "$resources"
}
runTest AutomaticUpdateTests Sources/UpdateCheckSchedule.swift
runTest UpdateResumeTests Sources/UpdateResume.swift
runTest BuiltInUpdatePolicyTests Sources/UpdateCoordination.swift Sources/UpdateResume.swift
runTest BuiltInUpdateUISmoke Sources/UpdateCoordination.swift Sources/UpdateResume.swift Sources/UpdateUserDriver.swift
runTest CoreTests
runTest FeatureTests
runTest StatsTests Sources/MiningStats.swift Sources/StatsService.swift
runTest SharedMenuTests Sources/SharedMenuStore.swift
/usr/bin/python3 Tests/SupervisorTests.py "$resources/miner-supervisor"
runTest EngineFaultTests Sources/Runtime.swift
runTest EngineIntegration Sources/Runtime.swift
sources=()
for file in Sources/*.swift; do
  if [[ "$file" != Sources/main.swift ]]; then sources+=("$file"); fi
done
"${compile[@]}" "${sources[@]}" Tests/IntelSmoke.swift -o "$out/IntelSmoke"
state=$(mktemp -d)
trap 'rm -rf "$state"' EXIT
IDLE_MINER_STATE="$state" "$out/IntelSmoke" "$resources"
/usr/bin/python3 Tests/IntelSparkleIntegration.py
