"""Integration tests on temporary copies; never edits the real save containers."""
import copy
import hashlib
from pathlib import Path
import shutil
import tempfile
import unittest
import zipfile
import editor as e


class EditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not e.DEFAULT_ROOT.is_dir():
            raise unittest.SkipTest('Local save fixtures are not bundled; place a test profile beside save_editor.')
        cls.paths = e.discover(e.DEFAULT_ROOT)
        cls.before = {p: hashlib.sha256(p.read_bytes()).digest()
                      for f in e.DEFAULT_ROOT.rglob('*') if f.is_file() for p in [f]}
        cls.documents = {p.parent.parent.name.split('~')[0]: e.Document(p) for p in cls.paths}

    @classmethod
    def tearDownClass(cls):
        after = {p: hashlib.sha256(p.read_bytes()).digest()
                 for p in e.DEFAULT_ROOT.rglob('*') if p.is_file()}
        if cls.before != after:
            raise AssertionError('Real save files changed during tests!')

    def test_all_local_containers(self):
        self.assertEqual(len(self.documents),18)
        self.assertEqual(sum(d.kind == 'story' for d in self.documents.values()),16)
        for d in self.documents.values():
            self.assertEqual(e.companion(d.raw),d.sidecar)
            self.assertEqual(e.encode(d.doc,d.kind,d.raw),d.raw)

    def test_story_edit_commit_backup_and_restore(self):
        source = self.documents['SARC0015']
        with tempfile.TemporaryDirectory(prefix='save-editor-test-') as tmp:
            tmp = Path(tmp)
            container = tmp / source.path.parent.parent.name
            version = container / source.path.parent.name
            shutil.copytree(source.path.parent,version)
            d = e.Document(version/'0')
            path,value = next((p,v) for p,v in e.leaves(d.doc) if type(v) is int)
            e.set_at(d.doc,path,value+1)
            target,backup = d.commit(tmp/'backups')
            saved = e.Document(target)
            self.assertEqual(e.get_at(saved.doc,path),value+1)
            self.assertEqual((version/'0').read_bytes(),source.raw)
            self.assertEqual(target.parent.name,'v1391')
            self.assertEqual((target.parent/'manifest').read_bytes(),(version/'manifest').read_bytes())
            with zipfile.ZipFile(backup) as z:
                self.assertEqual(z.read('0'),source.raw)
                self.assertEqual(z.read('1'),source.sidecar)
                old,kind,_ = e.decode(z.read('0'))
            saved.doc = old
            restored,_ = saved.commit(tmp/'backups')
            self.assertEqual(e.Document(restored).doc,source.doc)
            self.assertEqual(e.Document(restored).kind,kind)

    def test_settings_and_profile(self):
        for key in ['SettingsProfileSettings','Player']:
            source = self.documents[key]
            with tempfile.TemporaryDirectory(prefix='save-editor-test-') as tmp:
                tmp = Path(tmp)
                version = tmp/source.path.parent.parent.name/source.path.parent.name
                shutil.copytree(source.path.parent,version)
                d = e.Document(version/'0')
                if d.kind == 'settings':
                    path,value = next((p,v) for p,v in e.leaves(d.doc) if type(v) is bool)
                    e.set_at(d.doc,path,not value)
                else:
                    body = bytearray.fromhex(d.doc['RawProfileHex'])
                    body[-1] ^= 1
                    d.doc['RawProfileHex'] = body.hex(' ')
                target,_ = d.commit(tmp/'backups')
                self.assertEqual(e.Document(target).doc,d.doc)
                self.assertEqual((version/'0').read_bytes(),source.raw)

    def test_corruption_refused(self):
        raw = bytearray(self.documents['SARC0015'].raw)
        raw[500] ^= 1
        with self.assertRaises(ValueError):
            e.decode(bytes(raw))

    def test_external_change_refused(self):
        source = self.documents['SettingsProfileSettings']
        with tempfile.TemporaryDirectory(prefix='save-editor-test-') as tmp:
            tmp = Path(tmp)
            version = tmp/source.path.parent.parent.name/source.path.parent.name
            shutil.copytree(source.path.parent,version)
            d = e.Document(version/'0')
            path,value = next((p,v) for p,v in e.leaves(d.doc) if type(v) is bool)
            e.set_at(d.doc,path,not value)
            (version/'1').write_bytes(b'changed externally')
            with self.assertRaises(ValueError):
                d.commit(tmp/'backups')
            self.assertEqual(len(e.versions(version.parent)),1)

    def test_types_and_schema(self):
        for text in ['NaN','Infinity','-Infinity']:
            with self.assertRaises(ValueError):
                e.loads(text)
        for a,b in [(True,1),(1,True),({'a':1},{'b':1}),([1],[1,2])]:
            with self.assertRaises(ValueError):
                e.validate_schema(a,b)
        e.validate_schema({'a':[1,False]},{'a':[2,True]})



if __name__ == '__main__':
    unittest.main(verbosity=2)
