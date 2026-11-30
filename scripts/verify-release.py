#!/usr/bin/env python3
"""Verify downloaded prerelease files; never installs, changes devices or reads secrets."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {'name', 'component', 'package', 'versionName', 'versionCode', 'minSdk', 'targetSdk', 'certificateSha256', 'sha256', 'bytes'}

def expected():
    tv = dict(line.split('=', 1) for line in subprocess.check_output(
        ['sh', str(ROOT/'build-launcher.sh'), '--print-config'], text=True).splitlines())
    version = re.search(r'^version: (\S+)\+(\d+)$', (ROOT/'mobile/pubspec.yaml').read_text(), re.M)
    return {
        'launcher': {'package': tv['applicationId'], 'versionName': tv['versionName'], 'versionCode': int(tv['versionCode']), 'minSdk': int(tv['minSdk']), 'targetSdk': int(tv['targetSdk'])},
        'phone': {'package': 'app.familytv.family_tv_remote', 'versionName': version[1], 'versionCode': int(version[2]), 'minSdk': 26, 'targetSdk': 36},
    }

def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as file:
        for chunk in iter(lambda: file.read(1048576), b''):
            digest.update(chunk)
    return digest.hexdigest()

def inspect_apk(path, sdk, minimum):
    tools = Path(sdk)/'build-tools/35.0.0'
    text = subprocess.check_output([str(tools/'aapt2'), 'dump', 'badging', str(path)], text=True, stderr=subprocess.DEVNULL)
    package = next(line for line in text.splitlines() if line.startswith('package: '))
    def field(name):
        return re.search(rf"\b{name}='([^']+)'", package)[1]
    cert = subprocess.check_output(['bash', str(tools/'apksigner'), 'verify', '--min-sdk-version', str(minimum), '--print-certs', str(path)], text=True, stderr=subprocess.DEVNULL)
    digests = re.findall(r'Signer #\d+ certificate SHA-256 digest: ([a-f0-9]{64})', cert)
    if len(digests) != 1:
        raise ValueError('Expected exactly one verified signing certificate')
    return {'package': field('name'), 'versionName': field('versionName'), 'versionCode': int(field('versionCode')),
            'minSdk': int(re.search(r"^(?:minSdkVersion|sdkVersion):\s*'(\d+)'", text, re.M)[1]),
            'targetSdk': int(re.search(r"^targetSdkVersion:\s*'(\d+)'", text, re.M)[1]), 'certificateSha256': digests[0]}

def verify(manifest, directory, sdk, inspector=inspect_apk):
    if set(manifest) != {'schemaVersion', 'tag', 'sourceCommit', 'unverified', 'artifacts'} or manifest['schemaVersion'] != 1 or manifest['unverified'] is not True:
        raise ValueError('Manifest must explicitly identify an unverified prerelease')
    if not re.fullmatch(r'v\d+\.\d+\.\d+-rc\.\d+', manifest['tag']) or not re.fullmatch(r'[a-f0-9]{40}', manifest['sourceCommit']):
        raise ValueError('Invalid release tag or source commit')
    artifacts = manifest['artifacts']
    if not isinstance(artifacts, list) or len(artifacts) != 2:
        raise ValueError('Exactly the launcher and Flutter phone APKs are required')
    specs, seen, names, sums = expected(), set(), set(), []
    for artifact in artifacts:
        if not isinstance(artifact, dict) or set(artifact) != FIELDS:
            raise ValueError('Invalid artifact fields')
        name, component = artifact['name'], artifact['component']
        if not isinstance(name, str) or not re.fullmatch(r'family-tv-(launcher|phone)-[0-9A-Za-z.+-]+\.apk', name) or name in names or component not in specs or component in seen:
            raise ValueError('Unsafe, duplicate or unknown artifact')
        if not re.fullmatch(r'[a-f0-9]{64}', artifact['sha256']) or not re.fullmatch(r'[a-f0-9]{64}', artifact['certificateSha256']):
            raise ValueError('Invalid public digest')
        if type(artifact['bytes']) is not int or not 0 < artifact['bytes'] <= 268435456:
            raise ValueError('Invalid artifact size')
        names.add(name); seen.add(component)
        path = Path(directory)/name
        if path.is_symlink() or not path.is_file() or path.stat().st_size != artifact['bytes'] or sha256(path) != artifact['sha256']:
            raise ValueError('Missing, changed or truncated artifact: '+name)
        for key, value in specs[component].items():
            if type(artifact[key]) is not type(value) or artifact[key] != value:
                raise ValueError('Manifest metadata mismatch: '+name)
        actual = inspector(path, sdk, specs[component]['minSdk'])
        if actual != {key: artifact[key] for key in actual} or set(actual) != set(specs[component]) | {'certificateSha256'}:
            raise ValueError('APK metadata/signature mismatch: '+name)
        sums.append(f"{artifact['sha256']}  {name}")
    if (Path(directory)/'SHA256SUMS').read_text().splitlines() != sums:
        raise ValueError('SHA256SUMS does not match the manifest')
    return names

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--android-sdk', required=True)
    args = parser.parse_args()
    try:
        path = args.directory/'release-manifest.json'
        if path.stat().st_size > 65536:
            raise ValueError('Oversized release manifest')
        names = verify(json.loads(path.read_text()), args.directory, args.android_sdk)
    except (ValueError, TypeError, KeyError, OSError, StopIteration, subprocess.SubprocessError) as error:
        parser.exit(1, f'Release verification failed: {error.__class__.__name__}\n')
    print('PASS: checksums, sizes, packages, SDKs, versions and signatures: '+', '.join(sorted(names)))

if __name__ == '__main__':
    main()
