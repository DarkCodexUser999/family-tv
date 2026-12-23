#!/usr/bin/env python3
"""Stage prebuilt signed APKs atomically. Never builds, signs, installs or publishes."""
import argparse
import ctypes
import errno
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

spec = importlib.util.spec_from_file_location('verify_release', Path(__file__).with_name('verify-release.py'))
verifier = importlib.util.module_from_spec(spec); spec.loader.exec_module(verifier)
APPLICATION_INPUTS = ['launcher/src/main', 'launcher/libs', 'shared/src/main', 'launcher/build.gradle', 'settings.gradle', 'build-launcher.sh',
                      'mobile/lib', 'mobile/assets', 'mobile/android', 'mobile/ios',
                      'mobile/pubspec.yaml', 'mobile/pubspec.lock', 'mobile/.metadata', 'scripts/build-mobile.sh', 'scripts/flutter.sh']


def source_commit(value):
    if not isinstance(value, str) or not re.fullmatch(r'[a-f0-9]{40}', value):
        raise ValueError('Supply a complete source commit SHA')
    actual = subprocess.check_output(['git', 'rev-parse', '--verify', value+'^{commit}'], cwd=verifier.ROOT, text=True).strip()
    if actual != value:
        raise ValueError('Source must identify a commit')
    subprocess.run(['git', 'diff', '--quiet', value, '--', *APPLICATION_INPUTS], cwd=verifier.ROOT, check=True)
    untracked = subprocess.check_output(['git', 'ls-files', '--others', '--exclude-standard', '-z', '--', *APPLICATION_INPUTS], cwd=verifier.ROOT)
    if untracked:
        raise ValueError('Application inputs contain uncommitted files')
    return value


def rename_exclusive(source, destination):
    """Atomic no-clobber directory publication; fail closed on unsupported hosts."""
    libc = ctypes.CDLL(None, use_errno=True)
    if sys.platform == 'darwin':
        function = libc.renamex_np
        function.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint]
        result = function(os.fsencode(source), os.fsencode(destination), 0x00000004)  # RENAME_EXCL
    elif sys.platform.startswith('linux') and hasattr(libc, 'renameat2'):
        function = libc.renameat2
        function.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
        result = function(-100, os.fsencode(source), -100, os.fsencode(destination), 1)  # RENAME_NOREPLACE
    else:
        raise OSError(errno.ENOTSUP, 'Exclusive atomic directory rename unavailable')
    if result != 0:
        number = ctypes.get_errno()
        raise OSError(number, os.strerror(number), str(destination))


def package(launcher, phone, output, sdk, commit, previous=None, dry_run=False,
            inspector=verifier.inspect_apk, validate_source=source_commit, publish=rename_exclusive):
    commit = validate_source(commit)
    output = Path(output).absolute()
    if output.exists() or output.is_symlink() or not output.parent.is_dir():
        raise ValueError('Output must be a new directory in an existing parent')
    if previous is not None:
        previous = verifier.certificate_pins(previous)
    specs, artifacts = verifier.expected(), []
    sources = {'launcher': Path(launcher), 'phone': Path(phone)}
    for component, source in sources.items():
        if source.is_symlink() or not source.is_file() or not 0 < source.stat().st_size <= verifier.MAX_BYTES:
            raise ValueError('Missing, linked, empty or oversized input APK')
        actual = inspector(source, sdk, specs[component]['minSdk'])
        if not isinstance(actual, dict) or set(actual) != verifier.METADATA or any(actual[k] != v for k, v in specs[component].items()):
            raise ValueError('Input APK metadata mismatch: '+component)
        if previous is not None and previous[component] != actual['certificateSha256']:
            raise ValueError('Signing certificate changed: '+component)
        artifacts.append(dict(actual, component=component, name=f"family-tv-{component}-{specs[component]['versionName']}.apk",
                              sha256=verifier.sha256(source), bytes=source.stat().st_size))
    manifest = {'schemaVersion': 1, 'tag': 'v'+specs['phone']['versionName'], 'sourceCommit': commit,
                'unverified': True, 'artifacts': artifacts}
    if not re.fullmatch(r'v\d+\.\d+\.\d+-rc\.\d+', manifest['tag']):
        raise ValueError('Only explicitly unverified RC versions can be packaged')
    if dry_run:
        return manifest
    stage = Path(tempfile.mkdtemp(prefix='.'+output.name+'.staging-', dir=output.parent))
    try:
        for artifact in artifacts:
            shutil.copyfile(sources[artifact['component']], stage/artifact['name'])
        (stage/'release-manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
        (stage/'SHA256SUMS').write_text(''.join(f"{a['sha256']}  {a['name']}\n" for a in artifacts))
        provenance = {'sourceCommit': commit, 'applicationInputsMatchCheckout': True,
                      'sourceAttribution': 'operator-supplied; package checks do not prove a reproducible build',
                      'certificateContinuity': 'checked against supplied pins' if previous is not None else 'not checked',
                      'artifactSha256': {a['component']: a['sha256'] for a in artifacts}}
        (stage/'BUILD_PROVENANCE.json').write_text(json.dumps(provenance, indent=2)+'\n')
        verifier.verify(manifest, stage, sdk, inspector=inspector, previous=previous)
        # Recheck source attribution and flush every completed file before exposing the directory.
        validate_source(commit)
        for file in stage.iterdir():
            with file.open('rb') as stream:
                os.fsync(stream.fileno())
        publish(stage, output)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--launcher', required=True, type=Path)
    parser.add_argument('--phone', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--android-sdk', required=True)
    parser.add_argument('--source-commit', required=True, help='Explicit operator attribution; application inputs must match this commit')
    parser.add_argument('--previous-certificates', type=Path, help='Trusted JSON with both launcher and phone public certificate digests')
    parser.add_argument('--dry-run', action='store_true', help='Inspect/hash inputs without writing output')
    args = parser.parse_args()
    try:
        previous = None if args.previous_certificates is None else verifier.load_json(args.previous_certificates)
        manifest = package(args.launcher, args.phone, args.output, args.android_sdk, args.source_commit, previous, args.dry_run)
    except (ValueError, TypeError, KeyError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f'Packaging refused: {error.__class__.__name__}\n')
    print(('DRY RUN: verified prebuilt inputs for ' if args.dry_run else 'Packaged and verified ')+manifest['tag'])
    print('No build, signing, install or publication performed. Source attribution is operator-supplied.')
    if previous is None:
        print('Certificate continuity NOT checked; supply trusted --previous-certificates before distribution.')

if __name__ == '__main__':
    main()
