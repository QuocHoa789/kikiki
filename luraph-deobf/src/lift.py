#!/usr/bin/env python3
"""Lift Luraph 14.9 VM dumps into conservative Lua analysis listings.

Usage: python3 src/lift.py <obfuscated.lua> <dump_dir> [outdir]

The listings use Lua 5.2-style labels/gotos, which Luau does not support.
Unresolved handlers remain explicit and are counted in lift_report.json;
these listings are not advertised as executable or complete source recovery.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import luraph_deobf as L
import roles as roles_mod
from lift_semantics import abstract_handler, lua_literal, parse_template
from control_flow import build_cfg

luaval = lua_literal


def per_handler_map(text, roles):
    return abstract_handler(text, roles)[1]


def instruction_pcs(arrays, opcode_array):
    return sorted(int(pc) for pc in arrays.get(opcode_array, {}))


class Lifter:
    def __init__(self, arrays, semantics, opcode_array="G", jump_offset=1, handlers=None):
        self.arr = arrays
        self.sem = semantics
        self.opcode_array = opcode_array
        self.jump_offset = jump_offset
        self.handlers = handlers or {}
        # Only immutable literals can be propagated. Re-emitting a call,
        # allocation, table read, or arithmetic expression can change behavior.
        self.reg = {}
        # Scratch aliases can reference the stack itself. Use one shared stack
        # representation throughout such listings, including ordinary ops.
        self.explicit_stack = any(kind == "SCRATCH" for kind, _, _ in semantics.values())
        self.lines = []
        self.gototargets = set()
        self.unresolved = []
        self.counts = Counter()
        self.edges = []

    def arrval(self, token, pc, pmap):
        name = pmap.get(token, token)
        values = self.arr.get(name, {})
        return values.get(str(pc), values.get(pc))

    def regname(self, idx):
        return "vm_stack[%d]" % idx if self.explicit_stack else "r%d" % idx

    def R(self, idx):
        return self.reg.get(idx, self.regname(idx))

    def emit(self, pc, text):
        if pc in self.gototargets:
            self.lines.append("::L%d::" % pc)
        if text:
            self.lines.append(text)

    def target(self, token, pc, pmap):
        value = self.arrval(token, pc, pmap)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or int(value) != value:
            raise ValueError("missing or non-integral jump operand %s" % token)
        return int(value) + self.jump_offset

    def operand(self, token, pc, pmap):
        value = self.arrval(token, pc, pmap)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or int(value) != value or value < 0:
            raise ValueError("missing or invalid register/count operand %s" % token)
        return int(value)

    def constant(self, token, pc, pmap):
        name = pmap.get(token, token)
        if name not in self.arr:
            raise ValueError("missing constant array %s" % name)
        return luaval(self.arrval(token, pc, pmap))

    def value(self, spec, pc, pmap):
        if spec["type"] == "constant":
            return self.constant(spec["token"], pc, pmap)
        return self.R(self.operand(spec["token"], pc, pmap))

    def scratch_atom(self, text, pc, pmap):
        """Render one operand in a proven scratch expression."""
        text = text.strip()
        if text == "V":
            return "vm_stack"
        if text.startswith("s_"):
            return "scratch_" + text[2:]
        if re.fullmatch(r"[A-F]\[n\]", text):
            return str(self.operand(text[0], pc, pmap))
        if re.fullmatch(r"K[A-Z]\[n\]", text):
            return self.constant(text[:2], pc, pmap)
        if text.isdigit():
            return text
        raise ValueError("unsupported scratch atom %s" % text)

    def scratch_index(self, text, pc, pmap):
        text = text.strip()
        if text.startswith("V[") or (text.startswith("s_") and "[" in text):
            return self.scratch_expr(text, pc, pmap)
        return self.scratch_atom(text, pc, pmap)

    def scratch_expr(self, text, pc, pmap):
        """Resolve a table-reference chain without evaluating it here."""
        text = text.strip()
        while text.startswith("(") and text.endswith(")"):
            depth = 0
            enclosed = True
            for index, char in enumerate(text):
                if char == "(":
                    depth += 1
                elif char == ")":
                    depth -= 1
                if depth == 0 and index != len(text) - 1:
                    enclosed = False
                    break
            if not enclosed or depth != 0:
                break
            text = text[1:-1].strip()
        match = re.match(r"^\(?\s*(V|s_\w+)\s*\)?", text)
        if not match:
            return self.scratch_atom(text, pc, pmap)
        expr = self.scratch_atom(match[1], pc, pmap)
        rest = text[match.end():]
        while rest:
            index = re.match(r"\[\s*(s_\w+|[A-F]\[n\]|K[A-Z]\[n\]|V\[[A-F]\[n\]\]|\d+)\s*\]", rest)
            if not index:
                raise ValueError("invalid scratch reference %s" % text)
            expr = "(%s)[%s]" % (expr, self.scratch_index(index[1], pc, pmap))
            rest = rest[index.end():]
        return expr

    def lower_scratch(self, pc, statements, pmap):
        """Materialize scratch reads exactly once, in handler order."""
        output = []
        for statement in statements:
            lhs, rhs = statement["lhs"], statement["rhs"]
            value = self.scratch_expr(rhs, pc, pmap)
            plain = re.fullmatch(r"s_(\w+)", lhs)
            if plain:
                output.append("scratch_%s = %s" % (lhs[2:], value))
                continue
            base = re.match(r"^\(?\s*(V|s_\w+)\s*\)?", lhs)
            if not base:
                raise ValueError("invalid scratch destination %s" % lhs)
            target = self.scratch_atom(base[1], pc, pmap)
            rest = lhs[base.end():]
            indexes = []
            while rest:
                index = re.match(r"\[\s*(s_\w+|[A-F]\[n\]|K[A-Z]\[n\]|V\[[A-F]\[n\]\]|\d+)\s*\]", rest)
                if not index:
                    raise ValueError("invalid scratch destination %s" % lhs)
                indexes.append(self.scratch_index(index[1], pc, pmap))
                rest = rest[index.end():]
            if not indexes:
                raise ValueError("missing scratch destination index")
            for index in indexes[:-1]:
                target = "(%s)[%s]" % (target, index)
            output.append("(%s)[%s] = %s" % (target, indexes[-1], value))
        self.reg.clear()
        self.emit(pc, ";\n".join(output) + ";")

    def condition(self, text, pc, pmap):
        # Add keyword spacing before substituting constants, so a string such
        # as "notV[A[n]]" is never accidentally rewritten as an expression.
        text = re.sub(r"not(?=not|\(|V\[|K[A-Z]\[|true|false|nil)", "not ", text)
        text = text.replace("and", " and ").replace("or", " or ")
        pattern = r"V\[([A-F])\[n\]\]|(K[A-Z])\[n\]"
        def substitute(match):
            if match[1]:
                return self.R(self.operand(match[1], pc, pmap))
            return self.constant(match[2], pc, pmap)
        return re.sub(pattern, substitute, text)

    def unknown(self, pc, opcode, reason):
        self.reg.clear()
        self.counts["UNKNOWN"] += 1
        handler = self.handlers.get(opcode, "")
        self.unresolved.append({"pc": pc, "opcode": opcode, "reason": reason, "handler": handler})
        note = "-- UNRESOLVED pc=%d opcode=%s: %s" % (pc, opcode, reason)
        if handler:
            note += "\n-- VM handler: " + handler.replace("\n", " ").replace("\r", " ")
        self.emit(pc, note)

    def step(self, pc):
        if pc in self.gototargets:
            # A jump may arrive with different values from linear fallthrough.
            self.reg.clear()
        opcode = self.arrval(self.opcode_array, pc, {})
        kind, spec, pmap = self.sem.get(opcode, ("UNKNOWN", {}, {}))
        if kind == "UNKNOWN":
            self.unknown(pc, opcode, "handler has no proven lowering")
            return
        try:
            self.lower(pc, kind, spec, pmap)
        except (ValueError, TypeError, KeyError, OverflowError) as exc:
            self.unknown(pc, opcode, str(exc))
        else:
            self.counts[kind] += 1

    def lower(self, pc, kind, spec, pmap):
        def operand(token):
            return self.operand(token, pc, pmap)
        def value(vspec):
            return self.value(vspec, pc, pmap)
        def write(dst, expr, literal=False):
            # All RHS operands have been evaluated before the destination dies.
            self.reg.pop(dst, None)
            if literal:
                self.reg[dst] = expr
            self.emit(pc, "%s = %s" % (self.regname(dst), expr))

        if kind == "MOVE":
            dst, src = operand(spec["dst"]), operand(spec["src"])
            write(dst, self.R(src), literal=src in self.reg)
        elif kind == "LOADK":
            write(operand(spec["dst"]), self.constant(spec["carr"], pc, pmap), literal=True)
        elif kind == "LOADNIL":
            write(operand(spec["dst"]), "nil", literal=True)
        elif kind == "NEWTABLE":
            write(operand(spec["dst"]), "{}")
        elif kind == "BINARY":
            expr = "(%s) %s (%s)" % (value(spec["a"]), spec["op"], value(spec["b"]))
            dst = operand(spec["dst"])
            self.reg.clear()  # arithmetic/comparisons may invoke metamethods
            write(dst, expr)
        elif kind == "GETTABLE_VALUE":
            dst = operand(spec["dst"])
            expr = "(%s)[%s]" % (self.R(operand(spec["table"])), value(spec["key"]))
            self.reg.clear()
            write(dst, expr)
        elif kind == "SETTABLE_VALUE":
            text = "(%s)[%s] = %s" % (self.R(operand(spec["table"])), value(spec["key"]), value(spec["value"]))
            self.reg.clear()
            self.emit(pc, text)
        elif kind == "GETGLOBAL":
            dst = operand(spec["dst"])
            name = self.arrval(spec["carr"], pc, pmap)
            self.constant(spec["carr"], pc, pmap)  # validate the array
            # Always retain the environment lookup, including reserved words
            # and names shadowed by the synthetic register variables.
            expr = "env[%s]" % luaval(name)
            self.reg.clear()
            write(dst, expr)
        elif kind in ("CALL", "CALL_DISCARD", "CALL_RANGE_RET", "CALL_RANGE_VOID"):
            dst = operand(spec["dst"])
            nargs = spec.get("nargs")
            if nargs is None:
                nargs = operand(spec["count"]) - 1
            if nargs < 0 or nargs > 10000:
                raise ValueError("invalid fixed call argument count")
            args = [self.R(dst + i + 1) for i in range(nargs)]
            call = "(%s)(%s)" % (self.R(dst), ", ".join(args))
            self.reg.clear()
            if kind in ("CALL", "CALL_RANGE_RET"):
                write(dst, call)
            else:
                self.emit(pc, call)
        elif kind in ("LEN", "NOT", "UNM"):
            dst = operand(spec["dst"])
            expr = "%s (%s)" % ({"LEN": "#", "NOT": "not", "UNM": "-"}[kind], self.R(operand(spec["src"])))
            self.reg.clear()
            write(dst, expr)
        elif kind == "SELF":
            dst = operand(spec["dst"])
            obj = self.R(operand(spec["obj"]))
            key = self.constant(spec["carr"], pc, pmap)
            self.reg.clear()
            # Two statements preserve the original assignment order even if
            # the method's __index metamethod can observe the register stack.
            self.emit(pc, "%s = %s\n%s = (%s)[%s]" % (self.regname(dst + 1), obj, self.regname(dst), obj, key))
        elif kind == "SCRATCH":
            self.lower_scratch(pc, spec["statements"], pmap)
        elif kind in ("JMP", "JMP_IF", "JMP_IF_NOT"):
            target = self.target(spec["tgt"], pc, pmap)
            if str(target) not in self.arr[self.opcode_array] and target not in self.arr[self.opcode_array]:
                raise ValueError("jump target L%d absent from dump" % target)
            if kind == "JMP":
                text = "goto L%d" % target
                successors = [target]
            else:
                condition = self.condition(spec["cond"], pc, pmap)
                if kind == "JMP_IF_NOT":
                    condition = "not (%s)" % condition
                text = "if %s then goto L%d end" % (condition, target)
                successors = sorted({pc + 1, target})
            self.edges.append({"pc": pc, "kind": kind, "successors": successors})
            self.reg.clear()
            self.emit(pc, text)
        elif kind == "EMPTY":
            self.emit(pc, "-- pc %d: no operation" % pc)
        else:
            raise ValueError("unsupported semantic kind %s" % kind)


def lift_proto(num, arrays, semantics, outdir, opcode_array="G", jump_offset=1, handlers=None, reports=None):
    pcs = instruction_pcs(arrays, opcode_array)
    if not pcs:
        return 0
    lifter = Lifter(arrays, semantics, opcode_array, jump_offset, handlers)
    for pc in pcs:
        opcode = lifter.arrval(opcode_array, pc, {})
        kind, spec, pmap = semantics.get(opcode, ("UNKNOWN", {}, {}))
        if kind in ("JMP", "JMP_IF", "JMP_IF_NOT"):
            try:
                lifter.gototargets.add(lifter.target(spec["tgt"], pc, pmap))
            except (ValueError, TypeError, OverflowError):
                pass
    for pc in pcs:
        lifter.step(pc)
    unsupported = len(lifter.unresolved)
    cfg = build_cfg(pcs, lifter.edges, lifter.unresolved)
    cfg_path = Path(outdir) / ("cfg_p%s.json" % num)
    cfg_path.write_text(json.dumps(cfg, indent=2) + "\n")
    report = {"instructions": len(pcs), "lowered": len(pcs) - unsupported,
              "unresolved": unsupported, "complete": unsupported == 0,
              "semantic_counts": dict(lifter.counts), "unresolved_instructions": lifter.unresolved,
              "control_flow": lifter.edges, "cfg": cfg_path.name}
    if reports is not None:
        reports[str(num)] = report
    header = ["-- Luraph 14.9 analysis listing - proto #%s" % num,
              "-- %d instructions; %d lowered; %d UNRESOLVED" % (len(pcs), len(pcs) - unsupported, unsupported),
              "-- Lua 5.2-style labels/gotos; not executable Luau or complete source recovery.",
               "-- env denotes the original VM environment."]
    if lifter.explicit_stack:
        header.append("-- vm_stack is the shared VM register storage; scratch_* are dispatch locals.")
    path = Path(outdir) / ("lifted_p%s.lua" % num)
    path.write_text("\n".join(header + lifter.lines) + "\n", encoding="utf-8")
    return len(lifter.lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("obfuscated")
    parser.add_argument("dump_dir")
    parser.add_argument("outdir", nargs="?")
    parser.add_argument("--strict", action="store_true", help="exit 2 if any instruction is unresolved")
    args = parser.parse_args(argv)
    outdir = Path(args.outdir or args.dump_dir)
    outdir.mkdir(parents=True, exist_ok=True)
    protos = json.loads((Path(args.dump_dir) / "protos.json").read_text())["protos"]
    data = Path(args.obfuscated).read_text(encoding="latin-1")
    roles = roles_mod.detect_roles(data)
    if not roles:
        parser.error("inline VM roles not found; extract the compression wrapper's stage-2 loader first")
    opcode_array = roles["oparr"]
    observed = [int(v) for arrays in protos.values() for v in arrays.get(opcode_array, {}).values()]
    if not observed:
        parser.error("dump has no instructions for detected opcode array %r; check source/dump pairing" % opcode_array)
    opmap = L.recover_opmap(args.obfuscated, str(outdir), max_opcode=max(observed))
    if not opmap:
        parser.error("dispatch handlers not found")
    semantics, handlers = {}, {}
    for opcode, source in opmap.items():
        text, pmap = abstract_handler(source, roles)
        kind, spec = parse_template(text, roles)
        semantics[opcode] = kind, spec, pmap
        handlers[opcode] = text
    print("[*] roles:", roles)
    print("[*] %d handlers; opcode array %s" % (len(opmap), opcode_array))
    reports = {}
    for num in sorted(protos, key=int):
        n = lift_proto(num, protos[num], semantics, outdir, opcode_array, handlers=handlers, reports=reports)
        if n:
            info = reports[num]
            print("[*] proto #%s: %d/%d lowered; %d unresolved" % (num, info["lowered"], info["instructions"], info["unresolved"]))
    unresolved = sum(r["unresolved"] for r in reports.values())
    report = {"source": str(args.obfuscated), "opcode_array": opcode_array,
              "format": "lua-analysis-listing", "executable": False,
              "complete": unresolved == 0, "unresolved": unresolved, "protos": reports}
    (outdir / "lift_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print("[*] report:", outdir / "lift_report.json")
    if args.strict and unresolved:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
