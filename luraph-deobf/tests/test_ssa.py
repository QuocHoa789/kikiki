from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from control_flow import build_cfg
from lift import Lifter, lift_proto, summarize_completeness
from lift_semantics import parse_template
from register_ir import build_register_ir
from ssa import build_ssa, verify_ssa


def instruction(pc, reads=(), writes=(), expression=None):
    return {'pc': pc, 'kind': 'fixture', 'reads': list(reads), 'writes': list(writes),
            'clobbers': [], 'effect': 'pure', 'expression': expression}


def analyze(pcs, edges, instructions, registers, unresolved=()):
    return build_ssa(build_cfg(pcs, edges, unresolved), instructions, registers)


def blocks(document):
    return {block['id']: block for block in document['blocks']}


def execute_path(document, path, inputs):
    """Evaluate SSA phi/read/write behavior along an independently chosen path."""
    nodes = blocks(document)
    values = {version: inputs.get(variable) for variable, version in nodes['entry']['inputs'].items()}
    parent = 'entry'
    for block_id in path:
        node = nodes[block_id]
        updates = {phi['result']: values[phi['incoming'][str(parent)]] for phi in node['phis']}
        values.update(updates)

        def expression(item):
            if 'value' in item:
                return values[item['value']]
            if 'literal' in item:
                return int(item['literal'])
            left, right = map(expression, item['arguments'])
            return left + right

        for item in node['instructions']:
            if item['definitions']:
                result = expression(item['expression'])
                for version in item['definitions'].values():
                    values[version] = result
        parent = block_id
    return values


class SsaTests(unittest.TestCase):
    def test_diamond_uses_edge_specific_values(self):
        doc = analyze([1, 2, 3, 4], [
            {'pc': 1, 'successors': [2, 3]}, {'pc': 2, 'successors': [4]},
            {'pc': 3, 'successors': [4]}, {'pc': 4, 'successors': []},
        ], {1: instruction(1), 2: instruction(2, writes=['r0'], expression={'literal': '11'}),
            3: instruction(3, writes=['r0'], expression={'literal': '22'}),
            4: instruction(4, ['r0'], ['r1'], {'register': 'r0'})}, ['r0', 'r1'])
        self.assertTrue(doc['verification']['passed'], doc['verification'])
        phi = blocks(doc)[4]['phis']
        self.assertEqual([item['variable'] for item in phi], ['r0'])
        self.assertEqual(set(phi[0]['incoming']), {'2', '3'})
        destination = blocks(doc)[4]['instructions'][0]['definitions']['r1']
        self.assertEqual(execute_path(doc, [1, 2, 4], {})[destination], 11)
        self.assertEqual(execute_path(doc, [1, 3, 4], {})[destination], 22)

    def test_loop_phi_preserves_values_across_iterations(self):
        doc = analyze([1, 2, 3], [
            {'pc': 1, 'successors': [2]}, {'pc': 2, 'successors': [2, 3]},
            {'pc': 3, 'successors': []},
        ], {1: instruction(1, writes=['r0'], expression={'literal': '0'}),
            2: instruction(2, ['r0'], ['r0'], {'operator': '+', 'arguments': [{'register': 'r0'}, {'literal': '1'}]}),
            3: instruction(3, ['r0'], ['r1'], {'register': 'r0'})}, ['r0', 'r1'])
        self.assertTrue(doc['verification']['passed'], doc['verification'])
        self.assertEqual([phi['variable'] for phi in blocks(doc)[2]['phis']], ['r0'])
        destination = blocks(doc)[3]['instructions'][0]['definitions']['r1']
        for iterations in (1, 2, 7):
            values = execute_path(doc, [1] + [2] * iterations + [3], {})
            self.assertEqual(values[destination], iterations)

    def test_backedge_to_first_instruction_has_synthetic_entry_input(self):
        doc = analyze([1, 2], [{'pc': 1, 'successors': [1, 2]}, {'pc': 2, 'successors': []}],
                      {1: instruction(1, ['r0'], ['r0'], {'operator': '+', 'arguments': [{'register': 'r0'}, {'literal': '1'}]}),
                       2: instruction(2)}, ['r0'])
        self.assertTrue(doc['verification']['passed'], doc['verification'])
        phi = blocks(doc)[1]['phis'][0]
        self.assertEqual(set(phi['incoming']), {'entry', '1'})
        destination = blocks(doc)[1]['instructions'][0]['definitions']['r0']
        self.assertEqual(execute_path(doc, [1, 1, 1, 2], {'r0': 10})[destination], 13)

    def test_dead_registers_do_not_get_phi_nodes(self):
        doc = analyze([1, 2, 3], [{'pc': 1, 'successors': [2, 3]},
                                {'pc': 2, 'successors': [3]}, {'pc': 3, 'successors': []}],
                      {1: instruction(1), 2: instruction(2, writes=['r0']), 3: instruction(3)}, ['r0'])
        self.assertEqual(blocks(doc)[3]['phis'], [])

    def test_unknown_handler_does_not_invent_reachable_continuation(self):
        doc = analyze([1, 2, 3], [], {i: instruction(i) for i in (1, 2, 3)}, [], [{'pc': 2}])
        self.assertFalse(doc['control_flow_complete'])
        self.assertEqual(doc['excluded_blocks'], [3])
        self.assertEqual([item['pc'] for item in blocks(doc)[1]['instructions']], [1, 2])

    def test_irreducible_loop_has_valid_phi_inputs(self):
        edges = [{'pc': 1, 'successors': [2, 3]}, {'pc': 2, 'successors': [3, 4]},
                 {'pc': 3, 'successors': [2, 4]}, {'pc': 4, 'successors': []}]
        doc = analyze([1, 2, 3, 4], edges,
                      {i: instruction(i, ['r0'], ['r0'], {'register': 'r0'}) for i in (1, 2, 3, 4)}, ['r0'])
        self.assertTrue(doc['verification']['passed'], doc['verification'])
        self.assertEqual({node['id'] for node in doc['blocks'] if node['phis']}, {2, 3, 4})

    def test_deep_cfg_does_not_depend_on_python_recursion_limit(self):
        pcs = list(range(1, 1501))
        edges = [{'pc': pc, 'successors': [pc + 1] if pc < 1500 else []} for pc in pcs]
        doc = analyze(pcs, edges, {pc: instruction(pc, ['r0'], ['r0'], {'register': 'r0'}) for pc in pcs}, ['r0'])
        self.assertTrue(doc['verification']['passed'], doc['verification'])
        self.assertEqual(len(doc['blocks']), 1501)

    def test_verifier_detects_missing_phi_and_non_dominating_use(self):
        doc = analyze([1, 2, 3], [{'pc': 1, 'successors': [2, 3]},
                                {'pc': 2, 'successors': [3]}, {'pc': 3, 'successors': []}],
                      {1: instruction(1), 2: instruction(2, writes=['r0']),
                       3: instruction(3, ['r0'], ['r1'], {'register': 'r0'})}, ['r0', 'r1'])
        broken = deepcopy(doc)
        del blocks(broken)[3]['phis'][0]['incoming']['1']
        self.assertFalse(verify_ssa(broken)['passed'])
        broken = deepcopy(doc)
        blocks(broken)[3]['instructions'][0]['uses']['r0'] = blocks(broken)[2]['instructions'][0]['definitions']['r0']
        self.assertIn('non-dominating', ' '.join(verify_ssa(broken)['errors']))
        broken = deepcopy(doc)
        blocks(broken)[3]['instructions'][0]['expression'] = {'value': 'made_up'}
        self.assertFalse(verify_ssa(broken)['passed'])


class RegisterEffectsTests(unittest.TestCase):
    def make(self, arrays, templates):
        semantics = {opcode: (*parse_template(text), {'A': 'a', 'B': 'b', 'C': 'c', 'KA': 'ka'})
                     for opcode, text in templates.items()}
        lifter = Lifter(arrays, semantics)
        for pc in sorted(map(int, arrays['G'])):
            lifter.step(pc)
        ir, regs = build_register_ir(lifter, sorted(map(int, arrays['G'])))
        return lifter, ir, regs

    def test_call_clobbers_escaped_cells_but_stores_result_afterward(self):
        lifter, ir, regs = self.make({'G': {'1': 1, '2': 2, '3': 3},
                                     'a': {'1': 0, '2': 1, '3': 2}, 'b': {'3': 0}, 'ka': {'1': 7}},
                                    {1: 'V[A[n]]=KA[n];', 2: 's_x=A[n];V[s_x]=V[s_x]();', 3: 'V[A[n]]=V[B[n]];'})
        cfg = build_cfg([1, 2, 3], [{'pc': 3, 'successors': []}], [])
        doc = build_ssa(cfg, ir, regs)
        items = blocks(doc)[1]['instructions']
        self.assertEqual(items[1]['effect'], 'may_clobber_stack')
        self.assertIn('r0', items[1]['clobbers'])
        self.assertNotIn('r1', items[1]['clobbers'])
        self.assertIn('r1', items[1]['definitions'])
        self.assertEqual(items[2]['uses']['r0'], items[1]['clobbers']['r0'])
        self.assertNotEqual(items[2]['uses']['r0'], items[0]['definitions']['r0'])
        self.assertTrue(doc['verification']['passed'], doc['verification'])

    def test_unknown_and_shared_state_are_explicitly_opaque(self):
        _, ir, _ = self.make({'G': {'1': 1, '2': 99}, 'a': {'1': 0}, 'ka': {'1': 3}},
                            {1: 'V[A[n]]=KA[n];'})
        self.assertEqual(ir[2]['effect'], 'opaque')
        self.assertEqual(ir[2]['writes'], ['r0', 'memory'])

    def test_comparison_branch_invalidates_stack_but_truth_test_does_not(self):
        _, ir, _ = self.make({'G': {'1': 1, '2': 2, '3': 3}, 'a': {'1': 0, '2': 0},
                             'b': {'1': 2, '2': 2}, 'ka': {'1': 7}},
                            {1: 'ifV[A[n]]==KA[n]thenn=B[n];end;',
                             2: 'ifV[A[n]]thenn=B[n];end;', 3: ''})
        self.assertEqual(ir[1]['effect'], 'may_clobber_stack')
        self.assertEqual(ir[2]['effect'], 'pure')

    def test_sparse_listing_does_not_propagate_literals_across_missing_pcs(self):
        lifter, _, _ = self.make({'G': {'1': 1, '10': 2}, 'a': {'1': 0, '10': 1},
                                 'b': {'10': 0}, 'ka': {'1': 7}},
                                {1: 'V[A[n]]=KA[n];', 2: 'V[A[n]]=V[B[n]];'})
        self.assertEqual(lifter.lines[-1], 'r1 = r0')

    def test_compound_comparison_does_not_freeze_reads_after_metamethod(self):
        for condition in ('V[A[n]]<KA[n]andV[B[n]]', '(V[A[n]]<KA[n])==V[B[n]]'):
            _, ir, _ = self.make({'G': {'1': 1, '3': 2}, 'a': {'1': 0},
                                 'b': {'1': 1}, 'c': {'1': 2}, 'ka': {'1': 7}},
                                {1: 'if' + condition + 'thenn=C[n];end;', 2: ''})
            self.assertEqual(ir[1]['effect'], 'opaque')
            self.assertNotIn('condition', ir[1])
            self.assertEqual(ir[1]['writes'], ['r0', 'r1', 'memory'])

    def test_lifter_exports_verified_ssa_and_reports_partial_cfg(self):
        with tempfile.TemporaryDirectory() as directory:
            reports = {}
            kind, spec = parse_template('V[A[n]]=KA[n];')
            lift_proto(1, {'G': {'1': 0}, 'a': {'1': 0}, 'ka': {'1': 9}},
                       {0: (kind, spec, {'A': 'a', 'KA': 'ka'})}, directory, reports=reports)
            doc = json.loads(Path(directory, 'ssa_p1.json').read_text())
            self.assertTrue(doc['verification']['passed'])
            self.assertFalse(doc['control_flow_complete'])
            self.assertEqual(reports['1']['ssa']['instructions'], 1)
            self.assertTrue(reports['1']['ssa']['verified'])

    def test_completeness_does_not_hide_missing_cfg_edges(self):
        with tempfile.TemporaryDirectory() as directory:
            reports = {}
            kind, spec = parse_template('')
            lift_proto(1, {'G': {'1': 0}}, {0: (kind, spec, {})}, directory,
                       reports=reports)
            proto = reports['1']
            self.assertTrue(proto['complete_handler_lowering'])
            self.assertFalse(proto['complete_control_flow'])
            self.assertFalse(proto['complete'])
            summary = summarize_completeness(reports)
            self.assertTrue(summary['complete_handler_lowering'])
            self.assertFalse(summary['complete_control_flow'])
            self.assertFalse(summary['complete'])
            self.assertFalse(summary['complete_source_recovery'])

    def test_empty_proto_report_set_is_not_complete(self):
        self.assertEqual(summarize_completeness({}), {
            'complete': False, 'complete_handler_lowering': False,
            'complete_control_flow': False, 'complete_source_recovery': False})


if __name__ == '__main__':
    unittest.main()
