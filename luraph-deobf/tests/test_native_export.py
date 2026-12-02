import contextlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from native_export import export_native, validate_native
from runtime_hooks import instrument


@unittest.skipUnless(shutil.which('luau') and shutil.which('luau-ast'), 'Luau tools not installed')
class NativeExportTests(unittest.TestCase):
    def execute(self, path, args=()):
        return subprocess.run(['luau', str(path), *args], capture_output=True, text=True, timeout=15)

    def compare(self, source, maximum=3, validate=False):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            original = root / 'input.luau'
            original.write_text(source)
            report = export_native(original, root / 'out', maximum)
            before = self.execute(original)
            after = self.execute(root / 'out/native_loader.luau')
            self.assertEqual(before.returncode, 0, before.stderr)
            self.assertEqual(after.returncode, before.returncode, after.stderr)
            self.assertEqual(after.stdout, before.stdout)
            self.assertFalse(report['complete_source_recovery'])
            self.assertTrue(report['syntax_valid'])
            if validate:
                with contextlib.redirect_stdout(io.StringIO()):
                    report['validation'] = validate_native(original, root / 'out', report)
                self.assertTrue(report['validation']['passed'], report['validation'])
            return report

    def test_fixture_dynamic_opcodes_cells_nils_and_scope(self):
        report = self.compare((ROOT / 'tests/fixtures/native_vm.luau').read_text(), maximum=4)
        self.assertTrue(report['varargs_forwarded'])
        self.assertEqual(report['handlers'], 5)
        self.assertGreater(report['folded_opcode_conditions'], 0)
        self.assertIn('shared', report['captured_locals'])
        self.assertIn('error', report['captured_globals'])

    def test_primary_dispatch_keeps_bootstrap_loops_and_local_array_scopes(self):
        bootstrap = '''
local ops,operand={0,1},{3,4}
local pc,count=1,0
while true do
 local op=ops[pc];
 if op==0 then count+=operand[pc] else break end
 pc+=1;
end
assert(count==3)
'''
        main = (ROOT / 'tests/fixtures/native_vm.luau').read_text()
        main = main.replace('if op == 0 then', 'if op == 0 then local temporary={};temporary[pc]=17;', 1)
        report = self.compare(bootstrap + main, maximum=4, validate=True)
        self.assertEqual(len(report['dispatch_candidates']), 2)
        self.assertEqual(report['other_dispatch_loops_preserved'], 1)
        self.assertNotIn('temporary', report['instruction_arrays'])
        self.assertEqual(report['validation']['trace_events'], 5)

    def test_equal_dispatch_candidates_fail_without_choosing_arbitrarily(self):
        loop = '''
do
 local ops,operand={0,1},{3,4}
 local pc=1
 while true do
  local op=ops[pc];
  if op==0 then local ignored=operand[pc] else break end
  pc+=1;
 end
end
'''
        with tempfile.TemporaryDirectory() as directory:
            source, out = Path(directory, 'input.lua'), Path(directory, 'out')
            source.write_text(loop + loop)
            with self.assertRaisesRegex(ValueError, 'no unique largest'):
                export_native(source, out, maximum=1)
            self.assertFalse((out / 'native_report.json').exists())

    def test_root_break_and_continue_skip_post_increment(self):
        self.compare('''
local ops, operand = {0,1,2}, {1,2,3}
local pc, count = 1, 0
while true do
 local op=ops[pc];
 if op==0 then pc+=1; count+=operand[pc]; continue end
 if op==1 then break end
 count=999
 pc+=1;
end
assert(pc==2 and count==2)
print('CONTROL_OK')
''')

    def test_opcode_guard_inside_nested_loop_keeps_break_local(self):
        self.compare('''
local ops, operand = {0,1}, {3,4}
local pc, count=1,0
while true do
 local op=ops[pc];
 if op==0 then
   for i=1,operand[pc] do
     count+=1
     if op==0 then break end
   end
 else assert(count==1); print('LOOP_OK'); break end
 pc+=1;
end
''')

    def test_live_global_reads_and_writes(self):
        report = self.compare('''
NATIVE_TEST_GLOBAL=0
local ops, operand = {0,1,2}, {3,4,5}
local pc=1
while true do
 local op=ops[pc];
 if op==0 then NATIVE_TEST_GLOBAL+=operand[pc]
 elseif op==1 then NATIVE_TEST_GLOBAL+=operand[pc]
 else assert(NATIVE_TEST_GLOBAL==7); print('GLOBALS_OK'); break end
 pc+=1;
end
''')
        self.assertIn('NATIVE_TEST_GLOBAL', report['captured_globals'])

    def test_opcode_mutation_disables_constant_branch_folding(self):
        report = self.compare('''
local ops, operand = {0,2}, {3,4}
local pc, count=1,0
while true do
 local op=ops[pc];
 if op==0 then
   op=1
   if op==1 then count+=operand[pc] else count=999 end
 else assert(count==3); print('MUTATION_OK'); break end
 pc+=1;
end
''')
        self.assertTrue(report['opcode_mutations_disable_folding'])
        self.assertEqual(report['folded_opcode_conditions'], 0)
        report = self.compare('''
local ops,operand={0,2},{3,4}
local pc,count=1,0
while true do
 local op=ops[pc];
 if op==0 then
  function op() return true end
  if type(op)=='function' and op() then count+=operand[pc] else count=999 end
 else assert(count==3);print('FUNCTION_ASSIGNMENT_OK');break end
 pc+=1;
end
''')
        self.assertTrue(report['opcode_mutations_disable_folding'])
        self.assertEqual(report['folded_opcode_conditions'], 0)

    def test_varargs_and_multi_return_protocol_preserve_trailing_nil(self):
        self.compare('''
local function run(...)
 local ops, operand = {0,1}, {3,4}
 local pc=1
 while true do
  local op=ops[pc];
  if op==0 then return ... else error('unreachable') end
  pc+=1;
 end
end
local result=table.pack(run(nil,false,'last',nil))
assert(result.n==4 and result[1]==nil and result[2]==false and result[3]=='last' and result[4]==nil)
print('VARARGS_OK')
''')

    def test_nested_function_shadow_and_unicode_offsets(self):
        self.compare('''
local text='é 🧪 op stack pc'
local ops, operand = {0,1}, {3,4}
local pc, count=1,0
while true do
 local op=ops[pc];
 if op==0 then
   local function value(op)
     if op==777 then return operand[pc] else return -1 end
   end
   count=value(777)
 else assert(count==3); print(text); break end
 pc+=1;
end
''')

    def test_external_bytecode_is_embedded_and_entrypoint_called(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, data = root / 'loader.lua', root / 'data.bin'
            source.write_text('''
local data=...
return function(...)
 local ops, operand={0,1},{3,4}
 local pc=1
 while true do
  local op=ops[pc];
  if op==0 then assert(buffer.readu8(data,0)==255 and buffer.readu8(data,1)==0)
  else print('BUFFER_OK');return end
  pc+=1;
 end
end
''')
            data.write_bytes(b'\xff\0')
            report = export_native(source, root / 'out', maximum=1, bytecode_path=data)
            result = self.execute(root / 'out/native_loader.luau')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), 'BUFFER_OK')
            self.assertTrue(report['bytecode_embedded'])
            with contextlib.redirect_stdout(io.StringIO()):
                check = validate_native(source, root / 'out', report, bytecode_path=data)
            self.assertTrue(check['passed'], check)

    def test_parser_and_runtime_hooks_preserve_every_byte_in_strings(self):
        literal = ''.join('\\%03d' % value for value in range(256))
        source = '''
local bytes="%s"
local ops, operand={0,1},{3,4}
local pc=1
while true do
 local op=ops[pc];
 if op==0 then
  for i=0,255 do assert(string.byte(bytes,i+1)==i) end
 else print('ALL_BYTES_OK'); break end
 pc+=1;
end
''' % literal
        hooked, _ = instrument(source)
        self.assertIn(('local bytes="' + literal + '"').encode(), hooked)
        self.compare(source)

    def test_repeat_condition_keeps_unmodified_opcode(self):
        self.compare('''
local ops, operand={0,1},{3,4}
local pc,count=1,0
repeat
 local op=ops[pc];
 count+=operand[pc]
 pc+=1;
until op==1
assert(count==7 and pc==3)
print('REPEAT_OK')
''')

    def test_minified_statement_delimiters_survive_branch_folding(self):
        self.compare('local ops,operand={0,1},{3,4};local pc,count=1,0;'
                     'while true do local op=ops[pc];'
                     'if op==0 then if operand[pc]==3 then count+=1;end;'
                     'else assert(count==1);print("MINIFIED_OK");break;end;'
                     'pc+=1;end')

    def test_unknown_elseif_guard_preserves_dynamic_branch(self):
        self.compare('''
local ops,operand={1,2},{3,4}
local pc,count=1,0
while true do
 local op=ops[pc];
 if op==0 then count=999
 elseif operand[pc]==3 then count+=1
 else assert(count==1);print('ELSEIF_OK');break end
 pc+=1;
end
''')

    def test_specialized_elseif_stays_in_unknown_parent_else_branch(self):
        self.compare('''
local ops,operand={1,1,2},{3,4,0}
local pc,count=1,0
while true do
 local op=ops[pc];
 if operand[pc]==3 then count+=1
 elseif op==1 then count+=10
 else assert(count==11);print('DYNAMIC_PARENT_OK');break;end;
 pc+=1;
end
''')

    def test_repeat_control_cannot_lose_extracted_locals(self):
        for body, condition in (('local done=true', 'done'), ('op=1', 'op==1')):
            source = ('local ops={0};local pc=1\nrepeat\nlocal op=ops[pc];\n' + body +
                      '\npc+=1;\nuntil ' + condition)
            with self.subTest(condition=condition), tempfile.TemporaryDirectory() as directory:
                path, out = Path(directory, 'input.lua'), Path(directory, 'out')
                path.write_text(source)
                with self.assertRaisesRegex(ValueError, 'escapes into loop control'):
                    export_native(path, out, maximum=1)
                self.assertFalse((out / 'native_report.json').exists())

    def test_validator_detects_changed_returns_output_and_error_messages(self):
        source = '''
local ops, operand={0,1},{3,4}
local pc=1
while true do
 local op=ops[pc];
 if op==0 then print('RESULT',false,nil) else return nil,false,17,nil end
 pc+=1;
end
'''
        cases = ((source, '17', '18', 'results_equal'),
                 (source, "'RESULT'", "'CHANGED'", 'output_equal'),
                 (source.replace('return nil,false,17,nil', "error('FIRST_ERROR')"),
                  'FIRST_ERROR', 'OTHER_ERROR', 'results_equal'))
        for content, old, new, field in cases:
            with self.subTest(field=field, old=old), tempfile.TemporaryDirectory() as directory:
                path, out = Path(directory, 'input.lua'), Path(directory, 'out')
                path.write_text(content)
                report = export_native(path, out, maximum=1)
                with contextlib.redirect_stdout(io.StringIO()):
                    original = validate_native(path, out, report)
                self.assertTrue(original['passed'], original)
                self.assertTrue(original['event_order_equal'])
                self.assertEqual(original['execution_completed'], 'FIRST_ERROR' not in content)
                loader = out / report['loader']
                self.assertIn(old, loader.read_text())
                loader.write_text(loader.read_text().replace(old, new))
                with contextlib.redirect_stdout(io.StringIO()):
                    changed = validate_native(path, out, report)
                self.assertTrue(changed['trace_equal'], changed)
                self.assertFalse(changed[field], changed)
                self.assertFalse(changed['passed'])

    def test_validator_does_not_certify_uncompared_table_results(self):
        source = '''
local ops, operand={0,1},{3,4}
local pc=1
while true do
 local op=ops[pc];
 if op==0 then local ignored=operand[pc] else return {} end
 pc+=1;
end
'''
        with tempfile.TemporaryDirectory() as directory:
            path, out = Path(directory, 'input.lua'), Path(directory, 'out')
            path.write_text(source)
            report = export_native(path, out, maximum=1)
            with contextlib.redirect_stdout(io.StringIO()):
                checked = validate_native(path, out, report)
            self.assertTrue(checked['execution_completed'])
            self.assertFalse(checked['results_comparable'])
            self.assertFalse(checked['passed'])

    def test_differential_validator_requires_real_trace_and_completion(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            source = ROOT / 'tests/fixtures/native_vm.luau'
            report = export_native(source, out, maximum=4)
            with contextlib.redirect_stdout(io.StringIO()):
                check = validate_native(source, out, report)
            self.assertTrue(check['passed'], check)
            self.assertEqual(check['trace_events'], 5)
            target = out / 'native_loader.luau'
            target.write_text(target.read_text() + '\nerror("BROKEN_NATIVE_OUTPUT")\n')
            with contextlib.redirect_stdout(io.StringIO()):
                broken = validate_native(source, out, report)
            self.assertFalse(broken['passed'])
            self.assertTrue(broken['trace_equal'])
            self.assertNotEqual(broken['runs']['original']['vm_success'], broken['runs']['native']['vm_success'])

    def test_invalid_or_ambiguous_source_does_not_write_success_report(self):
        for content in ('local x=(', 'return 1'):
            with self.subTest(content=content), tempfile.TemporaryDirectory() as directory:
                source, out = Path(directory, 'input.lua'), Path(directory, 'out')
                source.write_text(content)
                with self.assertRaises(ValueError):
                    export_native(source, out, maximum=1)
                self.assertFalse((out / 'native_report.json').exists())
