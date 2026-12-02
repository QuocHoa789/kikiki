from pathlib import Path
import sys
import unittest
import shutil
import subprocess
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from control_flow import build_cfg
from dump_log import parse_log, parse_value
import make_runner


class DumpTests(unittest.TestCase):
    def test_buffer_hook_preserves_strings_comments_and_object_fields(self):
        source = ('-- buffer\n--[=[ buffer ]=]\nlocal a="buffer";local b=\'buffer\';'
                  'local c=[==[buffer ]=] buffer]==];'
                  'local d=object . buffer;local e=object:buffer();local real=buffer;')
        patched, count = make_runner.replace_buffer_library(source)
        self.assertEqual(count, 1)
        self.assertEqual(patched, source[:-len('buffer;')] + 'BUFLOG;')

    @unittest.skipUnless(shutil.which('luau'), 'Luau CLI not installed')
    def test_compression_loader_invokes_returned_entrypoint(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            source, payload, runner = directory / 'loader.lua', directory / 'data.bin', directory / 'runner.luau'
            source.write_text('local b=...; return function(...) '
                              'assert(select("#",...)==0); '
                              'assert(buffer.readu8(b,0)==255); print("ENTRYPOINT_CALLED"); end;')
            payload.write_bytes(b'\xff')
            make_runner.build_runner(source, runner, bytecode_path=payload)
            result = subprocess.run(['luau', str(runner)], capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('ENTRYPOINT_CALLED', result.stdout)
            self.assertIn('=== DONE ok=true ===', result.stdout)

    @unittest.skipUnless(shutil.which('luau'), 'Luau CLI not installed')
    def test_compression_loader_receives_external_buffer(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            source, payload, runner = directory / 'loader.lua', directory / 'data.bin', directory / 'runner.luau'
            source.write_text('local b=...; assert(buffer.readu8(b,0)==255 and buffer.readu8(b,1)==0);')
            payload.write_bytes(b'\xff\x00')
            make_runner.build_runner(source, runner, bytecode_path=payload)
            result = subprocess.run(['luau', str(runner)], capture_output=True, text=True, timeout=10)
            self.assertIn('=== DONE ok=true ===', result.stdout)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_binary_and_utf8_constants(self):
        self.assertEqual(parse_value('"\\u00ff\\u00001"'), {'bytes': 'ff0031'})
        self.assertEqual(parse_value('"\\u00c3\\u00a9"'), 'é')
        self.assertEqual(parse_value('nil'), None)
        self.assertEqual(parse_value('{1=x}'), {'unresolved': '{1=x}'})

    def test_sections_do_not_leak_into_proto_arrays(self):
        text = ('=== STATE BEGIN ===\n##ARR G\n1\t7\n=== STATE END ===\n'
                '=== STATE BEGIN ===\n##ARR G\n1\t99\n=== STATE END ===\n'
                '=== PTRACE 1 2 ===\n1 2\n=== PROTO 1 ===\n##ARR G\n1\t7\n'
                '=== PCONST 1 ===\n1\t"not an opcode"\n'
                '=== PREGS 1 reg 2 ===\n2\t"also not an opcode"\n')
        state, traces, protos = parse_log(text)
        self.assertEqual(state['G'], {'1': 7})
        self.assertEqual(protos[1]['G'], {'1': 7})
        self.assertEqual(traces[1]['pcs'], [1, 2])


class CfgTests(unittest.TestCase):
    def test_conditional_return_is_recorded_alongside_normal_successor(self):
        cfg = build_cfg([1, 2], [
            {'pc': 1, 'successors': [2], 'possible_exits': ['return']},
            {'pc': 2, 'successors': []},
        ], [])
        self.assertTrue(cfg['complete'])
        self.assertEqual(cfg['possible_exits'], [{'pc': 1, 'kinds': ['return']}])

    def test_join_has_both_predecessors(self):
        cfg = build_cfg([1, 2, 3, 4], [
            {'pc': 1, 'kind': 'JMP_IF', 'successors': [2, 4]},
            {'pc': 3, 'kind': 'JMP', 'successors': [4]},
            {'pc': 4, 'kind': 'VM_RETURN', 'successors': []},
        ], [])
        blocks = {b['id']: b for b in cfg['blocks']}
        self.assertEqual(blocks[4]['predecessors'], [1, 2])
        self.assertTrue(cfg['complete'])

    def test_unknown_handler_is_a_barrier(self):
        cfg = build_cfg([1, 2, 3], [], [{'pc': 2}])
        self.assertFalse(cfg['complete'])
        self.assertTrue(cfg['blocks'][0]['unknown_control_flow'])
        self.assertEqual(cfg['blocks'][0]['successors'], [])
        self.assertEqual(cfg['blocks'][1]['reachability'], 'not_proven')

    def test_missing_conditional_fallthrough_is_explicit(self):
        cfg = build_cfg([1, 3], [
            {'pc': 1, 'kind': 'JMP_IF', 'successors': [2, 3]},
            {'pc': 3, 'kind': 'VM_RETURN', 'successors': []},
        ], [])
        self.assertFalse(cfg['complete'])
        self.assertEqual(cfg['missing_edges'], [{'pc': 1, 'target': 2}])
        self.assertEqual(cfg['blocks'][0]['missing_successors'], [2])

    def test_dump_boundary_is_not_assumed_to_return(self):
        cfg = build_cfg([1, 2, 10], [], [])
        self.assertFalse(cfg['complete'])
        self.assertEqual(cfg['missing_edges'], [{'pc': 2, 'target': 3}, {'pc': 10, 'target': 11}])

    def test_guarded_edges_do_not_require_known_register_semantics(self):
        cfg = build_cfg([1, 2], [
            {'pc': 1, 'successors': [2], 'unknown_successors': False},
            {'pc': 2, 'successors': [], 'unknown_successors': False},
        ], [{'pc': 1}, {'pc': 2}])
        self.assertTrue(cfg['complete'])
        self.assertEqual(cfg['blocks'][1]['reachability'], 'proven_reachable')

    def test_partially_dynamic_guarded_edge_is_not_complete(self):
        cfg = build_cfg([1, 2], [
            {'pc': 1, 'successors': [2], 'unknown_successors': True},
            {'pc': 2, 'successors': [], 'unknown_successors': False},
        ], [{'pc': 1}])
        self.assertFalse(cfg['complete'])
        self.assertTrue(cfg['blocks'][0]['unknown_control_flow'])
        self.assertEqual(cfg['blocks'][0]['successors'], [2])


if __name__ == '__main__':
    unittest.main()
