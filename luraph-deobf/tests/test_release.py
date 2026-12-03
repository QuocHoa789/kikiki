import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from package_release import build_release


class ReleaseTests(unittest.TestCase):
    def test_release_is_reproducible_and_contains_all_dependencies(self):
        with tempfile.TemporaryDirectory() as directory:
            first, second = Path(directory, 'first.zip'), Path(directory, 'second.zip')
            a, b = build_release(first), build_release(second)
            self.assertEqual(a['sha256'], b['sha256'])
            self.assertEqual(a['sha256'], hashlib.sha256(first.read_bytes()).hexdigest())
            self.assertIn(a['sha256'], first.with_suffix('.zip.sha256').read_text())
            with zipfile.ZipFile(first) as archive:
                manifest = json.loads(archive.read('luraph-deobf/MANIFEST.sha256.json'))
                for path in ('src/structured_handlers.py', 'src/specialize_dispatch.py', 'src/lift.py',
                             'src/ssa.py', 'src/register_ir.py', 'tests/test_ssa.py',
                             'src/guarded_flow.py', 'tests/test_guarded_flow.py',
                             'src/native_export.py', 'runtime_hooks.py', 'tests/test_native_cli.py',
                             'tests/fixtures/native_vm.luau', 'runtime/capture14.luau',
                              'tests/fixtures/capture_vm.luau', 'VERSION',
                              'clean_export.py', 'tests/test_clean_export.py',
                              'tools/collect_samples.py', 'tools/validate_samples.py',
                              'tools/publish_release.py', 'tests/test_publish_release.py'):
                    self.assertIn(path, manifest)
                self.assertFalse(any('__pycache__' in name or 'validation-v' in name or '/samples/' in name
                                     for name in archive.namelist()))
                for path, digest in manifest.items():
                    self.assertEqual(hashlib.sha256(archive.read('luraph-deobf/' + path)).hexdigest(), digest)
            with self.assertRaises(FileExistsError):
                build_release(first)

    def test_cli_version(self):
        result = subprocess.run([sys.executable, str(ROOT / 'luraph_deobf.py'), '--version'],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn((ROOT / 'VERSION').read_text().strip(), result.stdout)

    def test_cli_rejects_missing_and_empty_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            for path in (Path(directory), Path(directory, 'missing.lua')):
                result = subprocess.run([sys.executable, str(ROOT / 'luraph_deobf.py'), str(path)],
                                        capture_output=True, text=True, timeout=10)
                self.assertEqual(result.returncode, 2)
                self.assertIn('input', result.stderr)
