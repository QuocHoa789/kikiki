import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from guarded_flow import GuardedFlow
from lift import lift_proto
from roles import detect_roles
from luraph_deobf import recover_opmap


def source(handler, setup=''):
    return ('local ops,A,J,K,stack,state={},{},{},{},{},{};local pc=1;' + setup +
            'while true do local op=ops[pc];if op==0 then ' + handler +
            ' else return;end;pc+=1;end').encode()


@unittest.skipUnless(shutil.which('luau-ast'), 'Luau AST parser not installed')
class GuardedFlowTests(unittest.TestCase):
    def analyze(self, handler, arrays=None, setup=''):
        engine = GuardedFlow(source(handler, setup))
        return engine, engine.analyze(1, 0, arrays or {'J': {'1': 6}})

    def test_live_guard_branches_retain_jump_and_fallthrough(self):
        _, flow = self.analyze('if state.enabled then pc=J[pc];end;state.after=true;')
        self.assertEqual(flow['successors'], [2, 7])
        self.assertFalse(flow['unknown_successors'])

    def test_guard_return_does_not_hide_normal_successor(self):
        _, flow = self.analyze('if state.stop then return nil,false;end;stack[A[pc]]=K[pc];')
        self.assertEqual(flow['successors'], [2])
        self.assertEqual(flow['possible_exits'], ['return'])

    def test_state_fields_are_never_folded_from_a_dump(self):
        _, flow = self.analyze('local other=state[pc];if state[40] then pc=J[pc];end;',
                               {'state': {'1': 99, '40': False}, 'J': {'1': 6}})
        self.assertEqual(flow['successors'], [2, 7])

    def test_mutated_instruction_array_is_not_read_from_snapshot(self):
        _, flow = self.analyze('if state.change then J[pc]=10;end;pc=J[pc];')
        self.assertTrue(flow['unknown_successors'])
        self.assertEqual(flow['successors'], [])
        self.assertEqual(flow['mutable_instruction_arrays'], ['J'])

    def test_instruction_array_passed_to_helper_is_mutable(self):
        _, flow = self.analyze('state.helper(J);pc=J[pc];')
        self.assertTrue(flow['unknown_successors'])
        self.assertEqual(flow['mutable_instruction_arrays'], ['J'])

    def test_alias_and_reassigned_array_cannot_supply_snapshot_jump(self):
        for handler in ('local alias=J;alias[pc]=10;pc=J[pc];',
                        'J=state.other;pc=J[pc];', 'state.alias=J;pc=J[pc];'):
            _, flow = self.analyze(handler)
            self.assertTrue(flow['unknown_successors'], handler)
            self.assertIn('J', flow['mutable_instruction_arrays'])

    def test_repeat_condition_controls_normal_and_continue_successors(self):
        for handler in ('state.x=1;', 'continue;'):
            for condition, expected in [('true', []), ('false', [1 if handler == 'continue;' else 2]),
                                        ('state.done', [1 if handler == 'continue;' else 2])]:
                raw = source(handler).replace(b'while true do', b'repeat').replace(
                    b'pc+=1;end', ('pc+=1;until ' + condition).encode())
                engine = GuardedFlow(raw)
                flow = engine.analyze(1, 0, {})
                self.assertEqual(flow['successors'], expected, (handler, condition))
                self.assertEqual('loop_condition' in flow['possible_exits'], condition != 'false')

    def test_opcode_reassignment_disables_opcode_branch_folding(self):
        engine, flow = self.analyze('op=1;if op==0 then pc=J[pc];end;')
        self.assertTrue(engine.opcode_written)
        self.assertEqual(flow['successors'], [2, 7])

    def test_assignment_evaluates_rhs_before_simultaneous_pc_update(self):
        _, flow = self.analyze('pc,state.x=J[pc],pc;pc+=1;')
        self.assertEqual(flow['successors'], [8])

    def test_sequential_pc_reads_follow_updated_pc(self):
        _, flow = self.analyze('pc=J[pc];pc=J[pc];', {'J': {'1': 6, '6': 10}})
        self.assertEqual(flow['successors'], [11])

    def test_continue_skips_post_increment_and_break_leaves_dispatch(self):
        _, flow = self.analyze('if state.again then continue;elseif state.stop then break;end;')
        self.assertEqual(flow['successors'], [1, 2])
        self.assertEqual(flow['possible_exits'], ['stop'])

    def test_nested_loop_control_stays_local(self):
        _, flow = self.analyze('for i=1,3 do if state.skip then continue;end;break;end;')
        self.assertEqual(flow['successors'], [2])
        self.assertEqual(flow['possible_exits'], [])

    def test_loop_carried_pc_and_non_numeric_pc_are_explicitly_unknown(self):
        for handler in ('while state.flag do pc=J[pc];end;', 'pc=false;', 'pc=stack[1];'):
            _, flow = self.analyze(handler)
            self.assertTrue(flow['unknown_successors'], handler)
            self.assertEqual(flow['successors'], [])

    def test_missing_array_slot_does_not_select_a_false_guard(self):
        _, flow = self.analyze('if J[pc] then pc=6;end;', {'J': {}})
        self.assertEqual(flow['successors'], [2, 7])

    def test_false_loop_does_not_introduce_a_spurious_dynamic_pc(self):
        _, flow = self.analyze('while false do pc=stack[1];end;')
        self.assertEqual(flow['successors'], [2])
        self.assertFalse(flow['unknown_successors'])

    def test_nested_closure_that_changes_pc_disables_snapshot_edges(self):
        _, flow = self.analyze('state.f=function() pc=9 end;state.f();')
        self.assertTrue(flow['pc_cell_escapes'])
        self.assertTrue(flow['unknown_successors'])
        self.assertEqual(flow['successors'], [])

    def test_closure_created_before_loop_can_also_change_pc(self):
        _, flow = self.analyze('state.f();', setup='state.f=function() pc=9 end;')
        # At top-level no enclosing function was reported by find_dispatch;
        # the root still owns the PC cell and must be scanned for escapes.
        self.assertTrue(flow['pc_cell_escapes'])

    def test_shadowed_pc_in_nested_function_is_a_different_cell(self):
        _, flow = self.analyze('state.f=function(pc) pc=9 end;state.f();')
        self.assertFalse(flow['pc_cell_escapes'])
        self.assertEqual(flow['successors'], [2])

    def test_sibling_function_can_write_outer_pc_captured_by_vm(self):
        raw = (b'local pc=1;local function setter() pc=9 end;'
               b'local function vm() local ops={};while true do local op=ops[pc];'
               b'if op==0 then setter();else return;end;pc+=1;end;end;vm()')
        engine = GuardedFlow(raw)
        self.assertTrue(engine.pc_escapes)
        self.assertTrue(engine.analyze(1, 0, {})['unknown_successors'])

    def test_selected_main_vm_ignores_bootstrap_dispatch(self):
        bootstrap = b'local B={},{};local q=1;while true do local o=B[q];if o==0 then break end;q+=1;end;'
        main = source('if state.enabled then pc=J[pc];end;').replace(
            b'else return;end;pc+=1;', b'elseif op==1 then return;elseif op==2 then return;else return;end;pc+=1;')
        engine = GuardedFlow(bootstrap + main)
        self.assertEqual(engine.dispatch['opcode_array'], 'ops')

    def test_internal_pc_increment_does_not_truncate_handler_recovery(self):
        engine = GuardedFlow(source('pc+=1;stack[A[pc]]=K[pc];'))
        roles = detect_roles(engine.loop_source, engine.dispatch_body)
        self.assertEqual(roles['reg_stack'], 'stack')
        handlers = recover_opmap('unused', '.', 1, engine.loop_source, engine.dispatch_body)
        self.assertIn('stack', handlers[0])

    def test_proved_guarded_edges_allow_ssa_to_cross_unresolved_semantics(self):
        engine = GuardedFlow(source('if state.stop then return;end;stack[A[pc]]=K[pc];'))
        arrays = {'ops': {'1': 0, '2': 1}, 'A': {'1': 0}, 'K': {'1': 7}}
        with tempfile.TemporaryDirectory() as directory:
            reports = {}
            lift_proto(1, arrays, {}, directory, 'ops', reports=reports, guarded_flow=engine)
            self.assertEqual(reports['1']['unresolved'], 2)
            self.assertEqual(reports['1']['ssa']['instructions'], 2)
            self.assertTrue(reports['1']['ssa']['verified'])
            self.assertEqual(reports['1']['contextual_flow_recovered'], 2)
            cfg = json.loads(Path(directory, 'cfg_p1.json').read_text())
            self.assertTrue(cfg['complete'])

    def test_repeat_local_escape_is_rejected_by_contextual_export(self):
        raw = b'local ops={};local pc=1;repeat local op=ops[pc];local x=op;if op==0 then x=1 end;pc+=1;until x==1'
        engine = GuardedFlow(raw)
        with tempfile.TemporaryDirectory() as directory, self.assertRaisesRegex(ValueError, 'escapes into loop control'):
            engine.export_module(directory, 1)

    @unittest.skipUnless(shutil.which('luau'), 'Luau CLI not installed')
    def test_contextual_module_executes_live_guards_cells_varargs_and_protocol(self):
        handler = ('if state.stop then return nil,false,...;end;'
                   'if state.jump then pc=J[pc];end;state.after=pc;'
                   'stack[A[pc]]=K[pc];')
        engine = GuardedFlow(source(handler))
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            info = engine.export_module(directory, 1)
            self.assertTrue(info['syntax_valid'])
            self.assertFalse(info['standalone'])
            script = '''local h=require('./contextual_handlers')
local c={pc=1,state={jump=true},J={[1]=6},A={[6]=0},K={[6]='after-jump'},stack={}}
assert(h.step(c,0)==h.next)
assert(c.pc==6 and c.state.after==6 and c.stack[0]=='after-jump')
c.state.stop=true
local r=table.pack(h.step(c,0,'tail',nil))
assert(r.n==4 and r[1]==nil and r[2]==false and r[3]=='tail' and r[4]==nil)
c.state.stop=false;c.state.jump=false;c.pc=1;c.A[1]=0;c.K[1]=false
assert(h.step(c,0)==h.next and c.stack[0]==false)
print('CONTEXTUAL_GUARDS_MATCH')
'''
            (directory / 'run.luau').write_text(script)
            result = subprocess.run(['luau', str(directory / 'run.luau')], capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('CONTEXTUAL_GUARDS_MATCH', result.stdout)


if __name__ == '__main__':
    unittest.main()
