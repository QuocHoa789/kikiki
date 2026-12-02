import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
BLOB = 'LPH&' + '!!!!!' * 4


@unittest.skipUnless(shutil.which('luau') and shutil.which('luau-ast'), 'Luau tools not installed')
class NativeCliTests(unittest.TestCase):
    def inline_source(self, content=None):
        content = content if content is not None else (ROOT / 'tests/fixtures/native_vm.luau').read_text()
        return ('return({data=[=[' + BLOB + ']=],entry=function(self) return function(...)\n' +
                content + '\nend end}):entry()(...);\n')

    def cli(self, source, output, *args):
        return subprocess.run([sys.executable, str(ROOT / 'luraph_deobf.py'), str(source), str(output),
                               '--native-max-opcode', '4', *args],
                              capture_output=True, text=True, timeout=30)

    def test_cli_exports_and_validates_without_explicit_native_flag(self):
        with tempfile.TemporaryDirectory() as directory:
            source, output = Path(directory, 'input.lua'), Path(directory, 'out')
            source.write_text(self.inline_source())
            result = self.cli(source, output, '--native-validate')
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            native = output / 'input/native'
            status = json.loads((native / 'native_status.json').read_text())
            self.assertEqual(status['status'], 'validated')
            self.assertTrue(status['execution_completed'])
            checked = json.loads((native / 'native_validation.json').read_text())
            self.assertTrue(checked['passed'], checked)
            executed = subprocess.run(['luau', str(native / 'native_loader.luau')],
                                      capture_output=True, text=True, timeout=15)
            self.assertEqual(executed.returncode, 0, executed.stderr)
            self.assertIn('NATIVE_VM_OK', executed.stdout)

    def test_unsupported_export_has_error_status_and_nonzero_exit(self):
        with tempfile.TemporaryDirectory() as directory:
            source, output = Path(directory, 'input.lua'), Path(directory, 'out')
            source.write_text(self.inline_source('return 1'))
            result = self.cli(source, output, '--native')
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            native = output / 'input/native'
            self.assertFalse((native / 'native_loader.luau').exists())
            status = json.loads((native / 'native_status.json').read_text())
            self.assertEqual(status['status'], 'error')
            self.assertIn('unambiguous VM dispatch', status['error'])

    def test_directory_outputs_do_not_overwrite_names_or_reprocess_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('a/script.lua', 'b/script.lua', 'b/script.luau'):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(self.inline_source())
            output = root / 'output'
            for _ in range(2):
                result = self.cli(root, output, '--native')
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                statuses = list(output.rglob('native_status.json'))
                self.assertEqual(len(statuses), 3)
            for name in ('a/script', 'b/script.lua', 'b/script.luau'):
                self.assertTrue((output / name / 'native/native_loader.luau').is_file())

    def test_cli_rejects_invalid_native_limits_before_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            source, output = Path(directory, 'input.lua'), Path(directory, 'out')
            source.write_text(self.inline_source())
            for args in (('--native-max-opcode', '-1'), ('--native-max-opcode', '1024'),
                         ('--native-timeout', '0'), ('--native-timeout', 'nan')):
                with self.subTest(args=args):
                    result = self.cli(source, output, '--native', *args)
                    self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                    self.assertFalse(output.exists())
