"""Execute original handlers and their lowering with the native Luau CLI."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from lift import Lifter
from lift_semantics import abstract_handler, parse_template


ROLES = {"pc": "pc", "reg_stack": "R", "oparr": "G", "env": "E",
         "operands": ["A", "B", "C"], "constants": ["K"]}
PREP = ("state={[4]=index,[5]=state,[1]=limit,[3]=step}; base=A[pc];"
        "step=(R[base+2]+0); limit=R[base+1]+0; index=(R[base]-step); pc=B[pc];")
LOOP = ("test=false; index+=step; if step<=0 then test=(index>=limit);"
        "else test=(index<=limit); end; if not(test) then else "
        "R[A[pc]+3]=(index); pc=(B[pc]); end;")
RESTORE = "index=state[4]; limit=state[1]; step=state[3]; state=state[5];"
CLOSE = ("if opened then for key,cell in opened do if key>=1 then "
         "cell[1]=cell;cell[2]=R[key];cell[3]=2;opened[key]=nil;end;end;end;")


def lower(source, arrays=None, force_stack=False):
    text, pmap = abstract_handler(source, ROLES)
    kind, spec = parse_template(text, ROLES)
    values = {"G": {"1": 1, "5": 0}, "A": {"1": 0}, "B": {"1": 4}}
    for name, items in (arrays or {}).items():
        values[name] = items
    semantics = {1: (kind, spec, pmap)}
    if force_stack:
        semantics[99] = ("SCRATCH", {"statements": []}, {})
    lifter = Lifter(values, semantics)
    lifter.step(1)
    if lifter.unresolved:
        raise AssertionError(lifter.unresolved)
    # Each fixture executes just one handler. Replace its final VM transfer
    # with an observable next PC, without changing the handler's condition.
    return re.sub(r"goto L(\d+)", r"next_pc = \1;", "\n".join(lifter.lines)), kind


class HandlerParsingTests(unittest.TestCase):
    def test_reject_calls_disguised_as_parentheses(self):
        for source in (PREP.replace("R[base]-step", "R[base]()-step"),
                       LOOP.replace("index+=step", "index+=step()"),
                       "for i=A[pc],B[pc] do R[i]=nil(); end;"):
            text, _ = abstract_handler(source, ROLES)
            self.assertEqual(parse_template(text, ROLES)[0], "UNKNOWN", source)

    def test_scratch_stack_reads_are_not_global_lookup(self):
        code, kind = lower("R[A[pc]]=up[B[pc]];")
        self.assertEqual(kind, "SETSTACK")
        self.assertIn("scratch_up", code)
        self.assertNotIn("env[", code)

    def test_close_requires_every_cell_write(self):
        for source in (CLOSE.replace("cell[3]=2;", ""),
                       CLOSE.replace("key>=1", "key<1"),
                       CLOSE + "R[A[pc]]=123;return;"):
            text, _ = abstract_handler(source, ROLES)
            self.assertEqual(parse_template(text, ROLES)[0], "UNKNOWN", source)


@unittest.skipUnless(shutil.which("luau"), "Luau CLI not installed")
class HandlerExecutionTests(unittest.TestCase):
    def run_luau(self, source):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "handlers.luau"
            path.write_text(source)
            result = subprocess.run(["luau", str(path)], capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_numeric_prepare_loop_and_restore_match_original(self):
        prep, kind = lower(PREP)
        self.assertEqual(kind, "FORPREP")
        loop, kind = lower(LOOP)
        self.assertEqual(kind, "FORLOOP")
        restore, kind = lower(RESTORE)
        self.assertEqual(kind, "FORRESTORE")
        setup = ("local A={[1]=0}; local B={[1]=4}; local pc=1; "
                 "local index,limit,step=91,92,93; local base,test; "
                 "local state={sentinel=true}; ")
        snapshot = "return snap(R,base,test,index,limit,step,state,pc)"
        emitted_setup = ("local next_pc=2; local vm_stack=R; "
                         "local scratch_index,scratch_limit,scratch_step=91,92,93; "
                         "local scratch_base,scratch_test; local scratch_state={sentinel=true};")
        emitted_snapshot = ("return snap(R,scratch_base,scratch_test,scratch_index,"
                            "scratch_limit,scratch_step,scratch_state,next_pc)")
        functions = []
        for label, raw, output in (("prepare", PREP, prep), ("iterate", LOOP, loop)):
            initial = "index=tonumber(R[0])-tonumber(R[2]); limit=tonumber(R[1]); step=tonumber(R[2]);" if label == "iterate" else ""
            emitted_initial = initial.replace("index", "scratch_index").replace("limit", "scratch_limit").replace("step", "scratch_step")
            functions.append("local function original_%s(R) %s %s %s pc+=1; %s end" % (label, setup, initial, raw, snapshot))
            functions.append("local function lowered_%s(R) %s %s %s %s end" % (label, emitted_setup, emitted_initial, output, emitted_snapshot))
        functions.append("local function original_restore(R) %s %s %s pc+=1; %s end" % (setup, PREP, RESTORE, snapshot))
        functions.append("local function lowered_restore(R) %s %s %s %s end" % (emitted_setup, prep, restore, emitted_snapshot))
        self.run_luau("""
local function atom(x)
    if type(x)=='number' and x~=x then return 'nan' end
    return tostring(x)
end
local function snap(R,base,test,index,limit,step,state,pc)
    local parent = state[5]
    return table.concat({atom(base),atom(test),atom(index),atom(limit),atom(step),
      atom(state[4]),atom(state[1]),atom(state[3]),atom(parent and parent.sentinel),
      atom(state.sentinel),atom(R[3]),atom(pc)}, '|')
end
""" + "\n".join(functions) + """
local cases={{1,5,2},{5,1,-2},{5,1,0},{'1','4','1'},{1,0/0,1},{1,5,0/0}}
for _,args in cases do
  local function stack() return {[0]=args[1],[1]=args[2],[2]=args[3],[3]='unchanged'} end
  assert(original_prepare(stack())==lowered_prepare(stack()),'prepare differs')
  assert(original_iterate(stack())==lowered_iterate(stack()),'loop differs')
  assert(original_restore(stack())==lowered_restore(stack()),'restore differs')
end
""")

    def test_scratch_read_once_and_shared_stack(self):
        code, _ = lower("obj=R; slot=A[pc]; value=obj[slot];obj[slot]=value;obj[slot]=value;")
        self.run_luau("""
local reads=0
local value={}
local vm_stack=setmetatable({}, {__index=function(_, key) reads+=1;return value end})
local scratch_obj,scratch_slot,scratch_value
""" + code + "\nassert(reads==1 and vm_stack[0]==value)\n")

    def test_upvalue_cell_read_and_write_preserve_identity(self):
        read, _ = lower("cell=up[A[pc]];R[B[pc]]=cell[1][cell[3]];", {"A":{"1":0}, "B":{"1":1}})
        write, _ = lower("cell=up[A[pc]];cell[1][cell[3]]=R[B[pc]];", {"A":{"1":0}, "B":{"1":1}})
        self.run_luau("""
local held={}
local storage={[3]=held}
local scratch_up={[0]={[1]=storage,[3]=3}}
local scratch_cell
local vm_stack={}
""" + read + "\nassert(vm_stack[1]==held)\nvm_stack[1]=false\n" + write + "\nassert(storage[3]==false)\n")

    def test_scratch_call_materializes_callee_before_invoking(self):
        code, _ = lower("result=(result[key]);result=result();(obj)[slot]=(result);")
        self.run_luau("""
local calls,reads=0,0
local scratch_result,scratch_key,scratch_obj,scratch_slot
scratch_key='fn';scratch_obj={};scratch_slot='value'
local function callee()
    calls+=1
    assert(scratch_result==callee,'callee not materialized')
    return false,nil
end
scratch_result=setmetatable({}, {__index=function() reads+=1;return callee end})
""" + code + "\nassert(calls==1 and reads==1 and scratch_obj.value==false)\n")

    def test_range_helper_retains_nil_arguments_and_shared_locals(self):
        source = "base=A[pc];R[base]=R[base](helpers[27](top,base+1,R));top=base;"
        code, _ = lower(source, {"A":{"1":0}})
        self.run_luau("""
local vm_stack={[1]=nil,[2]=false,[3]='last'}
local scratch_base,scratch_top=999,3
local scratch_helpers={}
scratch_helpers[27]=function(top,first,stack)
    assert(scratch_base==0 and top==3 and first==1 and stack==vm_stack)
    return table.unpack(stack,first,top)
end
vm_stack[0]=function(...)
    assert(select('#',...)==3)
    local a,b,c=...
    assert(a==nil and b==false and c=='last')
    return 7,8
end
""" + code + "\nassert(vm_stack[0]==7 and scratch_base==0 and scratch_top==0)\n")

    def test_scratch_compound_write_does_not_repeat_reads(self):
        code, _ = lower("value=K[pc];total-=value;(obj)[slot]=total;", {"K":{"1":3}})
        self.run_luau("""
local scratch_value,scratch_total=0,10
local scratch_obj,scratch_slot={},'out'
""" + code + "\nassert(scratch_total==7 and scratch_obj.out==7 and scratch_value==3)\n")

    def test_return_closes_cells_before_vm_protocol_result(self):
        code, kind = lower(CLOSE.replace("cell[3]=2", "cell[3]=(2)") + "base=A[pc];return false,base,base;", {"A":{"1":2}})
        self.assertEqual(kind, "VM_RETURN")
        self.run_luau("""
local function run(opened,stack)
    local scratch_opened,scratch_base=opened,99
    local vm_stack=stack
""" + code + """
end
local storage={[1]=false,[2]=nil}
local a,b,skip={},{},{}
local opened={[0]=skip,[1]=a,[2]=b}
local result=table.pack(run(opened,storage))
assert(result.n==3 and result[1]==false and result[2]==2 and result[3]==2)
assert(a[1]==a and a[2]==false and a[3]==2)
assert(b[1]==b and b[2]==nil and b[3]==2)
assert(opened[0]==skip and opened[1]==nil and opened[2]==nil)
assert(table.pack(run(nil,{})).n==3)
""")

    def test_close_threshold_only_closes_matching_cells(self):
        code, kind = lower("local minimum=A[pc];" + CLOSE.replace("key>=1", "key>=minimum"), {"A":{"1":2}})
        self.assertEqual(kind, "CLOSE_UPVALUES")
        self.run_luau("""
local vm_stack={[1]='first',[2]='second'}
local first,second={},{}
local scratch_opened={[1]=first,[2]=second}
""" + code + """
assert(scratch_opened[1]==first and first[1]==nil)
assert(scratch_opened[2]==nil and second[1]==second and second[2]=='second' and second[3]==2)
""")

    def test_fixed_call_preserves_dispatch_temporaries(self):
        code, _ = lower("base=A[pc];R[base]=R[base](R[base+1]);top=base;", force_stack=True)
        self.run_luau("""
local scratch_base,scratch_top=99,99
local vm_stack={[1]=false}
vm_stack[0]=function(value)
  assert(scratch_base==0 and scratch_top==99 and value==false)
  return nil,123
end
""" + code + "\nassert(vm_stack[0]==nil and scratch_base==0 and scratch_top==0)\n")

    def test_fixed_range_call_keeps_actual_helper(self):
        code, kind = lower("base=A[pc];top=base+B[pc]-1;R[base]=R[base](helpers[99](top,base+1,R));top=base;",
                           {"A":{"1":0}, "B":{"1":3}})
        self.assertEqual(kind, "CALL_RANGE_RET")
        self.run_luau("""
local scratch_base,scratch_top=99,99
local vm_stack={}
local calls=0
local scratch_helpers={[99]=function(top,first,stack)
  calls+=1
  assert(top==2 and first==1 and stack==vm_stack and scratch_top==2 and scratch_base==0)
  return 'helper-defined',false
end}
vm_stack[0]=function(a,b) assert(a=='helper-defined' and b==false);return 42 end
""" + code + "\nassert(calls==1 and vm_stack[0]==42 and scratch_top==0)\n")
