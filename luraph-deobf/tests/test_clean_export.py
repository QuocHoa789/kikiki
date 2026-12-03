import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from clean_export import export_clean, remove_internal_markers


class PolishTests(unittest.TestCase):
    def test_multiline_strings_preserve_marker_like_data(self):
        source = ('--@1 2:4\nlocal text = [==[\n--@23 literal data\n]==]\n'
                  'local quoted = "first\\\n--@24 also literal"\n--@2 final marker')
        cleaned = remove_internal_markers(source)
        self.assertIn('--@23 literal data', cleaned)
        self.assertIn('--@24 also literal', cleaned)
        self.assertNotIn('--@1 2:4', cleaned)
        self.assertNotIn('--@2 final marker', cleaned)


@unittest.skipUnless(shutil.which('luau-ast') and shutil.which('luau'), 'Luau tools not installed')
class CleanExportTests(unittest.TestCase):
    def test_checked_output_executes_and_keeps_literal_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            parsed = {'status': 'finished', 'terminated': True,
                      'source': '--@1 marker\nlocal s = [=[\n--@12 keep\n]=]\nprint(s)\n'}
            report = export_clean(parsed, directory)
            self.assertTrue(report['generated'], report)
            self.assertFalse(report['complete_source_recovery'])
            result = subprocess.run(['luau', str(Path(directory) / 'clean.luau')],
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, '--@12 keep\n\n')

    def test_failed_rerun_removes_stale_clean_output(self):
        with tempfile.TemporaryDirectory() as directory:
            good = {'status': 'finished', 'terminated': True, 'source': 'print("ok")'}
            self.assertTrue(export_clean(good, directory)['generated'])
            bad = dict(good, source='local = syntax_error')
            report = export_clean(bad, directory)
            self.assertFalse(report['generated'])
            self.assertIn('syntax check failed', report['reason'])
            self.assertFalse(Path(directory, 'clean.luau').exists())
            report = export_clean(None, directory)
            self.assertFalse(report['generated'])
            self.assertIn('no observed source', report['reason'])

    def test_partial_execution_is_explicit(self):
        with tempfile.TemporaryDirectory() as directory:
            report = export_clean({'status': 'script error', 'terminated': True,
                                   'source': 'print("before error")'}, directory)
            self.assertTrue(report['generated'])
            self.assertFalse(report['execution_completed'])
            self.assertFalse(report['complete_source_recovery'])

    def test_runtime_pipeline_exports_all_six_stage_results(self):
        from runtime_deobf import run_runtime
        with tempfile.TemporaryDirectory() as directory:
            code = run_runtime(ROOT / 'tests/fixtures/capture_vm.luau', directory,
                               timeout=25, constant_rounds=1, clean=True)
            self.assertEqual(code, 0)
            report = json.loads(Path(directory, 'report.json').read_text())
            self.assertEqual(len(report['pipeline']), 6)
            self.assertTrue(report['pipeline'][3]['verified'])
            self.assertTrue(report['pipeline'][5]['syntax_valid'])
            self.assertTrue(report['stages']['clean_source']['generated'])
            self.assertFalse(report['complete_source_recovery'])
            self.assertTrue(Path(directory, 'clean.luau').exists())

    def test_clean_cli_implies_runtime_without_separate_flag(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'protected.lua'
            source.write_text('return({data=[=[LPH&' + '!!!!!' * 4 +
                              ']=],entry=function(self) return function(...)\n' +
                              (ROOT / 'tests/fixtures/capture_vm.luau').read_text() +
                              '\nend end}):entry()(...);\n')
            result = subprocess.run([sys.executable, str(ROOT / 'luraph_deobf.py'),
                                     str(source), str(root / 'out'), '--clean',
                                     '--runtime-timeout', '25'],
                                    capture_output=True, text=True, timeout=35)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            runtime = root / 'out/protected/runtime'
            report = json.loads((runtime / 'report.json').read_text())
            self.assertTrue(report['stages']['clean_source']['generated'])
            self.assertTrue((runtime / 'clean.luau').exists())
