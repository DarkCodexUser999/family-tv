import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('ci_scope', ROOT/'scripts/ci-scope.py')
ci = importlib.util.module_from_spec(spec); spec.loader.exec_module(ci)


class ScopeTest(unittest.TestCase):
    def test_docs_and_media_only(self):
        self.assertTrue(ci.docs_only(['README.md', 'docs/SETUP.md', 'docs/media/demo.gif']))
        self.assertFalse(ci.docs_only([]))
        self.assertFalse(ci.docs_only(['docs/../mobile/lib/main.dart']))
        self.assertFalse(ci.docs_only(['docs/run.py']))

    def test_all_code_build_protocol_and_unknown_changes_require_builds(self):
        for path in ['mobile/ios/Runner/SceneDelegate.swift', 'mobile/lib/app.dart', 'mobile/test/status_test.dart',
                     'launcher/src/main/AndroidManifest.xml', 'protocol/openapi.yaml', 'tests/native-reader.swift',
                     'scripts/flutter.sh', '.github/workflows/checks.yml', '.gitignore', 'README']:
            with self.subTest(path=path):
                self.assertFalse(ci.docs_only(['docs/notes.md', path]))

    def test_manual_missing_invalid_and_initial_history_fail_closed(self):
        for event, payload in [('workflow_dispatch', {}), ('other', {}), ('push', {}),
                               ('push', {'before': '0'*40, 'after': 'a'*40}),
                               ('push', {'before': '--bad', 'after': 'a'*40}), ('pull_request', {})]:
            self.assertIsNone(ci.changed_paths(event, payload))
        def unavailable(*args, **kwargs): raise subprocess.CalledProcessError(1, args)
        self.assertIsNone(ci.changed_paths('push', {'before':'a'*40, 'after':'b'*40}, unavailable))

    def test_push_range_and_pull_request_merge_base(self):
        calls = []
        def git(args, **kwargs): calls.append(args); return b'docs/a.md\0mobile/ios/file.swift\0'
        self.assertEqual(ci.changed_paths('push', {'before':'a'*40, 'after':'b'*40}, git), ['docs/a.md', 'mobile/ios/file.swift'])
        self.assertEqual(calls[-1][-2:], ['a'*40, 'b'*40])
        ci.changed_paths('pull_request', {'pull_request': {'base':{'sha':'a'*40}, 'head':{'sha':'b'*40}}}, git)
        self.assertEqual(calls[-1][-1], 'a'*40+'...'+'b'*40)

    def test_real_git_doc_to_code_rename_and_deleted_code(self):
        with tempfile.TemporaryDirectory() as directory:
            def git(*args): return subprocess.check_output(['git', '-C', directory, *args], stderr=subprocess.DEVNULL)
            git('init'); git('config', 'user.name', 'Fixture'); git('config', 'user.email', 'fixture@example.invalid')
            root = Path(directory); (root/'README.md').write_text('docs')
            git('add', '.'); git('commit', '-m', 'docs'); base=git('rev-parse', 'HEAD').decode().strip()
            (root/'mobile').mkdir(); git('mv', 'README.md', 'mobile/file.dart'); git('commit', '-m', 'rename')
            head=git('rev-parse', 'HEAD').decode().strip()
            def scoped(args, **kwargs): return git(*args[1:])
            paths=ci.changed_paths('push', {'before':base, 'after':head}, scoped)
            self.assertEqual(set(paths), {'README.md','mobile/file.dart'}); self.assertFalse(ci.docs_only(paths))
            git('rm', 'mobile/file.dart'); git('commit', '-m', 'delete'); deleted=git('rev-parse', 'HEAD').decode().strip()
            self.assertFalse(ci.docs_only(ci.changed_paths('push', {'before':head,'after':deleted}, scoped)))

    def test_cli_broken_event_still_requires_builds(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory); (path/'event').write_text('not json')
            subprocess.run(['python3', str(ROOT/'scripts/ci-scope.py'), '--event','push', '--event-file',str(path/'event'), '--output',str(path/'output')], check=True, stdout=subprocess.DEVNULL)
            self.assertEqual((path/'output').read_text(), 'builds=true\n')

    def test_workflow_preserves_gates_and_safe_cache_allowlists(self):
        workflow=(ROOT/'.github/workflows/checks.yml').read_text()
        self.assertEqual(workflow.count("if: needs.scope.outputs.builds == 'true'"),3)
        for gate in ['sh tests/check-all.sh','sh scripts/check-mobile.sh','sh scripts/check-remote-interop.sh',
                     'sh scripts/flutter.sh build apk --release','build ios --simulator --debug --no-codesign',
                     'macos-15-intel','ab2912035e160d9cad6306df307576da6128ebdb']:
            self.assertIn(gate,workflow)
        for prohibited in ['path: ~/.gradle\n', 'path: ~/.android', 'path: ${{ github.workspace }}', 'continue-on-error: true']:
            self.assertNotIn(prohibited,workflow)
        self.assertIn("if: always()",workflow)
        self.assertIn('Platform builds were intentionally not run',workflow)
        self.assertIn('VALIDATION_SCOPE_RESULT',workflow)

        # GitHub rejects the whole workflow (no jobs run) if job-level env reads runner.*.
        self.assertNotRegex(workflow, r'(?m)^      [A-Z_]+: .*\$\{\{ *runner\.')

if __name__ == '__main__': unittest.main()
