import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build_runtime
import parse_envlog
from runtime_deobf import behavioral_source, mapping_source, run_runtime
from src.maker_capture import chunk_key
from runtime_bridge import RuntimeSession, export_protos, merge_fetch, pending_constants
from runtime_hooks import instrument


class ProtocolTests(unittest.TestCase):
    def test_binary_source_and_carriage_returns_use_lossless_literals(self):
        self.assertEqual(build_runtime.lua_bytes(b'\x80\xff\r\n'), '"\\128\\255\\013\\010"')
        self.assertTrue(build_runtime.lua_bytes(b'print("ok")').startswith('[['))

    def test_lift_source_prefers_proved_chunk_maker_over_wrapper_bootstrap(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            chunk = directory / 'chunk.lua'
            raw = b'local stage2 = 1'
            chunk.write_bytes(raw)
            manifest = {'main': {'dispatches': [{}]}, 'chunks': {
                chunk_key(raw): {'dispatches': [{}], 'makers': [{}]}}}
            source = directory / 'wrapper.lua'
            selected = mapping_source(source, [chunk, chunk], manifest, directory)
            self.assertEqual(selected.read_bytes(), raw)

    def test_lift_source_does_not_guess_between_proved_chunks(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            chunks, metadata = [], {}
            for index in range(2):
                raw = ('local stage2 = %d' % index).encode()
                path = directory / ('chunk%d.lua' % index)
                path.write_bytes(raw)
                chunks.append(path)
                metadata[chunk_key(raw)] = {'dispatches': [{}], 'makers': [{}]}
            self.assertIsNone(mapping_source(directory / 'wrapper.lua', chunks,
                                            {'main': {}, 'chunks': metadata}, directory))

    def test_polish_removes_internal_markers(self):
        result = behavioral_source({'header': '-- run status: finished', 'source': '--@1 2:4\nprint(1)\n'})
        self.assertNotIn('--@', result)
        self.assertIn('print(1)', result)
    def test_strings_and_protocol_are_separate(self):
        text = ('noise\n\0ENVLOG-BEGIN\n\0PROTOS {"protos":{},"tables":{}}\n'
                '-- run status: finished\n-- 1 statements recorded in 0.01s\n\n'
                '-- source comment\nprint("ok")\n\0ENVLOG-STRINGS\n"secret"\n\0ENVLOG-END\n')
        result = parse_envlog.parse(text)
        self.assertEqual(result['strings'], ['"secret"'])
        self.assertEqual(result['source'], '-- source comment\nprint("ok")\n')
        self.assertEqual(result['statements'], 1)
        self.assertEqual(result['metadata']['PROTOS']['protos'], {})
        self.assertNotIn('\0', result['source'])

    def test_multiple_live_blocks(self):
        text = '\0ENVLOG-BEGIN\n\0FETCH {"values":[]}\n\0ENVLOG-END\n' * 2
        self.assertEqual(len(parse_envlog.parse_blocks(text)), 2)
        self.assertEqual(parse_envlog.parse(text)['source'], '')

    def test_truncated_result_is_explicit(self):
        result = parse_envlog.parse('\0ENVLOG-BEGIN\n-- run status: script error\n\nprint(1)')
        self.assertFalse(result['terminated'])


@unittest.skipUnless(shutil.which('luau-ast') and shutil.which('luau'), 'Luau tools not installed')
class AstAndLiveTests(unittest.TestCase):
    def test_instrumented_loadstring_chunk(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            chunk = (ROOT / 'tests/fixtures/capture_vm.luau').read_text() + '\n--' + 'x' * 4200
            chunk_path = directory / 'stage2.lua'
            chunk_path.write_text(chunk)
            wrapper = directory / 'wrapper.lua'
            wrapper.write_text('return assert(loadstring(' + build_runtime.lua_str(chunk) + '))()')
            combined = directory / 'combined.luau'
            manifest = build_runtime.build(wrapper, combined, ['serve=true', 'time_budget=5'], chunk_paths=[chunk_path])
            self.assertEqual(len(manifest['chunks']), 1)
            checked = subprocess.run(['luau-ast', str(combined)], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=10)
            self.assertEqual(checked.returncode, 0, checked.stderr)
            session = RuntimeSession(shutil.which('luau'), combined)
            try:
                result = session.start(15)
                self.assertEqual(result['status'], 'finished')
                self.assertEqual(len(result['metadata']['PROTOS']['protos']), 1)
                self.assertIn('print("hello")', result['source'])
            finally:
                session.close()

    def test_runtime_driver_reports_and_exports(self):
        with tempfile.TemporaryDirectory() as directory:
            code = run_runtime(ROOT / 'tests/fixtures/capture_vm.luau', directory, timeout=15, constant_rounds=1)
            self.assertEqual(code, 0)
            report = json.loads(Path(directory, 'report.json').read_text())
            self.assertFalse(report['complete_source_recovery'])
            self.assertTrue(report['stages']['ssa']['implemented'])
            self.assertTrue(report['stages']['ssa']['generated'])
            self.assertTrue(report['stages']['ssa']['verified'])
            self.assertEqual(report['constant_rounds'][0]['decoded'], 2)
            self.assertTrue(report['stages']['behavioral_source']['syntax_valid'])
            self.assertNotIn('--@', Path(directory, 'source.luau').read_text())
            self.assertTrue(Path(directory, 'protos.json').exists())

    def test_ast_hooks_compile_and_preserve_literals(self):
        source = ('local text="while true do é" -- while true do\n'
                  'while false do print(text) end\nrepeat break until true\n').encode()
        patched, manifest = instrument(source)
        self.assertIn('"while true do é"'.encode(), patched)
        self.assertEqual(manifest['loop_guards'], 2)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'hooked.luau'
            path.write_bytes(patched)
            result = subprocess.run(['luau-ast', str(path)], capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_native_repl_capture_and_lazy_decryption(self):
        with tempfile.TemporaryDirectory() as directory:
            combined = Path(directory) / 'combined.luau'
            manifest = build_runtime.build(ROOT / 'tests/fixtures/capture_vm.luau', combined,
                                          ['serve=true', 'heartbeat=2', 'time_budget=5'])
            self.assertEqual(len(manifest['main']['dispatches']), 1)
            session = RuntimeSession(shutil.which('luau'), combined)
            try:
                result = session.start(15)
                self.assertEqual(result['status'], 'finished')
                self.assertIn('print("hello")', result['source'])
                graph = result['metadata']['PROTOS']
                self.assertEqual(len(graph['protos']), 1)
                requests = pending_constants(graph, manifest['main']['dispatches'], set())
                self.assertEqual(requests, ['1,K,2', '1,K,3'])
                reply = session.fetch(requests, 10)
                decoded = merge_fetch(graph, reply['metadata']['FETCH'], requests)
                self.assertEqual(decoded, 2)
                exported = export_protos(graph, result['metadata']['LPH_TRACE'], directory)
                self.assertEqual(exported['protos']['1']['K']['2'], 'decoded-2')
                self.assertEqual(exported['ptraces']['1'], [1, 2, 3])
                self.assertTrue(Path(directory, 'protos.json').is_file())
            finally:
                session.close()


if __name__ == '__main__':
    unittest.main()
