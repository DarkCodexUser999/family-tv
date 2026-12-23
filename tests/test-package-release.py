import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('packager', Path(__file__).resolve().parents[1]/'scripts/package-release.py')
packager = importlib.util.module_from_spec(spec); spec.loader.exec_module(packager)


class PackageTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name); self.output = self.root/'published'
        self.inputs = {}
        for component in ['launcher', 'phone']:
            self.inputs[component] = self.root/(component+'.apk')
            self.inputs[component].write_bytes(component.encode())
        self.pins = {'launcher':'b'*64, 'phone':'b'*64}
    def inspect(self, path, sdk, minimum):
        component = 'launcher' if 'launcher' in path.name else 'phone'
        return packager.verifier.expected()[component] | {'certificateSha256':'b'*64}
    def run_package(self, **changes):
        values = dict(launcher=self.inputs['launcher'], phone=self.inputs['phone'], output=self.output,
                      sdk='unused', commit='a'*40, previous=self.pins, inspector=self.inspect,
                      validate_source=lambda commit: commit)
        values.update(changes)
        return packager.package(**values)
    def assert_no_partial(self):
        self.assertFalse(self.output.exists())
        self.assertFalse(list(self.root.glob('.published.staging-*')))
    def test_atomic_complete_package_and_explicit_provenance(self):
        manifest = self.run_package()
        self.assertEqual(packager.verifier.load_json(self.output/'release-manifest.json'), manifest)
        packager.verifier.verify(manifest, self.output, 'unused', self.inspect, self.pins)
        evidence = json.loads((self.output/'BUILD_PROVENANCE.json').read_text())
        self.assertIn('operator-supplied', evidence['sourceAttribution'])
        self.assertEqual(evidence['certificateContinuity'], 'checked against supplied pins')
        self.assertEqual(len(list(self.output.iterdir())), 5)
    def test_dry_run_has_no_output_or_stage(self):
        manifest = self.run_package(dry_run=True)
        self.assertTrue(manifest['unverified']); self.assert_no_partial()
    def test_existing_and_racing_directory_are_never_overwritten(self):
        self.output.mkdir(); marker=self.output/'owner-file'; marker.write_text('keep')
        with self.assertRaises(ValueError): self.run_package()
        self.assertEqual(marker.read_text(), 'keep')
        marker.unlink(); self.output.rmdir()
        def race(source, target):
            target.mkdir(); (target/'owner-file').write_text('keep')
            packager.rename_exclusive(source, target)
        with self.assertRaises(OSError): self.run_package(publish=race)
        self.assertEqual((self.output/'owner-file').read_text(), 'keep')
        self.assertFalse(list(self.root.glob('.published.staging-*')))
    def test_missing_linked_or_empty_input_is_rejected(self):
        self.inputs['phone'].unlink()
        with self.assertRaises(ValueError): self.run_package()
        self.inputs['phone'].symlink_to(self.inputs['launcher'])
        with self.assertRaises(ValueError): self.run_package()
        self.inputs['phone'].unlink(); self.inputs['phone'].touch()
        with self.assertRaises(ValueError): self.run_package()
        self.assert_no_partial()
    def test_changed_certificate_and_partial_pins_are_rejected(self):
        for pins in [{'launcher':'c'*64, 'phone':'b'*64}, {'launcher':'b'*64}]:
            with self.subTest(pins=pins), self.assertRaises(ValueError): self.run_package(previous=pins)
        self.assert_no_partial()
    def test_wrong_package_is_rejected(self):
        def wrong(*args): return self.inspect(*args) | {'package':'other.package'}
        with self.assertRaises(ValueError): self.run_package(inspector=wrong)
        self.assert_no_partial()
    def test_source_validation_failure_never_creates_stage(self):
        def wrong(_): raise ValueError('uncommitted application inputs')
        with self.assertRaises(ValueError): self.run_package(validate_source=wrong)
        self.assert_no_partial()
    def test_failed_postcopy_signature_check_removes_own_stage(self):
        count = [0]
        def fail(*args):
            count[0] += 1
            if count[0] == 3: raise ValueError('staged signature invalid')
            return self.inspect(*args)
        with self.assertRaises(ValueError): self.run_package(inspector=fail)
        self.assert_no_partial()
    def test_interrupted_or_changed_copy_leaves_no_output(self):
        original = packager.shutil.copyfile
        def corrupt(source, target):
            original(source, target); Path(target).write_bytes(b'bad')
        with patch.object(packager.shutil, 'copyfile', corrupt), self.assertRaises(ValueError): self.run_package()
        self.assert_no_partial()
    def test_second_source_check_prevents_publication(self):
        calls = [0]
        def change(commit):
            calls[0] += 1
            if calls[0] > 1: raise ValueError('inputs changed during staging')
            return commit
        with self.assertRaises(ValueError): self.run_package(validate_source=change)
        self.assert_no_partial()
    def test_no_pins_is_explicitly_recorded_not_claimed(self):
        self.run_package(previous=None)
        evidence=json.loads((self.output/'BUILD_PROVENANCE.json').read_text())
        self.assertEqual(evidence['certificateContinuity'], 'not checked')


if __name__ == '__main__': unittest.main()
