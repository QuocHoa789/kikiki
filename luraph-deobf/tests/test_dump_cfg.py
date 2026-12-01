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
    def test_join_has_both_predecessors(self):
        cfg = build_cfg([1, 2, 3, 4], [
            {'pc': 1, 'kind': 'JMP_IF', 'successors': [2, 4]},
            {'pc': 3, 'kind': 'JMP', 'successors': [4]},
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


if __name__ == '__main__':
    unittest.main()
