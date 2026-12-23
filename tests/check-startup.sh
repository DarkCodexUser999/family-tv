#!/bin/sh
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
src="$root/launcher/src/main/java/app/firetvremote/launcher"
classes="$root/launcher/build/startup-check"
mkdir -p "$classes"
"${JAVA_HOME:?Set JAVA_HOME to JDK 17}/bin/javac" -encoding UTF-8 --release 8 -d "$classes" \
  "$src/HomeSnapshot.java" "$src/TileFiles.java" "$src/TileEdits.java" "$root/tests/TileEditsTest.java" "$src/CatalogRows.java" \
  "$src/CatalogEntry.java" "$src/LaunchRoute.java" "$root/tests/HomeSnapshotTest.java"
"$JAVA_HOME/bin/java" -cp "$classes" app.firetvremote.launcher.HomeSnapshotTest
"$JAVA_HOME/bin/java" -cp "$classes" app.firetvremote.launcher.TileEditsTest
