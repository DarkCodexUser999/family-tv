#!/bin/sh
# Actual LAN producer output, without Android codec/device claims.
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
classes="$root/launcher/build/contract-check"
mkdir -p "$classes/classes" "$classes/responses"
rm -f "$classes/responses/manifest.json" "$classes/responses/producer.sha256"
"${JAVA_HOME:?Set JDK17}/bin/javac" --release 8 -sourcepath "$root/launcher/src/main/java" -cp "$root/launcher/libs/nanohttpd-2.3.1.jar" -d "$classes/classes" "$root/tests/ContractTransportTest.java"
"$JAVA_HOME/bin/java" -cp "$classes/classes:$root/launcher/libs/nanohttpd-2.3.1.jar" app.firetvremote.launcher.lan.ContractTransportTest "$root/launcher/build/lan-check/test.p12" "$classes/responses"
python3 - "$root" "$classes/responses/producer.sha256" <<'PYCODE'
from pathlib import Path
import sys
root = Path(sys.argv[1]); sys.path.insert(0, str(root/'protocol'))
from contract_support import producer_digest
Path(sys.argv[2]).write_text(producer_digest(root) + '\n')
PYCODE
