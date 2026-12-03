import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.validate_samples import validate


class CorpusHashTests(unittest.TestCase):
    def test_tampered_sample_is_rejected_before_analysis(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'sample.lua').write_text('changed')
            (root / 'manifest.json').write_text(json.dumps({'samples': [{
                'repository': 'fixture', 'original_path': 'sample.lua',
                'sample': 'sample.lua', 'sha256': '0' * 64}]}))
            with patch('tools.validate_samples.analyze') as analyze:
                report = validate(root, root / 'out')
            analyze.assert_not_called()
            self.assertEqual(report['static_ok'], 0)
            self.assertIn('SHA-256 mismatch', report['results'][0]['error'])
            self.assertTrue((root / 'out/progress.json').is_file())


@unittest.skipUnless(shutil.which('luau-ast') and shutil.which('luau-compile'), 'Luau tools not installed')
class CorpusResumeTests(unittest.TestCase):
    def test_matching_exports_resume_without_unpacking_or_reexport(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = ('return({data=[=[LPH&' + '!!!!!' * 4 +
                      ']=],entry=function(self) return function(...)\n' +
                      (ROOT / 'tests/fixtures/native_vm.luau').read_text() +
                      '\nend end}):entry()(...);\n').encode()
            (root / 'sample.lua').write_bytes(source)
            (root / 'manifest.json').write_text(json.dumps({'samples': [{
                'repository': 'fixture', 'original_path': 'sample.lua', 'sample': 'sample.lua',
                'sha256': hashlib.sha256(source).hexdigest()}]}))
            first = validate(root, root / 'out', native=True)
            self.assertEqual(first['native_compile_ok'], 1, first)
            with patch('tools.validate_samples.analyze', side_effect=AssertionError('unnecessary unpack')), \
                    patch('src.native_export.export_native', side_effect=AssertionError('unnecessary export')):
                resumed = validate(root, root / 'out', native=True, resume=True)
            self.assertEqual(resumed['native_compile_ok'], 1, resumed)
            self.assertTrue(resumed['results'][0]['static_reused'])
            self.assertTrue(resumed['results'][0]['native_reused'])
            # A missing artifact must be regenerated after interruption.
            native = next((root / 'out').glob('*/native/native_loader.luau'))
            native.unlink()
            repaired = validate(root, root / 'out', native=True, resume=True)
            self.assertEqual(repaired['native_compile_ok'], 1, repaired)
            self.assertTrue(native.exists())
