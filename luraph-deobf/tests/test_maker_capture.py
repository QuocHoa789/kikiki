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
from runtime_bridge import RuntimeSession, dereference, export_protos, table_values
from runtime_deobf import run_runtime
from runtime_hooks import instrument
from src.maker_capture import maker_info
from src.native_export import parse_ast

FIXTURE = ROOT / 'tests/fixtures/maker_vm.luau'
TOOLS = shutil.which('luau') and shutil.which('luau-ast')


@unittest.skipUnless(TOOLS, 'Luau tools not installed')
class MakerCaptureTests(unittest.TestCase):
    def test_driver_reports_partial_capture_when_budget_is_reached(self):
        with tempfile.TemporaryDirectory() as directory:
            code = run_runtime(FIXTURE, directory, timeout=15, constant_rounds=0,
                               prototype_limit=1, closure_limit=1, trace_limit=2)
            self.assertEqual(code, 3)
            report = json.loads(Path(directory, 'report.json').read_text())
            self.assertEqual(report['status'], 'finished')
            self.assertTrue(report['stages']['vm_capture']['capture_summary']['capture_truncated'])
            self.assertTrue(any('partial' in warning for warning in report['warnings']))

    def test_capture_budgets_report_dropped_records_without_changing_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            combined = directory / 'combined.luau'
            build_runtime.build(FIXTURE, combined, ['serve=true', 'time_budget=5',
                                                   'prototype_limit=1', 'closure_limit=1'])
            session = RuntimeSession(shutil.which('luau'), combined)
            try:
                result = session.start(15)
                self.assertEqual(result['status'], 'finished')
                trace = result['metadata']['LPH_TRACE']
                self.assertEqual(trace['closure_total'], 3)
                self.assertEqual(trace['closure_captured'], 1)
                self.assertEqual(trace['proto_dropped'], 1)
                self.assertTrue(trace['capture_truncated'])
                exported = export_protos(result['metadata']['PROTOS'], trace, directory)
                self.assertEqual(len(exported['protos']), 1)
                self.assertEqual(len(exported['closures']), 1)
                identity = json.loads((directory / 'closure_graph.json').read_text())
                self.assertFalse(identity['trace_complete'])
                self.assertTrue(identity['capture_summary']['capture_truncated'])
            finally:
                session.close()

    def test_capture_shared_proto_distinct_upvalues_and_unexecuted_closure(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            combined = directory / 'combined.luau'
            manifest = build_runtime.build(FIXTURE, combined, ['serve=true', 'time_budget=5'])
            self.assertEqual(manifest['main']['maker_capture']['status'], 'enabled')
            self.assertEqual(manifest['main']['makers'][0]['upvalues'], 'upvalues')
            session = RuntimeSession(shutil.which('luau'), combined)
            try:
                result = session.start(15)
                self.assertEqual(result['status'], 'finished')
                graph = result['metadata']['PROTOS']
                exported = export_protos(graph, result['metadata']['LPH_TRACE'], directory)
                self.assertEqual(len(exported['protos']), 2)
                self.assertEqual(len(exported['closures']), 3)
                by_proto = {}
                for closure in exported['closures'].values():
                    by_proto.setdefault(closure['proto'], []).append(closure)
                shared = next(group for group in by_proto.values() if len(group) == 2)
                values = []
                for closure in shared:
                    self.assertTrue(closure['upvalues_identified'])
                    cells = table_values(dereference(graph, closure['upvalues']))
                    self.assertIn('0', cells)
                    values.append(table_values(dereference(graph, cells['0']))['1'])
                self.assertCountEqual(values, [7, 11])
                self.assertNotEqual(shared[0]['upvalues'], shared[1]['upvalues'])
                self.assertEqual(sum(info['execution_observed'] for info in exported['proto_metadata'].values()), 1)
                self.assertTrue(all(info['kind'] == 'maker' for info in exported['proto_metadata'].values()))
                self.assertNotIn('__closures', next(iter(exported['protos'].values())))
                identity = json.loads((directory / 'closure_graph.json').read_text())
                self.assertEqual(identity['closures'], exported['closures'])
                self.assertFalse(identity['complete_source_recovery'])
                self.assertTrue(identity['trace_complete'])
            finally:
                session.close()

    def test_auto_falls_back_with_explicit_reason(self):
        source = (ROOT / 'tests/fixtures/capture_vm.luau').read_bytes()
        patched, manifest = instrument(source, capture_makers='auto')
        self.assertEqual(manifest['maker_capture']['status'], 'dispatch-fallback')
        self.assertIn('closure maker', manifest['maker_capture']['reason'])
        self.assertNotIn(b'__LPH_MAKER(', patched)
        self.assertIn(b'__LPH_CAPTURE(', patched)

    def test_strict_rejects_unsupported_maker(self):
        with self.assertRaisesRegex(ValueError, 'closure maker'):
            instrument((ROOT / 'tests/fixtures/capture_vm.luau').read_bytes(), capture_makers=True)

    def test_invalid_mode_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'capture_makers'):
            instrument(FIXTURE.read_bytes(), capture_makers='guess')

    def test_shadowed_parameter_is_not_mislabeled_as_original_upvalues(self):
        raw = FIXTURE.read_bytes().replace(b'local fn = function', b'local upvalues = upvalues\n    local fn = function')
        info = maker_info(parse_ast(raw), raw)[0]
        self.assertIsNone(info['upvalues'])
        self.assertEqual(info['upvalues_status'], 'not-identified')
        self.assertIn('upvalues', info['captures'])

    def test_hidden_prototype_parameter_is_rejected(self):
        raw = FIXTURE.read_bytes().replace(b'local fn = function', b'local proto = {}\n    local fn = function')
        with self.assertRaisesRegex(ValueError, 'parameter is shadowed'):
            maker_info(parse_ast(raw), raw)

    def test_reassigned_prototype_or_opcode_array_cannot_claim_original_identity(self):
        for assignment in (b'proto = {}', b'ops = {0, 1}'):
            with self.subTest(assignment=assignment):
                raw = FIXTURE.read_bytes().replace(b'local fn = function', assignment + b'\n    local fn = function')
                with self.assertRaisesRegex(ValueError, 'reassigned before capture'):
                    maker_info(parse_ast(raw), raw)

    def test_same_statement_cannot_reassign_captured_prototype(self):
        raw = FIXTURE.read_bytes().replace(b'local fn = function', b'local fn\n    fn, proto = function').replace(
            b'    end\n    return fn', b'    end, {}\n    return fn')
        with self.assertRaisesRegex(ValueError, 'reassigned before capture'):
            maker_info(parse_ast(raw), raw)

    def test_external_buffer_calls_returned_entry_and_preserves_every_byte(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            data = bytes(range(256))
            bytecode = directory / 'input.bin'
            bytecode.write_bytes(data)
            literal = '"' + ''.join('\\%03d' % byte for byte in data) + '"'
            source = directory / 'loader.lua'
            source.write_text('local input = ...\nreturn function(...)\n'
                              'assert(buffer.tostring(input) == ' + literal + ')\n'
                              + FIXTURE.read_text() + '\nend')
            code = run_runtime(source, directory / 'out', timeout=15, constant_rounds=0,
                               bytecode_path=bytecode)
            self.assertEqual(code, 0)
            report = json.loads((directory / 'out/report.json').read_text())
            self.assertEqual(report['input_scope'], 'extracted-loader-with-external-buffer')
            self.assertEqual(report['stages']['vm_capture']['closures'], 3)
            external = report['stages']['ast_hooks']['external_bytecode']
            self.assertEqual(external['bytes'], 256)
            self.assertEqual(external['source'], str(bytecode))

    def test_runtime_preserves_non_utf8_source_strings(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            source = directory / 'binary-source.lua'
            source.write_bytes(b'local raw="\x80\xff"\nassert(string.byte(raw,1)==128 and string.byte(raw,2)==255)\n'
                               + FIXTURE.read_bytes())
            code = run_runtime(source, directory / 'out', timeout=15, constant_rounds=0)
            self.assertEqual(code, 0)
            report = json.loads((directory / 'out/report.json').read_text())
            self.assertEqual(report['stages']['vm_capture']['closures'], 3)

    def test_assignment_cannot_hide_an_outer_cell_used_by_the_vm(self):
        raw = (b'local outer=1\n' + FIXTURE.read_bytes().replace(
            b'local fn = function', b'local outer = function').replace(
            b'print(upvalues[0][1]', b'print(outer + upvalues[0][1]').replace(
            b'return fn', b'return outer'))
        with self.assertRaisesRegex(ValueError, 'binding is no longer visible'):
            maker_info(parse_ast(raw), raw)

    def test_shadowed_scratch_parameter_does_not_hide_upvalues(self):
        raw = FIXTURE.read_bytes().replace(b'make(proto, upvalues)', b'make(proto, upvalues, scratch)').replace(
            b'local fn = function', b'local scratch = proto[3]\n    local fn = function')
        info = maker_info(parse_ast(raw), raw)[0]
        self.assertEqual(info['upvalues'], 'upvalues')
        self.assertEqual(info['upvals_index'], 1)

    def test_reassigned_scratch_parameter_is_not_taken_for_upvalues(self):
        raw = FIXTURE.read_bytes().replace(b'make(proto, upvalues)', b'make(proto, upvalues, scratch)').replace(
            b'local fn = function', b'scratch = proto[3]\n    local fn = function')
        info = maker_info(parse_ast(raw), raw)[0]
        self.assertEqual(info['upvalues'], 'upvalues')

    def test_ambiguous_upvalues_do_not_prevent_proved_function_proto_capture(self):
        raw = FIXTURE.read_bytes().replace(b'make(proto, upvalues)', b'make(proto, upvalues, other)')
        patched, manifest = instrument(raw, capture_makers=True)
        self.assertEqual(manifest['maker_capture']['status'], 'enabled')
        self.assertEqual(manifest['makers'][0]['upvalues_status'], 'not-identified')
        self.assertIsNone(manifest['makers'][0]['upvalues'])
        self.assertIn(b',ops,nil,false)', patched)

    def test_sibling_scope_does_not_hide_live_outer_argument(self):
        raw = b'return (function(context)\n' + FIXTURE.read_bytes().replace(
            b'local fn = function', b'do local context = 123 end\n    local fn = function') + b'\nend)({})'
        info = maker_info(parse_ast(raw), raw)[0]
        self.assertIn('context', info['captures'])

    def test_shadowed_hook_is_rejected(self):
        raw = b'local __LPH_MAKER = print\n' + FIXTURE.read_bytes()
        patched, manifest = instrument(raw, capture_makers='auto')
        self.assertEqual(manifest['maker_capture']['status'], 'dispatch-fallback')
        self.assertIn('hook is shadowed', manifest['maker_capture']['reason'])
        self.assertNotIn(b'__LPH_MAKER(fn', patched)

    def test_bootstrap_dispatch_and_maker_capture_coexist(self):
        bootstrap = (ROOT / 'tests/fixtures/capture_vm.luau').read_bytes()
        raw = b'do\n' + bootstrap + b'\nend\n' + FIXTURE.read_bytes()
        # Make the closure dispatch uniquely larger than the bootstrap tree.
        raw = raw.replace(b'if op == 0 then\n                print',
                          b'if op == 7 then error("unused") elseif op == 8 then error("unused") '
                          b'elseif op == 0 then\n                print')
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            source = directory / 'input.luau'
            source.write_bytes(raw)
            combined = directory / 'combined.luau'
            build_runtime.build(source, combined, ['serve=true', 'time_budget=5'])
            session = RuntimeSession(shutil.which('luau'), combined)
            try:
                result = session.start(15)
                self.assertEqual(result['status'], 'finished')
                exported = export_protos(result['metadata']['PROTOS'], result['metadata']['LPH_TRACE'], directory)
                self.assertEqual(len(exported['protos']), 3)
                self.assertEqual(len(exported['closures']), 3)
                self.assertCountEqual([info['kind'] for info in exported['proto_metadata'].values()],
                                      ['dispatch', 'maker', 'maker'])
                trace = result['metadata']['LPH_TRACE']['entries']
                self.assertEqual(len(trace), 7)
                self.assertTrue(all(isinstance(row[0], int) for row in trace))
            finally:
                session.close()

    def test_loadstring_chunk_can_enable_makers_without_wrapper_dispatch(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            chunk = FIXTURE.read_text() + '\n--' + 'x' * 4200
            source = directory / 'wrapper.lua'
            source.write_text('return assert(loadstring(' + build_runtime.lua_str(chunk) + '))()')
            chunk_path = directory / 'stage2.lua'
            chunk_path.write_text(chunk)
            combined = directory / 'combined.luau'
            manifest = build_runtime.build(source, combined, ['serve=true', 'time_budget=5', 'capture_makers=on'],
                                           chunk_paths=[chunk_path])
            self.assertEqual(manifest['main']['maker_capture']['status'], 'dispatch-fallback')
            self.assertEqual(next(iter(manifest['chunks'].values()))['maker_capture']['status'], 'enabled')
            session = RuntimeSession(shutil.which('luau'), combined)
            try:
                result = session.start(15)
                self.assertEqual(result['status'], 'finished')
                exported = export_protos(result['metadata']['PROTOS'], result['metadata']['LPH_TRACE'], directory)
                self.assertEqual(len(exported['closures']), 3)
            finally:
                session.close()

    def test_required_mode_never_silently_downgrades(self):
        with tempfile.TemporaryDirectory() as directory:
            combined = Path(directory) / 'combined.luau'
            with self.assertRaisesRegex(ValueError, 'required but no provable maker'):
                build_runtime.build(ROOT / 'tests/fixtures/capture_vm.luau', combined, ['capture_makers=on'])
            self.assertFalse(combined.exists())

    def test_native_instrumentation_preserves_results_and_output(self):
        raw = FIXTURE.read_bytes()
        patched, _ = instrument(raw, capture_makers=True)
        prelude = b'''
__SPIN = {n=0, step=1000000, f=function() error("spin") end}
__LPH_SEEN = {}
__LPH_T = {n=0, N=100}
__LPH_MAKER = function(fn, proto, scope, ops, upvalues)
    assert(type(fn)=="function" and scope.proto==proto and scope.upvalues==upvalues)
    __LPH_SEEN[ops] = 1
end
__LPH_CAPTURE = function() error("maker should capture before dispatch") end
'''
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'hooked.luau'
            path.write_bytes(prelude + patched)
            original = subprocess.run(['luau', str(FIXTURE)], capture_output=True, timeout=10)
            transformed = subprocess.run(['luau', str(path)], capture_output=True, timeout=10)
            self.assertEqual(original.returncode, 0, original.stderr)
            self.assertEqual(transformed.returncode, 0, transformed.stderr)
            self.assertEqual(transformed.stdout, original.stdout)

    def test_conflicting_function_proto_identity_is_rejected(self):
        graph = {'protos': {'1': {'self': {'t': 1}, '__closures': {'t': 2}}},
                 'tables': {'2': {'arr': [{'t': 3}]},
                            '3': {'arr': [{'lf': 1, 'pf': {'t': 4}}, {'t': 5}]}}}
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, 'prototype identity disagrees'):
                export_protos(graph, None, directory)

    def test_truncated_trace_does_not_claim_unobserved_functions_never_ran(self):
        graph = {'protos': {'1': {'self': {'t': 1}}}, 'tables': {}}
        with tempfile.TemporaryDirectory() as directory:
            exported = export_protos(graph, {'total': 10, 'captured': 0, 'entries': []}, directory)
            self.assertFalse(exported['proto_metadata']['1']['execution_observed'])
            identity = json.loads(Path(directory, 'closure_graph.json').read_text())
            self.assertFalse(identity['trace_complete'])

    def test_driver_reports_maker_capture_and_off_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            code = run_runtime(FIXTURE, directory / 'auto', timeout=15, constant_rounds=0)
            self.assertEqual(code, 0)
            report = json.loads((directory / 'auto/report.json').read_text())
            self.assertEqual(report['stages']['vm_capture']['maker_protos'], 2)
            self.assertEqual(report['stages']['vm_capture']['closures'], 3)
            self.assertTrue(report['stages']['ssa']['generated'])
            self.assertTrue(report['stages']['ssa']['verified'])
            self.assertFalse(report['stages']['ssa']['complete_source_recovery'])
            self.assertTrue(report['stages']['contextual_handlers']['generated'])
            self.assertTrue((directory / 'auto/lifted/contextual_handlers.luau').exists())
            self.assertGreater(report['stages']['guarded_control_flow']['recovered_instructions'], 0)
            for path in (directory / 'auto/lifted').glob('ssa_p*.json'):
                self.assertTrue(json.loads(path.read_text())['verification']['passed'])
            code = run_runtime(FIXTURE, directory / 'off', timeout=15, constant_rounds=0, capture_makers='off')
            self.assertEqual(code, 0)
            report = json.loads((directory / 'off/report.json').read_text())
            self.assertEqual(report['stages']['vm_capture']['maker_protos'], 0)
            self.assertEqual(report['stages']['vm_capture']['closures'], 0)


if __name__ == '__main__':
    unittest.main()
