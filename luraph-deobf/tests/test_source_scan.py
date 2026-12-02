import contextlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from source_scan import find_inline_loaders, payload_tokens, strip_payloads

spec = importlib.util.spec_from_file_location('static14', ROOT / 'luraph_deobf.py')
STATIC = importlib.util.module_from_spec(spec)
spec.loader.exec_module(STATIC)

BLOB = 'LPH&' + '!!!!!' * 4
LOADER = ('return({data=[=[' + BLOB + ']=],'
          'entry=function(self) return function(...) end;end}):entry()(...);')


class SourceScanTests(unittest.TestCase):
    def test_only_real_payload_strings_are_extracted(self):
        source = ('--[[' + BLOB + ']]\n--[=[ [[' + BLOB + ']] ]=]\n'
                  'local quoted="[[' + BLOB + ']]";'
                  'local interpolated=`[[' + BLOB + ']]`;'
                  'local art=[[not a payload]];local real=[==[' + BLOB + ']==];')
        self.assertEqual(STATIC.extract_payloads(source), [BLOB])
        stripped = strip_payloads(source)
        self.assertIn('local art=[[not a payload]]', stripped)
        self.assertIn('local quoted="[[' + BLOB + ']]"', stripped)
        self.assertTrue(stripped.endswith('local real=[[ /* bytecode payload */ ]];'))

    def test_lua_discards_only_first_long_string_newline(self):
        self.assertEqual(payload_tokens('[=[\r\n' + BLOB + ']=]')[0][1], BLOB)
        self.assertEqual(payload_tokens('[=[\n' + BLOB + ']=]')[0][1], BLOB)
        self.assertEqual(payload_tokens('[=[\n\n' + BLOB + ']=]'), [])

    def test_embedded_loader_offsets_and_scope_are_exact(self):
        source = 'print("before {}");\n' + LOADER + '\nreturn "after";'
        loaders = find_inline_loaders(source)
        self.assertEqual(len(loaders), 1)
        self.assertTrue(loaders[0]['embedded'])
        self.assertEqual(loaders[0]['source'], LOADER)
        self.assertEqual(source[loaders[0]['start']:loaders[0]['end']], LOADER)
        self.assertFalse(find_inline_loaders('-- header\n' + LOADER + '\n-- footer')[0]['embedded'])

    def test_embedded_vm_has_runtime_entry_and_no_decompression(self):
        for suffix in ('', '\nreturn "after";'):
            with self.subTest(suffix=suffix), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                source = root / 'joined.lua'
                source.write_text('print("before");\n' + LOADER + suffix)
                output = root / 'out'
                with mock.patch.object(STATIC, 'decompress') as decompress, \
                     mock.patch.object(STATIC, '_beautify_file'), contextlib.redirect_stdout(io.StringIO()):
                    report = STATIC.analyze(source, output)
                decompress.assert_not_called()
                self.assertEqual(report['status'], 'ok')
                self.assertEqual(report['scope'], 'embedded-loader')
                self.assertEqual(Path(report['runtime_source']).read_text(), LOADER)
                self.assertEqual((output / 'joined.bytecode0.bin').read_bytes(), b'\0' * 16)
                self.assertEqual(json.loads((output / 'static_report.json').read_text()), report)

    def test_failed_decode_does_not_renumber_other_payloads(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'inline.lua'
            source.write_text(LOADER.replace('data=', 'other=[=[' + BLOB + ']=],data='))
            with mock.patch.object(STATIC, 'b85_decode', side_effect=[ValueError('bad'), b'good']), \
                 mock.patch.object(STATIC, '_beautify_file'), contextlib.redirect_stdout(io.StringIO()):
                report = STATIC.analyze(source, root / 'out')
            self.assertEqual(report['status'], 'partial')
            self.assertFalse((root / 'out/inline.bytecode0.bin').exists())
            self.assertEqual((root / 'out/inline.bytecode1.bin').read_bytes(), b'good')

    def test_unterminated_literals_are_explicit_errors(self):
        for source in ('local a=[=[unfinished', 'local a="unfinished'):
            with self.subTest(source=source), self.assertRaises(ValueError):
                payload_tokens(source)

    def test_compression_native_artifacts_preserve_loader_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            source, out = Path(directory, 'input.lua'), Path(directory, 'out')
            source.write_text('local first=[[' + BLOB + ']];local second=[[' + BLOB + ']]')
            loader = b'local bytes="\xff\x80"\nreturn function(...) end'
            data = bytes(range(256))
            with mock.patch.object(STATIC, 'decompress', side_effect=[loader, data]), \
                 mock.patch.object(STATIC, '_beautify_file'), contextlib.redirect_stdout(io.StringIO()):
                report = STATIC.analyze(source, out)
            self.assertEqual(report['status'], 'ok')
            self.assertEqual(Path(report['native_source']).read_bytes(), loader)
            self.assertEqual(Path(report['native_bytecode']).read_bytes(), data)
            self.assertEqual(report['payloads'][0]['kind'], 'lua-source')

    def test_compression_native_artifacts_do_not_guess_missing_data(self):
        with tempfile.TemporaryDirectory() as directory:
            source, out = Path(directory, 'input.lua'), Path(directory, 'out')
            source.write_text('local first=[[' + BLOB + ']]')
            with mock.patch.object(STATIC, 'decompress', return_value=b'return function() end'), \
                 mock.patch.object(STATIC, '_beautify_file'), contextlib.redirect_stdout(io.StringIO()):
                report = STATIC.analyze(source, out)
            self.assertNotIn('native_source', report)
            self.assertIn('0 buffer(s)', report['native_unavailable_reason'])
