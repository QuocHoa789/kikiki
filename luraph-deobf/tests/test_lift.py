import json
import hashlib
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import lift
from lift_semantics import abstract_handler, lua_literal, parse_template
from roles import detect_roles


def semantic(text):
    kind, spec = parse_template(text)
    return kind, spec, {"A": "a", "B": "b", "C": "c", "KA": "ka", "KB": "kb"}


class CaptureSelectionTests(unittest.TestCase):
    def test_legacy_dump_remains_supported(self):
        dump = {'protos': {'1': {'ops': {'1': 0}}}}
        self.assertEqual(lift.select_capture_protos(dump, b'source'), (dump['protos'], {}))

    def test_bootstrap_and_foreign_makers_are_excluded(self):
        digest = hashlib.sha256(b'actual source').hexdigest()
        dump = {'protos': {'1': {}, '2': {}, '3': {}}, 'proto_metadata': {
            '1': {'kind': 'maker', 'source_sha256': digest},
            '2': {'kind': 'dispatch'},
            '3': {'kind': 'maker', 'source_sha256': 'foreign'},
        }}
        selected, excluded = lift.select_capture_protos(dump, b'actual source')
        self.assertEqual(selected, {'1': {}})
        self.assertEqual(set(excluded), {'2', '3'})

    def test_mismatched_source_is_rejected(self):
        dump = {'protos': {'1': {}}, 'proto_metadata': {
            '1': {'kind': 'maker', 'source_sha256': hashlib.sha256(b'actual').hexdigest()}}}
        with self.assertRaisesRegex(ValueError, 'source SHA-256'):
            lift.select_capture_protos(dump, b'wrong')


class SemanticsTests(unittest.TestCase):
    def test_branch_polarity(self):
        self.assertEqual(parse_template("ifV[A[n]]==KA[n]thenn=B[n];end;")[0], "JMP_IF")
        self.assertEqual(parse_template("ifV[A[n]]==KA[n]thenelsen=B[n];end;")[0], "JMP_IF_NOT")
        self.assertEqual(parse_template("ifnot(notV[A[n]])thenelsen=B[n];end;")[0], "JMP_IF_NOT")

    def test_parenthesized_arithmetic(self):
        kind, spec = parse_template("(V)[A[n]]=(V[B[n]]+V[C[n]]);")
        self.assertEqual((kind, spec["op"]), ("BINARY", "+"))
        self.assertEqual(parse_template("V[A[n]]=(KA[n]+V[B[n]]);")[0], "BINARY")

    def test_comparison_and_floor_division(self):
        for op in ["==", "~=", "<=", ">=", "<", ">", "//", ".."]:
            kind, spec = parse_template("V[A[n]]=V[B[n]]%sV[C[n]];" % op)
            self.assertEqual((kind, spec["op"]), ("BINARY", op))

    def test_table_writes(self):
        for statement in ["V[A[n]][KA[n]]=(V[B[n]]);", "V[A[n]][KA[n]]=KB[n];", "V[A[n]][V[B[n]]]=KA[n];"]:
            self.assertEqual(parse_template(statement)[0], "SETTABLE_VALUE")


    def test_fixed_calls_validate_arguments(self):
        self.assertEqual(parse_template("s_x=A[n];V[s_x]=V[s_x](V[s_x+1]);s_top=s_x;")[0], "CALL")
        self.assertEqual(parse_template("s_x=A[n];V[s_x](V[s_x+1],V[s_x+2]);s_top=s_x-1;")[0], "CALL_DISCARD")
        self.assertEqual(parse_template("s_x=A[n];V[s_x]=V[s_x](V[s_x+2]);s_top=s_x;")[0], "UNKNOWN")

    def test_numeric_loop_handlers_are_complete_matches(self):
        prep = "s_K={[4]=s_h,[5]=s_K,[1]=s_q,[3]=s_g};s_D=A[n];s_g=V[s_D+2]+0;s_q=V[s_D+1]+0;s_h=V[s_D]-s_g;n=B[n];"
        loop = "s_D=false;s_h+=s_g;ifs_g<=0thens_D=s_h>=s_q;elses_D=s_h<=s_q;end;ifnots_DthenelseV[A[n]+3]=s_h;n=B[n];end;"
        self.assertEqual(parse_template(prep)[0], "FORPREP")
        self.assertEqual(parse_template(loop)[0], "FORLOOP")
        self.assertEqual(parse_template(prep + "return;")[0], "UNKNOWN")

    def test_fixed_register_range_handlers(self):
        self.assertEqual(parse_template("fors_d=A[n],B[n]doV[s_d]=nil;end;")[0], "LOADNIL_RANGE")
        self.assertEqual(parse_template("fors_d=1,A[n]doV[s_d]=s_F[s_d];end;")[0], "COPYARGS")


    def test_no_partial_matches(self):
        for statement in [
            "V[A[n]]=V[B[n]];s_x=1;",
            "s_x=KA[n];for s_i=1,3 do V[A[n]]=V[B[n]];end;",
            "s_x=s_U[A[n]];V[B[n]]=s_x[1][s_x[3]];",
            "for s_i=A[n],B[n] do V[s_i]=nil;end;",
            "V[A[n]]=s_helpers[1](V[B[n]],KA[n]);",
        ]:
            self.assertEqual(parse_template(statement)[0], "UNKNOWN", statement)

    def test_global_requires_environment(self):
        self.assertEqual(parse_template("V[A[n]]=ENV[KA[n]];")[0], "GETGLOBAL")
        self.assertEqual(parse_template("V[A[n]]=s_W[B[n]];")[0], "UNKNOWN")

    def test_abstraction_has_no_identifier_collisions(self):
        roles = {"pc": "S", "reg_stack": "n", "env": "U", "oparr": "G", "operands": ["I", "X", "l"], "constants": ["G", "O", "y", "b"]}
        text, pmap = abstract_handler("D = I[S]; n[D] = C[27](n[D+1]);", roles)
        self.assertEqual(text, "s_D=A[n];V[s_D]=s_C[27](V[s_D+1]);")
        self.assertEqual(pmap, {"A": "I"})

    def test_abstraction_preserves_strings_and_fields(self):
        roles = {"pc": "S", "reg_stack": "n", "operands": ["I"], "constants": []}
        text, _ = abstract_handler('n[I[S]] = obj.n("S I n");', roles)
        self.assertIn('s_obj.n("S I n")', text)

    def test_environment_detection_is_not_scratch(self):
        text = ("while true do local W = OPS[pc]; if W<1 then "
                "R[A[pc]]=scratch[B[pc]]; else R[A[pc]]=globals[K[pc]]; "
                "scratch=R; R[B[pc]]=R[A[pc]]; end; pc+=1; end")
        roles = detect_roles(text)
        self.assertEqual(roles["reg_stack"], "R")
        self.assertEqual(roles["env"], "globals")
        self.assertEqual(roles["constants"], ["K"])
        self.assertEqual(roles["operands"], ["A", "B"])


class EmissionTests(unittest.TestCase):
    def make_lifter(self, arrays, templates, opcode_array="G"):
        return lift.Lifter(arrays, {op: semantic(t) for op, t in templates.items()}, opcode_array)

    def test_calls_are_not_repeated(self):
        lifter = self.make_lifter({"G": {"1": 1, "2": 2}, "a": {"1": 0, "2": 1}, "b": {"2": 0}},
                                 {1: "s_x=A[n];V[s_x]=V[s_x]();", 2: "V[A[n]]=V[B[n]];"})
        lifter.step(1); lifter.step(2)
        self.assertEqual(lifter.lines, ["r0 = (r0)()", "r1 = r0"])

    def test_allocations_and_table_reads_are_not_repeated(self):
        lifter = self.make_lifter({"G": {"1": 1, "2": 2, "3": 3, "4": 2}, "a": {"1": 0, "2": 1, "3": 2, "4": 3}, "b": {"2": 0, "3": 1, "4": 2}, "ka": {"3": "key"}},
                                 {1: "V[A[n]]={};", 2: "V[A[n]]=V[B[n]];", 3: "V[A[n]]=V[B[n]][KA[n]];"})
        for pc in range(1, 5): lifter.step(pc)
        self.assertEqual(sum(line.count("{}") for line in lifter.lines), 1)
        self.assertEqual(lifter.lines[-1], "r3 = r2")

    def test_jump_target_includes_pc_increment(self):
        lifter = self.make_lifter({"G": {"1": 1, "3": 2}, "a": {"1": 2}}, {1: "n=A[n];", 2: ""})
        lifter.step(1)
        self.assertEqual(lifter.lines, ["goto L3"])

    def test_jump_target_prepass_handles_sparse_pcs(self):
        with tempfile.TemporaryDirectory() as out:
            reports = {}
            lift.lift_proto(1, {"OPS": {"1": 1, "20": 2}, "a": {"1": 19}},
                            {1: semantic("n=A[n];"), 2: semantic("")}, out, "OPS", reports=reports)
            self.assertIn("::L20::", (Path(out) / "lifted_p1.lua").read_text())
            self.assertEqual(reports["1"]["unresolved"], 0)

    def test_condition_is_specialized_and_polarity_preserved(self):
        arrays = {"G": {"1": 1, "5": 2}, "a": {"1": 2}, "b": {"1": 4}, "ka": {"1": 24}}
        lifter = self.make_lifter(arrays, {1: "ifV[A[n]]==KA[n]thenn=B[n];end;", 2: ""})
        lifter.step(1)
        self.assertEqual(lifter.lines, ["if r2==24 then goto L5 end"])

    def test_not_spacing_does_not_modify_constant_string(self):
        arrays = {"G": {"1": 1, "2": 2}, "a": {"1": 0}, "b": {"1": 1}, "ka": {"1": "notV[A[n]]"}}
        lifter = self.make_lifter(arrays, {1: "ifnot(V[A[n]]==KA[n])thenn=B[n];end;", 2: ""})
        lifter.step(1)
        self.assertIn('not (r0=="notV[A[n]]")', lifter.lines[0])

    def test_literals_do_not_cross_a_join_or_unknown(self):
        arrays = {"G": {"1": 1, "2": 2, "3": 1, "4": 3, "5": 2}, "a": {"1": 0, "2": 1, "3": 0, "5": 2}, "b": {"2": 0, "5": 0}, "ka": {"1": 7, "3": 8}}
        lifter = self.make_lifter(arrays, {1: "V[A[n]]=KA[n];", 2: "V[A[n]]=V[B[n]];"})
        lifter.gototargets.add(2)
        for pc in range(1, 6): lifter.step(pc)
        self.assertIn("r1 = r0", lifter.lines)
        self.assertEqual(lifter.lines[-1], "r2 = r0")
        self.assertEqual(len(lifter.unresolved), 1)

    def test_nil_constant_is_valid_in_sparse_array(self):
        lifter = self.make_lifter({"G": {"1": 1}, "a": {"1": 0}, "ka": {}}, {1: "V[A[n]]=KA[n];"})
        lifter.step(1)
        self.assertEqual(lifter.lines, ["r0 = nil"])

    def test_missing_register_is_reported(self):
        lifter = self.make_lifter({"G": {"1": 1}, "a": {}, "ka": {}}, {1: "V[A[n]]=KA[n];"})
        lifter.step(1)
        self.assertEqual(len(lifter.unresolved), 1)
        self.assertNotIn("rNone", "\n".join(lifter.lines))

    def test_self_method_and_object_order(self):
        statement = "s_x=A[n];s_obj=V[B[n]];V[s_x+1]=s_obj;V[s_x]=s_obj[KA[n]];"
        lifter = self.make_lifter({"G": {"1": 1}, "a": {"1": 0}, "b": {"1": 2}, "ka": {"1": "method"}}, {1: statement})
        lifter.step(1)
        self.assertEqual(lifter.lines, ['r1 = r2\nr0 = (r2)["method"]'])


    def test_missing_jump_target_is_a_cfg_gap_not_unresolved_semantics(self):
        arrays = {"G": {"1": 1}, "a": {"1": 99}}
        lifter = self.make_lifter(arrays, {1: "n=A[n];"})
        lifter.step(1)
        self.assertEqual(lifter.lines, ["goto L100"])
        self.assertFalse(lifter.unresolved)
        self.assertEqual(lifter.edges, [{"pc": 1, "kind": "JMP", "successors": [100]}])

        with tempfile.TemporaryDirectory() as out:
            reports = {}
            lift.lift_proto(1, arrays, {1: semantic("n=A[n];")}, out, "G", reports=reports)
            cfg = json.loads((Path(out) / "cfg_p1.json").read_text())
            self.assertEqual(reports["1"]["unresolved"], 0)
            self.assertFalse(cfg["complete"])
            self.assertEqual(cfg["missing_edges"], [{"pc": 1, "target": 100}])

    def test_missing_conditional_jump_targets_keep_both_cfg_gaps(self):
        arrays = {"G": {"1": 1}, "a": {"1": 0}, "b": {"1": 99}, "ka": {"1": "key"}}
        lifter = self.make_lifter(arrays, {1: "ifV[A[n]]==KA[n]thenn=B[n];end;"})
        lifter.step(1)
        self.assertFalse(lifter.unresolved)
        self.assertEqual(lifter.edges[0]["successors"], [2, 100])

        with tempfile.TemporaryDirectory() as out:
            reports = {}
            lift.lift_proto(1, arrays, {1: semantic("ifV[A[n]]==KA[n]thenn=B[n];end;")},
                            out, "G", reports=reports)
            cfg = json.loads((Path(out) / "cfg_p1.json").read_text())
            self.assertEqual(cfg["missing_edges"], [{"pc": 1, "target": 2}, {"pc": 1, "target": 100}])
            self.assertFalse(cfg["complete"])

    @unittest.skipUnless(shutil.which("luau"), "Luau CLI not installed")
    def test_emitted_side_effects_in_luau(self):
        lifter = self.make_lifter({"G": {"1": 1, "2": 2}, "a": {"1": 0, "2": 1}, "b": {"2": 0}},
                                 {1: "s_x=A[n];V[s_x]=V[s_x]();", 2: "V[A[n]]=V[B[n]];"})
        lifter.step(1); lifter.step(2)
        source = "local calls=0\nlocal r0=function() calls+=1; return {} end\nlocal r1\n" + "\n".join(lifter.lines) + "\nassert(calls==1 and r0==r1)\n"
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "side_effects.luau"
            path.write_text(source)
            result = subprocess.run(["luau", str(path)], capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)



class LiteralTests(unittest.TestCase):
    def test_literals(self):
        self.assertEqual(lua_literal(True), "true")
        self.assertEqual(lua_literal(None), "nil")
        self.assertEqual(lua_literal(-0.0), "-0.0")
        self.assertEqual(lua_literal(math.inf), "(1/0)")
        self.assertEqual(lua_literal(-math.inf), "(-1/0)")
        self.assertEqual(lua_literal(math.nan), "(0/0)")
        self.assertEqual(lua_literal("\x001\n"), '"\\0001\\010"')
        self.assertNotIn("\\u", lua_literal("tiếng Việt"))

    @unittest.skipUnless(shutil.which("luau"), "Luau CLI not installed")
    def test_literal_bytes_in_luau(self):
        value = 'tiếng Việt\x00\x071\n"\\'
        expected = ",".join(str(b) for b in value.encode())
        source = "local s=%s\nlocal expected={%s}\nassert(#s==#expected)\nfor i,b in expected do assert(string.byte(s,i)==b) end\n" % (lua_literal(value), expected)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "literal.luau"
            path.write_text(source)
            result = subprocess.run(["luau", str(path)], capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
