#!/bin/sh
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
build=${FAMILYTV_SWIFT_TEST_ROOT:-${RUNNER_TEMP:-/Volumes/FamilyTVTools}/family-tv-reader-tests}
mkdir -p "$build/module-cache"
swiftc -module-cache-path "$build/module-cache" "$root/mobile/ios/Runner/BoundedImageReader.swift" "$root/tests/BoundedImageReaderTest.swift" -o "$build/reader-test"
"$build/reader-test"
