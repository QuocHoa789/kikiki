"""Differential execution of shared-state handlers with the real Luau VM."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from lift import Lifter, lift_proto
from lift_semantics import (abstract_handler, abstract_handler_spaced,
                            parse_guarded_body, parse_template)


ROLES = {"pc": "pc", "reg_stack": "R", "oparr": "OPS", "env": "E",
         "operands": ["A", "B", "C"], "constants": ["K", "J"]}

CLOSURE = """
proto=K[pc]; descriptors=proto[9]; count=#descriptors;
captures=(count>0 and {}); value=helpers[60](proto,captures); R[A[pc]]=value;
if captures then for i=1,count do
  proto=descriptors[i]; value=proto[1]; slot=proto[3];
  if value==3 then
    if not opened then opened={}; end;
    cell=opened[slot]; if not(not cell) then else
      cell=({[1]=R,[3]=slot}); opened[slot]=cell;
    end; captures[i-1]=cell;
  elseif value==2 then captures[i-1]=R[slot];
  else if value~=1 then else captures[i-1]=upvalues[slot]; end; end;
end; end;
"""
CACHED = """
proto=K[pc]; descriptors=proto[9]; proto=(#descriptors); count=(proto>0 and {});
if not count then else for i=1,proto do
  captures=(descriptors[i]); kind=(captures[1]); slot=(captures[3]);
  if kind==3 then
    if not(not opened) then else opened={}; end;
    captures=opened[slot]; if not(not captures) then else
      captures=({[1]=R,[3]=slot}); opened[slot]=captures;
    end; count[i-1]=captures;
  else if kind==2 then count[i-1]=R[slot];
  else if kind~=1 then else count[i-1]=upvalues[slot]; end; end;
end; end; end;
proto=factories[J[pc]](count); R[A[pc]]=proto;
"""
VARARG = """
base=A[pc]; last=argc-fixed-1; if last<0 then last=(-1); end; offset=(0);
for i=base,base+last do (R)[i]=args[start+offset]; offset+=1; end; top=base+last;
"""
ITER_PREP = """
state={[4]=index,[5]=state,[1]=limit,[3]=step}; base=A[pc];
iterator=helpers[47](function(...) helpers[46]();
  for key,value in ... do (helpers[46])(true,key,value); end; end);
iterator(R[base],R[base+1],R[base+2]); index=iterator; pc=B[pc];
"""
ITER_NEXT = """
base=A[pc]; ok,key,value=index();
if not ok then else R[base+1]=key; (R)[base+2]=(value); pc=B[pc]; end;
"""
GUARDED_SET = """
if N[40]~=N[39] then else return; end;
(R[A[pc]])[K[pc]]=R[B[pc]];
"""
GUARD_PROLOGUE = """
if N[27]==N[15] then if pc then (N)[44],N[36]=N[49],(N)[43]; end;
(N)[39],N[51]=-(227-39),N[5]; end;
"""
GUARDED_MOVE = GUARD_PROLOGUE + "R[A[pc]]=R[B[pc]];"
GUARDED_RAW = (GUARD_PROLOGUE + "R[A[pc]]=K[pc](R[B[pc]]);"
               "while N[1] do N[2]=N[3]; end;")
CONTEXT_ONLY = "R[A[pc]]=K[pc](R[B[pc]]); while N[1] do N[2]=N[3]; end;"
VARARG_CALL_ADJUSTED = (GUARD_PROLOGUE + "base=A[pc]; top=(base+B[pc]-1);"
                        "(R[base])(N[27](R,top,base+1)); top=base-1;")


def make_lifter(source, arrays=None):
    abstract, pmap = abstract_handler(source, ROLES)
    kind, spec = parse_template(abstract, ROLES)
    if kind == "GUARDED_RAW":
        spec["context"], _ = abstract_handler_spaced(source, ROLES)
    values = {"OPS": {"1": 99, "5": 0}, "A": {"1": 0}, "B": {"1": 4}, "C": {}, "K": {}, "J": {}}
    values.update(arrays or {})
    return Lifter(values, {99: (kind, spec, pmap)}, "OPS"), kind


def lower(source, arrays=None):
    lifter, kind = make_lifter(source, arrays)
    lifter.step(1)
    if lifter.unresolved:
        raise AssertionError(lifter.unresolved)
    code = re.sub(r"goto L(\d+)", r"next_pc=\1;", "\n".join(lifter.lines))
    return code, kind


class StructuredParsingTests(unittest.TestCase):
    def test_guarded_table_write_keeps_early_return_and_flow(self):
        lifter, kind = make_lifter(GUARDED_SET, {"K": {"1": "field"}})
        self.assertEqual(kind, "VM_GUARDED_SET")
        lifter.step(1)
        self.assertFalse(lifter.unresolved)
        self.assertEqual(lifter.edges, [{"pc": 1, "kind": kind, "successors": [2],
                                         "possible_exits": ["return"]}])
        self.assertIn("if scratch_N[40] ~= scratch_N[39] then else return; end;", lifter.lines[0])
        self.assertIn('(vm_stack[0])["field"] = vm_stack[4];', lifter.lines[0])
        self.assertEqual(make_lifter(GUARDED_SET + "return;", {"K": {"1": "field"}})[1], "UNKNOWN")

        abstract, pmap = abstract_handler(GUARDED_SET, ROLES)
        kind, spec = parse_template(abstract, ROLES)
        with tempfile.TemporaryDirectory() as directory:
            reports = {}
            arrays = {"OPS": {"1": 99, "2": 0}, "A": {"1": 0},
                      "B": {"1": 4}, "K": {"1": "field"}}
            lift_proto(1, arrays, {99: (kind, spec, pmap), 0: ("EMPTY", {}, {})},
                       directory, "OPS", reports=reports)
            cfg = json.loads(Path(directory, "cfg_p1.json").read_text())
            self.assertEqual(cfg["possible_exits"], [{"pc": 1, "kinds": ["return"]}])
            self.assertEqual(reports["1"]["ssa"]["opaque_instructions"], 1)

    def test_closure_requires_whole_handler_and_correct_cell_layout(self):
        for source in (CLOSURE, CACHED):
            self.assertEqual(make_lifter(source)[1], "VM_CLOSURE")
            for mutated in (source + "return;", source.replace("[3]=slot", "[2]=slot"),
                            source.replace("i-1", "i+1")):
                self.assertEqual(make_lifter(mutated)[1], "UNKNOWN", mutated)

    def test_helper_call_arguments_survive_normalization(self):
        self.assertEqual(make_lifter("R[A[pc]]=helpers[38](B[pc]);")[1], "VM_HELPER_CALL")
        self.assertEqual(make_lifter(CACHED)[1], "VM_CLOSURE")
        self.assertEqual(make_lifter("R[A[pc]]=helpers[38](B[pc])();")[1], "UNKNOWN")

    def test_varargs_require_complete_top_update(self):
        self.assertEqual(make_lifter(VARARG)[1], "VARARG")
        self.assertEqual(make_lifter(VARARG.replace("top=base+last;", ""))[1], "UNKNOWN")

    def test_context_references_are_reported_and_keep_table_identity(self):
        lifter, _ = make_lifter(CLOSURE, {"K": {"1": {"unresolved": "<table>"}}})
        lifter.step(1)
        self.assertFalse(lifter.unresolved)
        self.assertIn('vm_arrays["K"][1]', "\n".join(lifter.lines))
        self.assertEqual(lifter.context_dependencies, [{"array": "K", "kind": "reference", "pc": 1}])

    def test_guard_prologue_is_peeled_before_a_proven_inner_handler(self):
        lifter, kind = make_lifter(GUARDED_MOVE)
        self.assertEqual(kind, "GUARDED")
        lifter.step(1)
        self.assertFalse(lifter.unresolved)
        self.assertFalse(lifter.opaque)
        text = "\n".join(lifter.lines)
        self.assertIn("if scratch_N[27] == scratch_N[15] then", text)
        self.assertIn("vm_stack[0] = vm_stack[4]", text)
        self.assertEqual(make_lifter(GUARDED_MOVE.replace("N[27]==N[15]", "N[27]==N[16]"))[1],
                         "UNKNOWN")

    def test_guarded_raw_keeps_keywords_and_reports_opaque(self):
        lifter, kind = make_lifter(GUARDED_RAW, {"K": {"1": {"t": 1}}})
        self.assertEqual(kind, "GUARDED_RAW")
        lifter.step(1)
        self.assertFalse(lifter.unresolved)
        self.assertEqual(len(lifter.opaque), 1)
        self.assertEqual(lifter.opaque[0]["kind"], "GUARDED_RAW")
        text = "\n".join(lifter.lines)
        self.assertIn("while scratch_N", text)
        self.assertIn("do scratch_N", text)
        self.assertNotIn("whiles_", text)
        self.assertIn('vm_arrays["K"][1]', text)
        self.assertIn({"array": "K", "kind": "opaque-constant", "pc": 1},
                      lifter.context_dependencies)

        with tempfile.TemporaryDirectory() as directory:
            reports = {}
            semantics = {**lifter.sem, 0: ("EMPTY", {}, {})}
            lift_proto(1, lifter.arr, semantics, directory, "OPS", reports=reports)
            self.assertEqual(reports["1"]["opaque"], 1)
            self.assertFalse(reports["1"]["complete_handler_lowering"])
            self.assertFalse(reports["1"]["complete"])

    def test_context_opaque_preserves_calls_and_loops(self):
        abstract, pmap = abstract_handler(CONTEXT_ONLY, ROLES)
        self.assertEqual(parse_template(abstract, ROLES)[0], "UNKNOWN")
        spaced, _ = abstract_handler_spaced(CONTEXT_ONLY, ROLES)
        self.assertTrue(parse_guarded_body(spaced))
        self.assertFalse(parse_guarded_body("while N[1] do (N[2]=N[3];"))
        values = {"OPS": {"1": 99}, "A": {"1": 0}, "B": {"1": 4}, "C": {},
                  "K": {"1": {"t": 1}}, "J": {}}
        lifter = Lifter(values, {99: ("CONTEXT_OPAQUE", {"body": abstract, "context": spaced}, pmap)},
                        "OPS")
        lifter.step(1)
        self.assertFalse(lifter.unresolved)
        self.assertEqual([item["kind"] for item in lifter.opaque], ["CONTEXT_OPAQUE"])
        text = "\n".join(lifter.lines)
        self.assertIn('vm_arrays["K"][1]', text)
        self.assertIn("while scratch_N", text)
        self.assertNotIn("whiles_", text)

    def test_adjusted_vararg_call_is_fully_lowered(self):
        lifter, kind = make_lifter(VARARG_CALL_ADJUSTED)
        self.assertEqual(kind, "GUARDED")
        self.assertEqual(lifter.sem[99][1]["inner"][0], "VM_CALL_VAR_VOID")
        lifter.step(1)
        self.assertFalse(lifter.unresolved)
        self.assertFalse(lifter.opaque)
        text = "\n".join(lifter.lines)
        self.assertIn("scratch_top = scratch_base + 4 - 1", text)
        self.assertIn("vm_stack[scratch_base](scratch_N[27](vm_stack, scratch_top, scratch_base + 1))",
                      text)
        self.assertIn("scratch_top = scratch_base - 1", text)

    def test_iterator_targets_and_cfg_use_post_increment(self):
        lifter, kind = make_lifter(ITER_NEXT)
        lifter.step(1)
        self.assertEqual(kind, "VM_ITER_LOOP")
        self.assertEqual(lifter.edges, [{"pc": 1, "kind": kind, "successors": [2, 5]}])
        with tempfile.TemporaryDirectory() as directory:
            reports = {}
            semantics = {**lifter.sem, 0: ("EMPTY", {}, {})}
            lift_proto(1, lifter.arr, semantics, directory, "OPS", reports=reports)
            self.assertIn("::L5::", Path(directory, "lifted_p1.lua").read_text())
            cfg = json.loads(Path(directory, "cfg_p1.json").read_text())
            self.assertEqual(cfg["blocks"][0]["successors"], [5])

    def test_iterator_target_outside_partial_dump_is_a_cfg_gap(self):
        lifter, kind = make_lifter(ITER_PREP, {"B": {"1": 99}})
        self.assertEqual(kind, "VM_ITER_PREP")
        lifter.step(1)
        self.assertFalse(lifter.unresolved)
        self.assertIn("goto L100", lifter.lines[-1])
        self.assertEqual(lifter.edges[0]["successors"], [100])

    def test_iterator_outside_snapshot_retains_lowered_handler(self):
        lifter, _ = make_lifter(ITER_PREP, {"B": {"1": 500}})
        lifter.step(1)
        self.assertFalse(lifter.unresolved)
        self.assertEqual(lifter.edges[0]["successors"], [501])
        self.assertIn("goto L501", lifter.lines[-1])


@unittest.skipUnless(shutil.which("luau"), "Luau CLI not installed")
class StructuredExecutionTests(unittest.TestCase):

    def test_guarded_table_write_matches_original_for_exit_and_continue(self):
        code, kind = lower(GUARDED_SET, {"K": {"1": "field"}})
        self.assertEqual(kind, "VM_GUARDED_SET")
        self.run_luau("""
local function original(state, stack)
  if state[40] ~= state[39] then else return end
  (stack[0])["field"] = stack[4]
  return "continue"
end
local function lowered(state, stack)
  local scratch_N, vm_stack = state, stack
%s
  return "continue"
end
local function check(left, right)
  local writes = {}
  local target = setmetatable({}, {__newindex=function(_, key, value)
    writes[#writes + 1] = {key, value}
  end})
  local state, stack = {[40]=left, [39]=right}, {[0]=target, [4]=false}
  local expected = original(state, stack)
  local expected_count = #writes
  table.clear(writes)
  local actual = lowered(state, stack)
  assert(actual == expected)
  assert(#writes == expected_count)
  if expected_count > 0 then
    assert(writes[1][1] == "field" and writes[1][2] == false)
  end
end
check(1, 2)
check(1, 1)
""" % code)

    def test_adjusted_vararg_call_matches_original_call_protocol(self):
        code, kind = lower(VARARG_CALL_ADJUSTED, {"A": {"1": 1}, "B": {"1": 3}})
        self.assertEqual(kind, "GUARDED")
        source = r'''local function run(lowered)
  local seen, helper_args
  local R = {[2]="first", [3]=false}
  R[1] = function(...) seen={n=select("#",...), ...} end
  local A, B, pc = {[1]=1}, {[1]=3}, 1
  local N = {[15]={}, [27]=function(stack, top, first)
    helper_args={top,first}
    return stack[first],stack[first+1],stack[first+2]
  end}
  if lowered then
    local vm_stack=R
    local scratch_base,scratch_top
    local scratch_N=N
    __LOWERED__
    return scratch_top,helper_args[1],helper_args[2],seen.n,seen[1],seen[2],seen[3]
  else
    local base,top
    __GUARD__ __BODY__
    return top,helper_args[1],helper_args[2],seen.n,seen[1],seen[2],seen[3]
  end
end
local original=table.pack(run(false))
local actual=table.pack(run(true))
assert(original.n==actual.n)
for i=1,original.n do assert(original[i]==actual[i],i) end
'''
        source = (source.replace("__LOWERED__", code)
                  .replace("__GUARD__", GUARD_PROLOGUE)
                  .replace("__BODY__", "base=A[pc]; top=(base+B[pc]-1);"
                           "(R[base])(N[27](R,top,base+1)); top=base-1;"))
        self.run_luau(source)

    def run_luau(self, source):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "handlers.luau")
            path.write_text(source)
            result = subprocess.run(["luau", str(path)], capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_factory_closure_preserves_captures_and_allocation_order(self):
        code, _ = lower(CLOSURE, {"K": {"1": {"t": 1}}})
        self.run_luau("""
local function run(lowered, empty, existing)
  local held={tag='parent'}
  local stack={[3]=false}
  local descriptors=empty and {} or {{[1]=3,[3]=3},{[1]=3,[3]=3},{[1]=2,[3]=3},{[1]=1,[3]=7},{[1]=9,[3]=3}}
  local K={[1]={[9]=descriptors}}; local A={[1]=0}; local pc=1
  local R=stack; local upvalues={[7]=held}; local opened=existing and {[3]={[1]=stack,[3]=3}} or nil
  local original_cell=opened and opened[3]
  local factory_calls=0
  local helpers={[60]=function(proto,captures)
    factory_calls+=1
    assert(proto==K[1])
    if empty then assert(captures==false) else assert(next(captures)==nil) end
    assert(stack[0]==nil,'destination was written before factory')
    return function() return captures end
  end}
  if lowered then
    local vm_stack=stack; local vm_arrays={K=K}
    local scratch_proto,scratch_descriptors,scratch_count,scratch_captures,scratch_value,scratch_slot,scratch_cell
    local scratch_helpers,scratch_upvalues,scratch_opened=helpers,upvalues,opened
""" + code + """
    opened=scratch_opened
  else
    local proto,descriptors,count,captures,value,slot,cell
""" + CLOSURE + """
  end
  assert(factory_calls==1)
  local captures=stack[0]()
  if empty then assert(captures==false); return end
  assert(captures[0]==captures[1] and captures[0]==opened[3])
  if existing then assert(captures[0]==original_cell) end
  assert(captures[0][1]==stack and captures[0][3]==3)
  assert(captures[2]==false and captures[3]==held and captures[4]==nil)
  stack[3]='changed'; assert(captures[0][1][captures[0][3]]=='changed')
end
for _,lowered in {false,true} do
 for _,empty in {false,true} do
  for _,existing in {false,true} do run(lowered,empty,existing) end
 end
end
""")

    def test_cached_closure_populates_captures_before_factory(self):
        code, _ = lower(CACHED, {"K": {"1": {"t": 1}}, "J": {"1": "factory"}})
        self.run_luau("""
local function run(lowered, empty)
  local R={[3]=false}; local A={[1]=0}; local pc=1
  local K={[1]={[9]=empty and {} or {{[1]=3,[3]=3},{[1]=3,[3]=3},{[1]=1,[3]=2},{[1]=2,[3]=3}}}}
  local J={[1]='factory'}; local held={}; local upvalues={[2]=held}; local opened
  local factories={factory=function(captures)
    assert(R[0]==nil)
    if empty then assert(captures==false) else
      assert(captures[0]==captures[1] and captures[2]==held and captures[3]==false)
    end
    return function() return captures end
  end}
  if lowered then
    local vm_stack=R; local vm_arrays={K=K}
    local scratch_proto,scratch_descriptors,scratch_count,scratch_captures,scratch_kind,scratch_slot
    local scratch_factories,scratch_upvalues,scratch_opened=factories,upvalues,opened
""" + code + """
    opened=scratch_opened
  else
    local proto,descriptors,count,captures,kind,slot
""" + CACHED + """
  end
  local captures=R[0]()
  if not empty then assert(captures[0]==opened[3] and captures[0][1]==R) end
end
for _,lowered in {false,true} do for _,empty in {false,true} do run(lowered,empty) end end
""")

    def test_varargs_preserve_nil_false_and_top(self):
        code, _ = lower(VARARG, {"A": {"1": 2}})
        self.run_luau("""
local function snap(R,base,last,offset,top,i)
  return table.concat({tostring(R[1]),tostring(R[2]),tostring(R[3]),tostring(R[4]),
    tostring(R[5]),base,last,offset,top,tostring(i)},'|')
end
local function run(lowered,argc,fixed)
  local R={[1]='keep',[2]='old2',[3]='old3',[4]='old4',[5]='keep5'}
  local args={[10]=nil,[11]=false,[12]='last'}; local start=10
  if lowered then
    local vm_stack=R
    local scratch_base,scratch_last,scratch_offset,scratch_top=99,99,99,99
    local scratch_i='outer'
    local scratch_argc,scratch_fixed,scratch_start,scratch_args=argc,fixed,start,args
""" + code + """
    return snap(R,scratch_base,scratch_last,scratch_offset,scratch_top,scratch_i)
  else
    local A={[1]=2}; local pc=1; local base,last,offset,top=99,99,99,99; local i='outer'
""" + VARARG + """
    return snap(R,base,last,offset,top,i)
  end
end
for _,pair in {{0,3},{3,3},{4,3},{6,3}} do
  assert(run(false,pair[1],pair[2])==run(true,pair[1],pair[2]))
end
""")

    def test_iterator_coroutine_matches_original_through_exhaustion(self):
        prep, _ = lower(ITER_PREP)
        step, _ = lower(ITER_NEXT)
        self.run_luau("""
local function run(lowered)
  local R={[0]=next,[1]={'first',false,'last'},[2]=nil}
  local helpers={[46]=coroutine.yield,[47]=coroutine.wrap}
  local A={[1]=0}; local B={[1]=4}; local pc=1
  local state={tag='parent'}; local index,limit,step='index','limit','step'
  local seen={}
  if lowered then
    local vm_stack=R; local scratch_helpers=helpers
    local scratch_state,scratch_index,scratch_limit,scratch_step=state,index,limit,step
    local scratch_base,scratch_iterator,scratch_ok,scratch_key,scratch_value
    local next_pc=2
""" + prep + """
    assert(next_pc==5 and scratch_state[5]==state and scratch_state[4]=='index')
    for i=1,4 do
      next_pc=2
""" + step + """
      table.insert(seen,table.concat({tostring(R[1]),tostring(R[2]),tostring(next_pc)},':'))
    end
  else
    local base,iterator,ok,key,value
""" + ITER_PREP + """
    pc+=1; assert(pc==5 and state[5].tag=='parent' and state[4]=='index')
    for i=1,4 do
      pc=1
""" + ITER_NEXT + """
      pc+=1
      table.insert(seen,table.concat({tostring(R[1]),tostring(R[2]),tostring(pc)},':'))
    end
  end
  return table.concat(seen,'|')
end
assert(run(false)==run(true))
""")

    def test_helpers_keep_real_function_identity_and_nil_returns(self):
        for source, arrays, check in (
            ("R[A[pc]]=helpers[38](B[pc]);", {"B": {"1": 7}}, "assert(vm_stack[0]==nil and calls==1)"),
            ("R[A[pc]]=(helpers[1](R[B[pc]],K[pc]));", {"B": {"1": 2}, "K": {"1": False}}, "assert(vm_stack[0]==nil and calls==1)"),
            ("R[A[pc]]=(helpers[39](R[B[pc]],K[pc]));", {"B": {"1": 2}, "K": {"1": False}}, "assert(vm_stack[0]==nil and calls==1)"),
            ("R[A[pc]]=B;", {}, "assert(vm_stack[0]==vm_arrays.B)"),
            ("R[A[pc]]=R;", {}, "assert(vm_stack[0]==vm_stack)"),
            ("(helpers[58])[A[pc]]=R[B[pc]];", {"B": {"1": 2}}, "assert(scratch_helpers[58][0]==false)"),
            ("cell=upvalues[A[pc]];(cell[1][cell[3]])[R[B[pc]]]=R[C[pc]];",
             {"B": {"1": 3}, "C": {"1": 2}}, "assert(object.key==false)"),
        ):
            with self.subTest(source=source):
                code, _ = lower(source, arrays)
                self.run_luau("""
local vm_stack={[2]=false,[3]='key'}; local vm_arrays={B={}}
local calls=0; local object={}
local scratch_helpers={[1]=function(a,b) calls+=1;assert(a==false and b==false);return nil,9 end,
  [38]=function(n) calls+=1;assert(n==7);return nil,9 end,
  [39]=function(a,b) calls+=1;assert(a==false and b==false);return nil,9 end,[58]={}}
local scratch_cell; local scratch_upvalues={[0]={[1]={[1]=object},[3]=1}}
""" + code + "\n" + check)

    def test_fixed_arguments_keep_start_offset(self):
        code, kind = lower("count=A[pc];for i=1,count do R[i]=args[i];end;start=count+1;",
                           {"A": {"1": 3}})
        self.assertEqual(kind, "VARARG_FIXED")
        self.run_luau("""
local vm_stack={[1]='old',[2]='old',[3]='old',[4]='keep'}
local scratch_count,scratch_start=99,99
local scratch_args={[1]=nil,[2]=false,[3]='last'}
""" + code + """
assert(vm_stack[1]==nil and vm_stack[2]==false and vm_stack[3]=='last' and vm_stack[4]=='keep')
assert(scratch_count==3 and scratch_start==4)
""")

    def test_vararg_call_discard_keeps_nils_and_top(self):
        code, kind = lower("base=A[pc];R[base](helpers[27](top,base+1,R));top=(base-1);")
        self.assertEqual(kind, "VM_CALL_VAR_VOID")
        self.run_luau("""
local vm_stack={[2]=false,[3]='last'}
local scratch_base,scratch_top=99,3
local calls=0
local scratch_helpers={[27]=function(top,first,stack)
  assert(scratch_base==0 and top==3 and first==1 and stack==vm_stack)
  return table.unpack(stack,first,top)
end}
vm_stack[0]=function(...)
  calls+=1; assert(select('#',...)==3)
  local a,b,c=...; assert(a==nil and b==false and c=='last' and scratch_top==3)
  return 'discarded'
end
local original=vm_stack[0]
""" + code + "\nassert(calls==1 and vm_stack[0]==original and scratch_top==-1)\n")
