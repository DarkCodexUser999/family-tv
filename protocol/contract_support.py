"""Host-only producer freshness stamp shared by Java export and schema checks."""
import hashlib
from pathlib import Path


def producer_digest(root: Path) -> str:
    paths = list((root/'launcher/src/main/java/app/firetvremote/launcher/lan').glob('*.java'))
    paths += [root/'launcher/src/main/java/fi/iki/elonen/NanoWSD.java',
              root/'launcher/libs/nanohttpd-2.3.1.jar', root/'tests/ContractTransportTest.java']
    digest = hashlib.sha256()
    for path in sorted(paths):
        digest.update(str(path.relative_to(root)).encode())
        digest.update(b'\0')
        digest.update(path.read_bytes())
    return digest.hexdigest()
