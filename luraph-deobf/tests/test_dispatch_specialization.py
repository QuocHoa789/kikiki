from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from parse_dispatch import classify_cond, tokenize
from specialize_dispatch import DispatchTree, evaluate_condition, recover_handlers


class DispatchTests(unittest.TestCase):
    def test_scientific_numbers_and_varargs_are_single_tokens(self):
        self.assertEqual(tokenize('4.294966676E9 .5e+2 0X20 2..3 ...'),
                         [('num', 4294966676.0), ('num', 50.0), ('num', 32),
                          ('num', 2), ('op2', '..'), ('num', 3), ('op3', '...')])

    def test_guards_and_sibling_effects_are_retained(self):
        handlers = recover_handlers(tokenize('if guard then check();end; '
                                             'if W<2 then first();else second();end; finish();'), 'W', 3)
        self.assertIn('if guard then check', handlers[0])
        self.assertIn('first ( )', handlers[0])
        self.assertNotIn('second', handlers[0])
        self.assertIn('second ( )', handlers[3])
        self.assertIn('finish ( )', handlers[3])

    def test_dynamic_guard_preserves_selected_dispatch_body(self):
        handlers = recover_handlers(tokenize('if guard then if W~=1 then a();else b();end;'
                                             'else if W==2 then c();end;end;'), 'W', 2)
        self.assertIn('if guard', handlers[1])
        self.assertIn('b ( )', handlers[1])
        self.assertNotIn('a ( )', handlers[1])
        self.assertNotIn('c ( )', handlers[1])
        self.assertIn('a ( )', handlers[2])
        self.assertIn('c ( )', handlers[2])

    def test_unknown_conditions_and_lua_truthiness(self):
        for condition, expected in [('not(W>=2)', True), ('W>0 and W<=2', True),
                                    ('0', True), ('false or W==1', True),
                                    ('W==other', None), ('not W<2', None)]:
            self.assertIs(evaluate_condition(tokenize(condition), 'W', 1), expected)
        self.assertIsNone(classify_cond(tokenize('W<threshold')))
        self.assertIsNone(classify_cond(tokenize('W<2.5')))

    def test_mutated_opcode_is_not_folded(self):
        for assignment in ('W=3;', 'W+=1;', '(W)=3;'):
            with self.subTest(assignment=assignment), self.assertRaises(ValueError):
                recover_handlers(tokenize(assignment + 'if W<2 then a();end;'), 'W', 3)

    def test_nested_functions_and_loops_remain_opaque(self):
        source = 'callback=function(W) if W==1 then a();end;end; for i=1,2 do if W==2 then b();end;end;'
        text = DispatchTree(tokenize(source)).render('W', 0)
        self.assertIn('if W == 1', text)
        self.assertIn('if W == 2', text)

    @unittest.skipUnless(shutil.which('luau'), 'Luau CLI not installed')
    def test_specialized_execution_matches_guards_and_local_scopes(self):
        source = ('local x="outer"; mark("start"); if guard then mark("guard");end;'
                  'if W<=1 then local x="inner"; mark(x);'
                  'elseif W~=2 then mark("third");else mark("second");end;'
                  'mark(x);if not(W>=2) then mark("low");end;')
        handlers = recover_handlers(tokenize(source), 'W', 3)
        functions = ['local function original(W,guard,mark) ' + source + ' end']
        for opcode, handler in handlers.items():
            functions.append('local function h%d(guard,mark) %s end' % (opcode, handler))
        functions.append('local handlers={h0,h1,h2,h3}')
        functions.append('''
for opcode=0,3 do for _,guard in {false,true} do
  local before,after={},{}
  original(opcode,guard,function(x) table.insert(before,x) end)
  handlers[opcode+1](guard,function(x) table.insert(after,x) end)
  assert(table.concat(before,'|')==table.concat(after,'|'))
end end
''')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, 'dispatch.luau')
            path.write_text('\n'.join(functions))
            result = subprocess.run(['luau', str(path)], capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
