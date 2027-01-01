#!/bin/bash
# Assemble the standalone Intel source tree supplied on the disk image.
set -euo pipefail
if [[ $# != 1 || -z "$1" ]]; then
    echo 'Usage: bash macOS/Intel/prepare.sh NEW_DIRECTORY' >&2
    exit 1
fi
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
out=$1
mkdir -- "$out"
cp -R "$here/edition/." "$out/"
mkdir "$out/vendor" "$out/tools" "$out/macOS/UpdateResumeBroker"
cp "$root/LICENSE" "$out/"
cp "$root/Linux/vendor/xmrig-6.26.0.tar.gz" "$out/vendor/"
cp "$root/macOS/Resources/"{IdleMiner.icns,XMRig-LICENSE.txt} "$out/macOS/Resources/"
cp "$root/Sources/"{Core,MenuSummary,MiningStats,ProfileCoordination,Runtime,SessionClock,SharedMenuStore,StatsPresentation,StatsService,StatsWindow,main}.swift "$out/Sources/"
cp "$root/Sources/supervisor.c" "$out/Sources/"
cp "$root/Tests/"{CoreTests,EngineFaultTests,EngineIntegration,FeatureTests,SharedMenuTests,StatsTests}.swift "$out/Tests/"
cp "$root/Tests/SupervisorTests.py" "$out/Tests/"
cp "$root/tools/fetch-sparkle.sh" "$out/tools/"
cp "$root/macOS/Resources/Sparkle-LICENSE.txt" "$out/macOS/Resources/"
cp "$root/macOS/UpdateResumeBroker/main.swift" "$out/macOS/UpdateResumeBroker/"
cp "$root/Sources/"{BuiltInUpdater,UpdateCheckSchedule,UpdateCoordination,UpdatePresentation,UpdateResume,UpdateResumeBroker,UpdateUserDriver}.swift "$out/Sources/"
cp "$root/Tests/"{AutomaticUpdateTests,BuiltInUpdatePolicyTests,BuiltInUpdateUISmoke,UpdateResumeTests,SparkleInstallFixture}.swift "$out/Tests/"
cp "$root/Tests/SparkleInstallIntegration.py" "$out/Tests/"
cp "$root/Tests/"{IntelSparkleIntegration.py,IntelSparkleFixture.swift} "$out/Tests/"
