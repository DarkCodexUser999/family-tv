import copy
import hashlib
import importlib.util
import tempfile
import unittest
from pathlib import Path
spec = importlib.util.spec_from_file_location('release', Path(__file__).resolve().parents[1]/'scripts/verify-release.py')
release = importlib.util.module_from_spec(spec); spec.loader.exec_module(release)

class ReleaseTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.manifest = {'schemaVersion': 1, 'tag': 'v0.3.0-rc.1', 'sourceCommit': 'a'*40, 'unverified': True, 'artifacts': []}
        for component, values in release.expected().items():
            name = f'family-tv-{component}-test.apk'; data = component.encode(); (self.root/name).write_bytes(data)
            self.manifest['artifacts'].append(dict(values, component=component, name=name, certificateSha256='b'*64, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data)))
        self.sums()
    def sums(self):
        (self.root/'SHA256SUMS').write_text(''.join(f"{a['sha256']}  {a['name']}\n" for a in self.manifest['artifacts']))
    def inspect(self, path, sdk, minimum):
        a = next(a for a in self.manifest['artifacts'] if a['name']==path.name)
        return {key:a[key] for key in release.expected()[a['component']]} | {'certificateSha256':a['certificateSha256']}
    def check(self, manifest=None, inspector=None):
        return release.verify(manifest or self.manifest, self.root, 'unused', inspector or self.inspect)
    def test_valid(self): self.assertEqual(len(self.check()), 2)
    def test_corrupt_truncated_missing(self):
        path=self.root/self.manifest['artifacts'][0]['name']; path.write_bytes(b'wrong')
        with self.assertRaises(ValueError): self.check()
        path.unlink()
        with self.assertRaises(ValueError): self.check()
    def test_bad_manifest(self):
        for change in [dict(unverified=False),dict(tag='v1.0.0'),dict(sourceCommit='bad'),dict(artifacts=[])]:
            with self.subTest(change=change),self.assertRaises(ValueError): self.check(dict(self.manifest,**change))
    def test_bad_artifact(self):
        for change in [dict(name='../outside.apk'),dict(component='legacy'),dict(package='wrong'),dict(versionCode=999),dict(minSdk=21),dict(bytes=True),dict(sha256='bad')]:
            value=copy.deepcopy(self.manifest);value['artifacts'][0].update(change)
            with self.subTest(change=change),self.assertRaises(ValueError): self.check(value)
    def test_duplicate(self):
        value=copy.deepcopy(self.manifest);value['artifacts'][1]=value['artifacts'][0]
        with self.assertRaises(ValueError): self.check(value)
    def test_changed_signature_and_checksum_list(self):
        def bad(*args): return self.inspect(*args) | {'certificateSha256':'c'*64}
        with self.assertRaises(ValueError): self.check(inspector=bad)
        (self.root/'SHA256SUMS').write_text('')
        with self.assertRaises(ValueError): self.check()
if __name__=='__main__': unittest.main()
