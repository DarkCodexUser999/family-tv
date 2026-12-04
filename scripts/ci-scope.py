#!/usr/bin/env python3
"""Select required CI builds conservatively; unknown/missing history always builds."""
import argparse
import json
import re
import subprocess
from pathlib import PurePosixPath

DOC_ROOTS = {'README.md', 'AGENTS.md', 'CONTRIBUTING.md', 'SECURITY.md'}
DOC_SUFFIXES = {'.md', '.txt', '.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.pdf'}


def docs_only(paths):
    return bool(paths) and all(
        path in DOC_ROOTS or (
            path.startswith('docs/') and '..' not in PurePosixPath(path).parts
            and PurePosixPath(path).suffix.lower() in DOC_SUFFIXES
        ) for path in paths
    )


def changed_paths(event, payload, git=None):
    """Return None on ambiguity; no path list from event payload is trusted as complete."""
    if event == 'workflow_dispatch':
        return None
    try:
        if event == 'push':
            base, head = payload['before'], payload['after']
            merge = False
        elif event == 'pull_request':
            base, head = payload['pull_request']['base']['sha'], payload['pull_request']['head']['sha']
            merge = True
        else:
            return None
        if not all(isinstance(x, str) and re.fullmatch(r'[0-9a-f]{40}', x) and x != '0'*40 for x in (base, head)):
            return None
        run = git or subprocess.check_output
        args = ['git', 'diff', '--no-renames', '--name-only', '-z', base+'...'+head] if merge else ['git', 'diff', '--no-renames', '--name-only', '-z', base, head]
        output = run(args, stderr=subprocess.DEVNULL)
        return [x.decode('utf-8') for x in output.split(b'\0') if x]
    except (KeyError, TypeError, UnicodeError, subprocess.SubprocessError, OSError):
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--event', required=True)
    parser.add_argument('--event-file', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    try:
        with open(args.event_file) as file:
            payload = json.load(file)
        paths = changed_paths(args.event, payload)
    except (OSError, ValueError, TypeError):
        paths = None
    builds = paths is None or not docs_only(paths)
    with open(args.output, 'a') as output:
        output.write('builds='+str(builds).lower()+'\n')
    print('Full platform gates required.' if builds else 'Documentation/media-only change: platform builds intentionally not run.')


if __name__ == '__main__':
    main()
