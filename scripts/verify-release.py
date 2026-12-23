#!/usr/bin/env python3
"""Verify prerelease files; never installs, changes devices or reads private keys."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {'name', 'component', 'package', 'versionName', 'versionCode', 'minSdk', 'targetSdk', 'certificateSha256', 'sha256', 'bytes'}
METADATA = {'package', 'versionName', 'versionCode', 'minSdk', 'targetSdk', 'certificateSha256'}
MAX_BYTES = 268435456


def load_json(path, limit=65536):
    """Bounded, duplicate-free metadata. Symlinked download metadata is not accepted."""
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > limit:
        raise ValueError('Missing, linked or oversized JSON metadata')
    def unique(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise ValueError('Duplicate JSON field')
            value[key] = item
        return value
    return json.loads(path.read_text(), object_pairs_hook=unique)


def expected():
    tv = dict(line.split('=', 1) for line in subprocess.check_output(
        ['sh', str(ROOT/'build-launcher.sh'), '--print-config'], text=True).splitlines())
    version = re.search(r'^version: (\S+)\+(\d+)$', (ROOT/'mobile/pubspec.yaml').read_text(), re.M)
    if version is None:
        raise ValueError('Missing phone version')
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
    text = subprocess.check_output([str(tools/'aapt2'), 'dump', 'badging', str(path)], text=True, stderr=subprocess.DEVNULL, timeout=30)
    package = next((line for line in text.splitlines() if line.startswith('package: ')), '')
    def match(pattern, value):
        result = re.search(pattern, value, re.M)
        if result is None:
            raise ValueError('Missing APK metadata')
        return result[1]
    def field(name):
        return match(rf"\b{name}='([^']+)'", package)
    cert = subprocess.check_output(['bash', str(tools/'apksigner'), 'verify', '--min-sdk-version', str(minimum), '--print-certs', str(path)], text=True, stderr=subprocess.DEVNULL, timeout=30)
    digests = re.findall(r'Signer #\d+ certificate SHA-256 digest: ([a-f0-9]{64})', cert)
    if len(digests) != 1:
        raise ValueError('Expected exactly one verified signing certificate')
    return {'package': field('name'), 'versionName': field('versionName'), 'versionCode': int(field('versionCode')),
            'minSdk': int(match(r"^(?:minSdkVersion|sdkVersion):\s*'(\d+)'", text)),
            'targetSdk': int(match(r"^targetSdkVersion:\s*'(\d+)'", text)), 'certificateSha256': digests[0]}


def certificate_pins(value):
    if not isinstance(value, dict) or set(value) != {'launcher', 'phone'} or any(
            not isinstance(pin, str) or not re.fullmatch(r'[a-f0-9]{64}', pin) for pin in value.values()):
        raise ValueError('Previous certificates must pin both launcher and phone')
    return value


def verify(manifest, directory, sdk, inspector=inspect_apk, previous=None):
    if not isinstance(manifest, dict) or set(manifest) != {'schemaVersion', 'tag', 'sourceCommit', 'unverified', 'artifacts'} or type(manifest['schemaVersion']) is not int or manifest['schemaVersion'] != 1 or manifest['unverified'] is not True:
        raise ValueError('Manifest must explicitly identify an unverified prerelease')
    if not isinstance(manifest['tag'], str) or not re.fullmatch(r'v\d+\.\d+\.\d+-rc\.\d+', manifest['tag']) or not isinstance(manifest['sourceCommit'], str) or not re.fullmatch(r'[a-f0-9]{40}', manifest['sourceCommit']):
        raise ValueError('Invalid release tag or source commit')
    artifacts = manifest['artifacts']
    if not isinstance(artifacts, list) or len(artifacts) != 2:
        raise ValueError('Exactly the launcher and Flutter phone APKs are required')
    specs, seen, names, sums = expected(), set(), set(), []
    if manifest['tag'] != 'v'+specs['phone']['versionName']:
        raise ValueError('Release tag does not match this checkout')
    if previous is not None:
        previous = certificate_pins(previous)
    for artifact in artifacts:
        if not isinstance(artifact, dict) or set(artifact) != FIELDS:
            raise ValueError('Invalid artifact fields')
        name, component = artifact['name'], artifact['component']
        if not isinstance(name, str) or not isinstance(component, str) or component not in specs or component in seen or name in names or name != f"family-tv-{component}-{specs[component]['versionName']}.apk":
            raise ValueError('Unsafe, duplicate or unknown artifact')
        if any(not isinstance(artifact[k], str) or not re.fullmatch(r'[a-f0-9]{64}', artifact[k]) for k in ['sha256', 'certificateSha256']):
            raise ValueError('Invalid public digest')
        if type(artifact['bytes']) is not int or not 0 < artifact['bytes'] <= MAX_BYTES:
            raise ValueError('Invalid artifact size')
        names.add(name); seen.add(component)
        path = Path(directory)/name
        if path.is_symlink() or not path.is_file() or path.stat().st_size != artifact['bytes'] or sha256(path) != artifact['sha256']:
            raise ValueError('Missing, changed or truncated artifact: '+name)
        for key, value in specs[component].items():
            if type(artifact[key]) is not type(value) or artifact[key] != value:
                raise ValueError('Manifest metadata mismatch: '+name)
        actual = inspector(path, sdk, specs[component]['minSdk'])
        if not isinstance(actual, dict) or set(actual) != METADATA or any(actual[k] != artifact[k] for k in METADATA):
            raise ValueError('APK metadata/signature mismatch: '+name)
        if previous is not None and actual['certificateSha256'] != previous[component]:
            raise ValueError('Signing certificate changed: '+component)
        sums.append(f"{artifact['sha256']}  {name}")
    checksums = Path(directory)/'SHA256SUMS'
    if checksums.is_symlink() or not checksums.is_file() or checksums.stat().st_size > 4096 or checksums.read_text().splitlines() != sums:
        raise ValueError('SHA256SUMS does not match the manifest')
    return names


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--android-sdk', required=True)
    parser.add_argument('--previous-certificates', type=Path, help='Trusted JSON mapping launcher/phone to known public certificate SHA-256 digests')
    args = parser.parse_args()
    try:
        pins = None if args.previous_certificates is None else load_json(args.previous_certificates)
        names = verify(load_json(args.directory/'release-manifest.json'), args.directory, args.android_sdk, previous=pins)
    except (ValueError, TypeError, KeyError, OSError, StopIteration, subprocess.SubprocessError) as error:
        parser.exit(1, f'Release verification failed: {error.__class__.__name__}\n')
    print('PASS: checksums, sizes, packages, SDKs, versions and signatures: '+', '.join(sorted(names)))

if __name__ == '__main__':
    main()
