#!/usr/bin/env python3
"""Lift Luraph 14.9 VM dumps into conservative Lua analysis listings.

Usage: python3 src/lift.py <obfuscated.lua> <dump_dir> [outdir]

The listings use Lua 5.2-style labels/gotos, which Luau does not support.
Unresolved handlers remain explicit and are counted in lift_report.json;
these listings are not advertised as executable or complete source recovery.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import luraph_deobf as L
import roles as roles_mod
from lift_semantics import (abstract_handler, abstract_handler_spaced,
                            lua_literal, parse_guarded_body, parse_template)
from control_flow import build_cfg
from structured_handlers import (RULES as STRUCTURED_RULES, render_structured,
                                 render_guard)
from parse_dispatch import tokenize
from register_ir import build_register_ir
from ssa import build_ssa

luaval = lua_literal


def select_capture_protos(dump, source):
    """Do not apply one VM's handlers to bootstrap or foreign-chunk records."""
    protos = dump['protos']
    metadata = dump.get('proto_metadata', {})
    if not any(info.get('source_sha256') for info in metadata.values()):
        return protos, {}
    digest = hashlib.sha256(source).hexdigest()
    selected, excluded = {}, {}
    for pi, arrays in protos.items():
        info = metadata.get(pi, {})
        if info.get('kind') == 'maker' and info.get('source_sha256') == digest:
            selected[pi] = arrays
        else:
            excluded[pi] = 'capture is not from a proved maker in the selected source'
    if not selected:
        raise ValueError('no captured maker matches the selected source SHA-256; check source/dump pairing')
    return selected, excluded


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
        self.explicit_stack = any(kind in ("SCRATCH", "SETSTACK", "FORPREP", "FORLOOP", "FORRESTORE", "COPYARGS", "LOADNIL_RANGE",
                                           "SCRATCH_CALL", "SCRATCH_COMPOUND", "SCRATCH_COMPOUND_WRITE",
                                           "CALL_RANGE_HELPER", "CALL_STACK_HELPER", "CALL_RANGE_RET", "CALL_RANGE_VOID",
                                           "CLOSE_UPVALUES", "VM_RETURN", "VM_CALL_MULTI", "VM_CLOSURE", "VARARG",
                                           "VM_ITER_PREP", "VM_ITER_LOOP", "VM_UPVALUE_SETTABLE", "LOADNIL_SCRATCH",
                                            "VM_HELPER_STORE", "VM_HELPER_CALL", "SCRATCH_DIV", "VM_ARRAY_REF", "VM_STACK_REF",
                                            "VARARG_FIXED", "VM_CALL_VAR_VOID", "GUARDED",
                                             "GUARDED_JUMP", "VM_GUARDED_GETTABLE")
                                   or kind in ("VM_GUARDED_SET", "VM_GUARDED_SET_CONST",
                                               "VM_GUARDED_ENV_STORE", "VM_GUARDED_STACK_REF")
                                   for kind, _, _ in semantics.values())
        self.lines = []
        self.gototargets = set()
        self.unresolved = []
        self.opaque = []
        self.counts = Counter()
        self.edges = []
        self.context_dependencies = []
        self.previous_pc = None

    def arrval(self, token, pc, pmap):
        name = pmap.get(token, token)
        values = self.arr.get(name, {})
        return values.get(str(pc), values.get(pc))

    def regname(self, idx):
        return "vm_stack[%d]" % idx if self.explicit_stack else "r%d" % idx

    def R(self, idx):
        return self.regname(idx) if self.explicit_stack else self.reg.get(idx, self.regname(idx))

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
        if text == "ENV":
            return "env"
        if text in ("nil", "true", "false", "{}"):
            return text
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
        match = re.match(r"^\(?\s*(V|ENV|s_\w+)\s*\)?", text)
        if not match:
            return self.scratch_atom(text, pc, pmap)
        expr = self.scratch_atom(match[1], pc, pmap)
        rest = text[match.end():]
        while rest:
            index = re.match(r"\[\s*(s_\w+|s_\w+\[(?:[A-F]\[n\]|K[A-Z]\[n\]|\d+)\]|[A-F]\[n\]|K[A-Z]\[n\]|V\[[A-F]\[n\]\]|\d+)\s*\]", rest)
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
                index = re.match(r"\[\s*(s_\w+|s_\w+\[(?:[A-F]\[n\]|K[A-Z]\[n\]|\d+)\]|[A-F]\[n\]|K[A-Z]\[n\]|V\[[A-F]\[n\]\]|\d+)\s*\]", rest)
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

    def lower_numeric_loop(self, pc, kind, spec, pmap):
        names = {key: "scratch_" + val[2:] for key, val in spec.items() if val.startswith("s_")}
        target = None
        if kind != "FORRESTORE":
            base = self.operand(spec["base_array"], pc, pmap)
            target = self.target(spec["tgt"], pc, pmap)
            if target not in instruction_pcs(self.arr, self.opcode_array):
                raise ValueError("jump target L%d absent from dump" % target)
        if kind == "FORPREP":
            state, index, limit, step, tmp = (names[k] for k in ("state", "index", "limit", "step", "base"))
            output = ["%s = {[4]=%s, [5]=%s, [1]=%s, [3]=%s};" % (state, index, state, limit, step),
                      "%s = %d;" % (tmp, base),
                      "%s = vm_stack[%s + 2] + 0;" % (step, tmp),
                      "%s = vm_stack[%s + 1] + 0;" % (limit, tmp),
                      "%s = vm_stack[%s] - %s;" % (index, tmp, step),
                      "goto L%d" % target]
            successors = [target]
        elif kind == "FORLOOP":
            test, index, step, limit = (names[k] for k in ("test", "index", "step", "limit"))
            output = ["%s = false;" % test,
                      "%s = %s + %s;" % (index, index, step),
                      "if %s <= 0 then %s = %s >= %s else %s = %s <= %s end;" %
                      (step, test, index, limit, test, index, limit),
                      "if %s then vm_stack[%d] = %s; goto L%d end" % (test, base + 3, index, target)]
            successors = sorted({pc + 1, target})
        else:
            state = names["state"]
            output = ["%s = %s[%d];" % (names[k], state, field)
                      for k, field in (("index", 4), ("limit", 1), ("step", 3))]
            output.append("%s = %s[5];" % (state, state))
        if target is not None:
            self.edges.append({"pc": pc, "kind": kind, "successors": successors})
        self.reg.clear()
        self.emit(pc, "\n".join(output))

    def lower_range(self, pc, kind, spec, pmap):
        first = self.operand(spec["first"], pc, pmap) if kind == "LOADNIL_RANGE" else 1
        if kind == "LOADNIL_RANGE":
            last = self.operand(spec["last"], pc, pmap)
            text = "for scratch_i = %d, %d do vm_stack[scratch_i] = nil end" % (first, last)
        else:
            count = self.operand(spec["count"], pc, pmap)
            source = "scratch_%s" % spec["source"][2:]
            text = "for scratch_i = 1, %d do vm_stack[scratch_i] = %s[scratch_i] end" % (count, source)
        self.reg.clear()
        self.emit(pc, text)

    def lower_scratch_call(self, pc, kind, spec, pmap):
        if kind == "SCRATCH_CALL":
            result = "scratch_%s" % spec["result"][2:]
            table = "scratch_%s" % spec["table"][2:]
            key = "scratch_%s" % spec["key"][2:]
            target = "scratch_%s" % spec["target"][2:]
            slot = "scratch_%s" % spec["slot"][2:]
            text = "%s = %s[%s];\n%s = %s();\n(%s)[%s] = %s;" % (
                result, table, key, result, result, target, slot, result)
        else:
            first = "scratch_%s" % spec["first"][2:]
            second = "scratch_%s" % spec["second"][2:]
            if kind == "SCRATCH_COMPOUND_WRITE":
                const = self.constant(spec["const"][:2], pc, pmap)
                text = "%s = %s;\n%s = %s %s %s;\n(scratch_%s)[scratch_%s] = %s;" % (
                    first, const, second, second, spec["op"], first,
                    spec["target"][2:], spec["slot"][2:], second)
            else:
                table = "scratch_%s" % spec["table"][2:]
                key = "scratch_%s" % spec["key"][2:]
                text = "%s = %s[%s];\n%s = %s %s %s;" % (
                    first, table, key, second, second, spec["op"], first)
        self.reg.clear()
        self.emit(pc, text)

    def lower_helper_call(self, pc, kind, spec, pmap):
        dst = self.operand("A", pc, pmap)
        temp = "scratch_%s" % spec["dst"][2:]
        if kind == "CALL_RANGE_HELPER":
            helper = "scratch_%s" % spec["helper"]
            base = "scratch_%s" % spec["base"]
            text = ("%s = %d;\nvm_stack[%s] = vm_stack[%s](%s[27](%s, %s + 1, vm_stack));\n"
                    "%s = %s;" % (temp, dst, temp, temp, helper, base, temp, base, temp))
        else:
            slot = self.operand("B", pc, pmap)
            helper = "scratch_%s" % spec["helper"]
            base = "scratch_%s" % spec["base"]
            slotname = "scratch_%s" % spec["slot"][2:]
            value = "scratch_%s" % spec["value"][2:]
            text = "%s = %d;\n%s = %d;\n%s = vm_stack[%s];\n%s[59](vm_stack, %s + 1, %s, %s + 1, %s);" % (
                temp, dst, slotname, slot, value, temp, helper, temp, base, slotname, value)
        self.reg.clear()
        self.emit(pc, text)

    def lower_upvalue_close(self, pc, kind, spec, pmap):
        def expr(text):
            # Expressions have already been fully matched against the return
            # protocol, not arbitrary source. Substitute operands before names.
            text = re.sub(r"([A-F])\[n\]", lambda m: str(self.operand(m[1], pc, pmap)), text)
            return re.sub(r"s_(\w+)", r"scratch_\1", text)
        output = ["do"]
        for item in spec["prefix"]:
            output.append("%s%s = %s;" % ("local " if spec["scoped"] else "", expr(item["lhs"]), expr(item["rhs"])))
        close = spec["close"]
        opened, key, cell, minimum = (expr(close[k]) for k in ("open", "key", "cell", "minimum"))
        output.extend(["if %s then" % opened,
                       "  for %s, %s in %s do" % (key, cell, opened),
                       "    if %s >= %s then" % (key, minimum),
                       "      %s[1] = %s;" % (cell, cell),
                       "      %s[2] = vm_stack[%s];" % (cell, key),
                       "      %s[3] = 2;" % cell,
                       "      %s[%s] = nil;" % (opened, key),
                       "    end", "  end", "end"])
        for item in spec["suffix"]:
            output.append("%s = %s;" % (expr(item["lhs"]), expr(item["rhs"])))
        if kind == "VM_RETURN":
            output.append("return%s;" % (" " + ", ".join(expr(x) for x in spec["returns"]) if spec["returns"] else ""))
            self.edges.append({"pc": pc, "kind": kind, "successors": [], "protocol": "vm-internal"})
        output.append("end;")
        self.reg.clear()
        self.emit(pc, "\n".join(output))

    def lower_multireturn_call(self, pc, spec, pmap):
        n = {key: "scratch_" + val[2:] for key, val in spec.items()}
        dst, nargs, nrets, top, last, results, helper, loop = (
            n[k] for k in ("dst", "nargs", "nrets", "top", "last", "results", "helpers", "loop"))
        output = ["%s = %d;" % (dst, self.operand("A", pc, pmap)),
                  "%s = %d;" % (nargs, self.operand("B", pc, pmap)),
                  "%s = %d;" % (nrets, self.operand("C", pc, pmap)),
                  "if %s ~= 0 then %s = %s + %s - 1 end;" % (nargs, top, dst, nargs),
                  "%s, %s = nil;" % (last, results),
                  "if %s ~= 1 then" % nargs,
                  "  %s, %s = %s[57](vm_stack[%s](%s[27](%s, %s + 1, vm_stack)));" %
                  (last, results, helper, dst, helper, top, dst),
                  "else", "  %s, %s = %s[57](vm_stack[%s]());" % (last, results, helper, dst), "end;",
                  "if %s ~= 1 then" % nrets,
                  "  if %s == 0 then" % nrets,
                  "    %s = %s + %s - 1; %s = %s;" % (last, last, dst, top, last),
                  "  else", "    %s = %s + %s - 2; %s = %s + 1;" % (last, dst, nrets, top, last),
                  "  end;", "  %s = 0;" % nargs,
                  "  for %s = %s, %s do" % (loop, dst, last),
                  "    %s = %s + 1; vm_stack[%s] = %s[%s];" % (nargs, nargs, loop, results, nargs),
                  "  end;", "else", "  %s = %s - 1;" % (top, dst), "end;"]
        self.reg.clear()
        self.emit(pc, "\n".join(output))

    def lower_structured(self, pc, kind, spec, pmap):
        item = STRUCTURED_RULES[spec["rule"]]
        dependencies = []
        def resolve(category, token):
            if category == "literal":
                return token
            if category == "scratch":
                return "scratch_" + token[2:]
            if category == "operand":
                return str(self.operand(token, pc, pmap))
            if category == "target":
                target = self.target(token, pc, pmap)
                return str(target)
            if category == "constant":
                return self.constant(token, pc, pmap)
            name = pmap.get(token, token)
            if name not in self.arr:
                raise ValueError("missing context array %s" % name)
            reference = "vm_arrays[%s]" % luaval(name)
            dependency = {"array": name, "kind": category}
            if category == "reference":
                # Keep proto identity and open-upvalue sharing. A truncated
                # textual table dump must never be turned into a new literal.
                reference += "[%d]" % pc
                dependency["pc"] = pc
                if not isinstance(self.arrval(token, pc, pmap), dict):
                    return self.constant(token, pc, pmap)
            dependencies.append(dependency)
            return reference
        text = render_structured(spec, resolve)
        if item["jump"]:
            target = self.target(spec["bindings"]["target"], pc, pmap)
            successors = [target] if item["jump"] == "unconditional" else sorted({pc + 1, target})
            self.edges.append({"pc": pc, "kind": kind, "successors": successors})
        if item.get("flow") == "return-conditional":
            self.edges.append({"pc": pc, "kind": kind, "successors": [pc + 1],
                               "possible_exits": ["return"]})
        self.context_dependencies.extend(dep for dep in dependencies if dep not in self.context_dependencies)
        self.reg.clear()
        self.emit(pc, text)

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
        if pc in self.gototargets or (self.previous_pc is not None and pc != self.previous_pc + 1):
            # A jump may arrive with different values from linear fallthrough.
            self.reg.clear()
        self.previous_pc = pc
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
            if literal and not self.explicit_stack:
                self.reg[dst] = expr
            self.emit(pc, "%s = %s" % (self.regname(dst), expr))

        if "rule" in spec:
            self.lower_structured(pc, kind, spec, pmap)
        elif kind == "MOVE":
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
        elif kind == "SETSTACK":
            dst = operand(spec["dst"])
            expr = self.scratch_expr(spec["value"], pc, pmap)
            self.reg.clear()
            self.emit(pc, "%s = %s" % (self.regname(dst), expr))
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
            if self.explicit_stack:
                temp = "scratch_%s" % spec["temp"][2:]
                output = ["%s = %d;" % (temp, dst)]
                if kind in ("CALL_RANGE_RET", "CALL_RANGE_VOID"):
                    count = operand(spec["count"])
                    top = "scratch_%s" % spec["top_temp"][2:]
                    output.append("%s = %s + %d - 1;" % (top, temp, count))
                    args = "scratch_%s[%s](%s, %s + 1, vm_stack)" % (
                        spec["helper"][2:], spec["helper_index"], top, temp)
                    tail = "%s = %s%s;" % (top, temp, "" if kind == "CALL_RANGE_RET" else " - 1")
                else:
                    args = ", ".join("vm_stack[%s + %d]" % (temp, i + 1) for i in range(spec["nargs"]))
                    tail = re.sub(r"s_(\w+)", r"scratch_\1", spec["tail"])
                call = "vm_stack[%s](%s)" % (temp, args)
                output.append(("vm_stack[%s] = " % temp if kind in ("CALL", "CALL_RANGE_RET") else "") + call + ";")
                if tail:
                    output.append(tail)
                self.reg.clear()
                self.emit(pc, "\n".join(output))
                return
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
            if self.explicit_stack:
                temp = "scratch_%s" % spec["temp"][2:]
                object_temp = "scratch_%s" % spec["object_temp"][2:]
                self.emit(pc, "%s = %d;\n%s = %s;\nvm_stack[%s + 1] = %s;\nvm_stack[%s] = %s[%s];" % (
                    temp, dst, object_temp, obj, temp, object_temp, temp, object_temp, key))
            else:
                self.emit(pc, "%s = %s\n%s = (%s)[%s]" % (self.regname(dst + 1), obj, self.regname(dst), obj, key))
        elif kind == "SCRATCH":
            self.lower_scratch(pc, spec["statements"], pmap)
        elif kind in ("FORPREP", "FORLOOP", "FORRESTORE"):
            self.lower_numeric_loop(pc, kind, spec, pmap)
        elif kind in ("LOADNIL_RANGE", "COPYARGS"):
            self.lower_range(pc, kind, spec, pmap)
        elif kind in ("SCRATCH_CALL", "SCRATCH_COMPOUND", "SCRATCH_COMPOUND_WRITE"):
            self.lower_scratch_call(pc, kind, spec, pmap)
        elif kind in ("CALL_RANGE_HELPER", "CALL_STACK_HELPER"):
            self.lower_helper_call(pc, kind, spec, pmap)
        elif kind in ("CLOSE_UPVALUES", "VM_RETURN"):
            self.lower_upvalue_close(pc, kind, spec, pmap)
        elif kind == "VM_CALL_MULTI":
            self.lower_multireturn_call(pc, spec, pmap)
        elif kind in ("JMP", "JMP_IF", "JMP_IF_NOT"):
            target = self.target(spec["tgt"], pc, pmap)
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
        elif kind == "GUARDED":
            def resolve_guard(category, token):
                if category == "scratch":
                    return "scratch_" + token[2:]
                raise ValueError("unsupported guard binding %s" % category)

            prefix = "\n".join(render_guard(item, resolve_guard)
                                for item in spec["guards"])
            start = len(self.lines)
            edge_count = len(self.edges)
            dependency_count = len(self.context_dependencies)
            previous_registers = dict(self.reg)
            inner_kind, inner_spec = spec["inner"]
            try:
                self.lower(pc, inner_kind, inner_spec, pmap)
            except Exception:
                del self.lines[start:]
                del self.edges[edge_count:]
                del self.context_dependencies[dependency_count:]
                self.reg = previous_registers
                raise
            insertion = start + int(start < len(self.lines)
                                     and self.lines[start].startswith("::L"))
            self.lines.insert(insertion, prefix)
        elif kind in ("GUARDED_RAW", "CONTEXT_OPAQUE"):
            def resolve_guard(category, token):
                if category == "scratch":
                    return "scratch_" + token[2:]
                raise ValueError("unsupported guard binding %s" % category)

            # The full spaced source already contains the peeled guard.  A
            # manually constructed spec without it still renders guard + body.
            context = spec.get("context")
            guard = (render_guard(spec["guard"], resolve_guard) + "\n"
                     if kind == "GUARDED_RAW" and context is None else "")
            body = self.render_context_body(context if context is not None else spec["body"],
                                            pc, pmap)
            self.opaque.append({"pc": pc, "opcode": self.arrval(self.opcode_array, pc, {}),
                                "kind": kind,
                                "reason": "context-preserving body; inner semantics not specialized"})
            self.reg.clear()
            self.emit(pc, guard + body)
        elif kind == "GUARDED_JUMP":
            condition = self.render_guard_expression(spec["cond"], pc, pmap)
            body = self.render_guard_expression(spec["body"], pc, pmap)
            target = self.target(spec["tgt"], pc, pmap)
            self.edges.append({"pc": pc, "kind": kind,
                               "successors": sorted({pc + 1, target})})
            self.reg.clear()
            self.emit(pc, "if %s then\n%s\nelse\n  goto L%d\nend" %
                      (condition, body, target))
        else:
            raise ValueError("unsupported semantic kind %s" % kind)

    def render_guard_expression(self, text, pc, pmap):
        """Render a restricted shared-state expression without evaluating it."""
        tokens = tokenize(text)
        rendered = []
        index = 0
        while index < len(tokens):
            kind, value = tokens[index]
            if (kind == "id" and value in "ABCDEF" and
                    index + 3 < len(tokens) and
                    tokens[index + 1] == ("op", "[") and
                    tokens[index + 2] == ("id", "n") and
                    tokens[index + 3] == ("op", "]")):
                rendered.append(str(self.operand(value, pc, pmap)))
                index += 4
                continue
            if (kind == "id" and re.fullmatch(r"K[A-Z]", value) and
                    index + 3 < len(tokens) and
                    tokens[index + 1] == ("op", "[") and
                    tokens[index + 2] == ("id", "n") and
                    tokens[index + 3] == ("op", "]")):
                rendered.append(self.constant(value, pc, pmap))
                index += 4
                continue
            if kind == "id":
                if value.startswith("s_"):
                    rendered.append("scratch_" + value[2:])
                elif value == "V":
                    rendered.append("vm_stack")
                elif value == "ENV":
                    rendered.append("env")
                elif value in "ABCDEF" or re.fullmatch(r"K[A-Z]", value) or value == "n":
                    raise ValueError("unresolved VM identifier in guarded expression: %s" % value)
                else:
                    raise ValueError("unsupported identifier in guarded expression: %s" % value)
            elif kind == "num":
                rendered.append(str(value))
            else:
                rendered.append(str(value))
            index += 1
        return " ".join(rendered)

    def context_constant(self, token, pc, pmap):
        """Inline scalar constants; retain real table identity through context.

        A table or function constant in the dump only has a context identifier,
        so substituting a literal would invent a new object.  Keep an indexed
        reference to the original VM array instead.
        """
        try:
            return self.constant(token, pc, pmap)
        except ValueError:
            name = pmap.get(token, token)
            if name not in self.arr:
                raise
            dependency = {"array": name, "kind": "opaque-constant", "pc": pc}
            if dependency not in self.context_dependencies:
                self.context_dependencies.append(dependency)
            return "vm_arrays[%s][%d]" % (luaval(name), pc)

    def render_context_body(self, text, pc, pmap):
        """Render an opaque handler while retaining live VM context.

        This path does not infer register semantics.  It only substitutes the
        already-proved dispatch operands/constants and renames captured locals
        and VM arrays, leaving calls, loops, returns and shared-state effects
        in their original order for the analysis listing.
        """
        tokens = tokenize(text)
        rendered = []
        index = 0
        while index < len(tokens):
            kind, value = tokens[index]
            if (kind == "id" and value in "ABCDEF" and
                    index + 3 < len(tokens) and
                    tokens[index + 1] == ("op", "[") and
                    tokens[index + 2] == ("id", "n") and
                    tokens[index + 3] == ("op", "]")):
                rendered.append(str(self.operand(value, pc, pmap)))
                index += 4
                continue
            if (kind == "id" and re.fullmatch(r"K[A-Z]", value) and
                    index + 3 < len(tokens) and
                    tokens[index + 1] == ("op", "[") and
                    tokens[index + 2] == ("id", "n") and
                    tokens[index + 3] == ("op", "]")):
                rendered.append(self.context_constant(value, pc, pmap))
                index += 4
                continue
            if kind == "id":
                if value.startswith("s_"):
                    rendered.append("scratch_" + value[2:])
                elif value == "V":
                    rendered.append("vm_stack")
                elif value == "ENV":
                    rendered.append("env")
                elif value == "n":
                    rendered.append("vm_pc")
                elif value in "ABCDEF" or re.fullmatch(r"K[A-Z]", value):
                    array_name = pmap.get(value)
                    if not array_name or array_name not in self.arr:
                        raise ValueError("unresolved VM array reference %s" % value)
                    rendered.append("vm_arrays[%s]" % luaval(array_name))
                    dependency = {"array": array_name, "kind": "opaque-reference", "pc": pc}
                    if dependency not in self.context_dependencies:
                        self.context_dependencies.append(dependency)
                else:
                    rendered.append(value)
            else:
                rendered.append(str(value))
            index += 1
        return " ".join(rendered)


def lift_proto(num, arrays, semantics, outdir, opcode_array="G", jump_offset=1, handlers=None, reports=None,
               guarded_flow=None):
    pcs = instruction_pcs(arrays, opcode_array)
    if not pcs:
        return 0
    lifter = Lifter(arrays, semantics, opcode_array, jump_offset, handlers)
    for pc in pcs:
        opcode = lifter.arrval(opcode_array, pc, {})
        kind, spec, pmap = semantics.get(opcode, ("UNKNOWN", {}, {}))
        if kind in ("JMP", "JMP_IF", "JMP_IF_NOT", "FORPREP", "FORLOOP"):
            try:
                lifter.gototargets.add(lifter.target(spec["tgt"], pc, pmap))
            except (ValueError, TypeError, OverflowError):
                pass
        elif kind in ("VM_ITER_PREP", "VM_ITER_LOOP"):
            try:
                lifter.gototargets.add(lifter.target(spec["bindings"]["target"], pc, pmap))
            except (ValueError, TypeError, OverflowError):
                pass
    for pc in pcs:
        lifter.step(pc)
    contextual_flows = []
    if guarded_flow:
        # Opaque handlers keep their body but still have analysable dispatch
        # control flow.  Analyze them too instead of dropping their CFG edges
        # just because their register semantics are not specialized.
        for item in lifter.unresolved + lifter.opaque:
            flow = guarded_flow.analyze(item['pc'], item['opcode'], arrays)
            contextual_flows.append(flow)
            lifter.edges.append(flow)
    unsupported = len(lifter.unresolved)
    cfg = build_cfg(pcs, lifter.edges, lifter.unresolved)
    cfg_path = Path(outdir) / ("cfg_p%s.json" % num)
    cfg_path.write_text(json.dumps(cfg, indent=2) + "\n")
    instructions, registers = build_register_ir(lifter, pcs)
    ssa = build_ssa(cfg, instructions, registers)
    ssa_path = Path(outdir) / ("ssa_p%s.json" % num)
    ssa_path.write_text(json.dumps(ssa, indent=2) + "\n")
    ssa_instructions = [item for block in ssa["blocks"] for item in block["instructions"]]
    opaque = len(lifter.opaque)
    report = {"instructions": len(pcs), "lowered": len(pcs) - unsupported,
               "unresolved": unsupported,
               "opaque": opaque,
               "complete": unsupported == 0 and opaque == 0 and cfg["complete"],
               "complete_handler_lowering": unsupported == 0 and opaque == 0,
               "complete_control_flow": cfg["complete"] and opaque == 0,
               "complete_source_recovery": False,
               "requires_vm_context": bool(lifter.explicit_stack or lifter.context_dependencies),
               "semantic_counts": dict(lifter.counts), "unresolved_instructions": lifter.unresolved,
               "opaque_handlers": lifter.opaque,
               "context_dependencies": lifter.context_dependencies,
               "control_flow": lifter.edges, "cfg": cfg_path.name,
               "ssa": {"file": ssa_path.name, "verified": ssa["verification"]["passed"],
                       "instructions": len(ssa_instructions),
                       "phis": sum(len(block["phis"]) for block in ssa["blocks"]),
                       "opaque_instructions": sum(item["effect"] == "opaque" for item in ssa_instructions),
                       "stack_barriers": sum(item["effect"] == "may_clobber_stack" for item in ssa_instructions),
                       "control_flow_complete": ssa["control_flow_complete"],
                       "register_effects_complete": ssa["register_effects_complete"]},
               "contextual_control_flow": contextual_flows,
               "contextual_flow_recovered": sum(not flow['unknown_successors'] for flow in contextual_flows)}
    if reports is not None:
        reports[str(num)] = report
    header = ["-- Luraph 14.9 analysis listing - proto #%s" % num,
              "-- %d instructions; %d lowered; %d UNRESOLVED" % (len(pcs), len(pcs) - unsupported, unsupported),
              "-- Lua 5.2-style labels/gotos; not executable Luau or complete source recovery.",
               "-- env denotes the original VM environment."]
    if lifter.explicit_stack:
        header.append("-- vm_stack is the shared VM register storage; scratch_* are dispatch locals.")
    if lifter.context_dependencies:
        header.append("-- vm_arrays contains original VM tables; retained references require that context.")
    path = Path(outdir) / ("lifted_p%s.lua" % num)
    statements = [line if line.startswith(("--", "::")) or line.rstrip().endswith(";") else line + ";"
                  for line in lifter.lines]
    path.write_text("\n".join(header + statements) + "\n", encoding="utf-8")
    return len(lifter.lines)


def summarize_completeness(proto_reports):
    """Report handler and CFG coverage separately; neither implies source recovery."""
    reports = list(proto_reports.values())
    handler_complete = bool(reports) and all(item["complete_handler_lowering"] for item in reports)
    control_flow_complete = bool(reports) and all(item["complete_control_flow"] for item in reports)
    return {"complete": handler_complete and control_flow_complete,
            "complete_handler_lowering": handler_complete,
            "complete_control_flow": control_flow_complete,
            "complete_source_recovery": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("obfuscated")
    parser.add_argument("dump_dir")
    parser.add_argument("outdir", nargs="?")
    parser.add_argument("--strict", action="store_true", help="exit 2 if any instruction is unresolved")
    parser.add_argument('--no-contextual', action='store_true', help='disable AST guarded-flow recovery and contextual module export')
    parser.add_argument('--luau-ast', help='path to the native Luau AST parser')
    args = parser.parse_args(argv)
    outdir = Path(args.outdir or args.dump_dir)
    outdir.mkdir(parents=True, exist_ok=True)
    dump = json.loads((Path(args.dump_dir) / "protos.json").read_text())
    raw = Path(args.obfuscated).read_bytes()
    try:
        protos, excluded = select_capture_protos(dump, raw)
    except ValueError as exc:
        parser.error(str(exc))
    data = raw.decode('latin-1')
    flow_engine, contextual = None, {'generated': False}
    if not args.no_contextual:
        try:
            from guarded_flow import GuardedFlow
            flow_engine = GuardedFlow(raw, args.luau_ast)
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
            contextual['reason'] = str(exc)
    selected_source = flow_engine.loop_source if flow_engine else data
    roles = roles_mod.detect_roles(selected_source, dispatch_body=flow_engine.dispatch_body if flow_engine else None)
    if not roles:
        parser.error("inline VM roles not found; extract the compression wrapper's stage-2 loader first")
    opcode_array = roles["oparr"]
    observed = [int(v) for arrays in protos.values() for v in arrays.get(opcode_array, {}).values()]
    if not observed:
        parser.error("dump has no instructions for detected opcode array %r; check source/dump pairing" % opcode_array)
    opmap = L.recover_opmap(args.obfuscated, str(outdir), max_opcode=max(observed),
                           dispatch_source=selected_source if flow_engine else None,
                           dispatch_body=flow_engine.dispatch_body if flow_engine else None)
    if not opmap:
        parser.error("dispatch handlers not found")
    semantics, handlers = {}, {}
    for opcode, source in opmap.items():
        text, pmap = abstract_handler(source, roles)
        kind, spec = parse_template(text, roles)
        if kind == "GUARDED_RAW":
            # Keep keyword/local boundaries intact in the opaque body.
            spec["context"], _ = abstract_handler_spaced(source, roles)
        elif kind == "UNKNOWN":
            # Preserve complete but not yet specialized handlers instead of
            # dropping their calls/loops/shared-state mutations.  They remain
            # opaque in SSA and keep the report incomplete.
            spaced, _ = abstract_handler_spaced(source, roles)
            if parse_guarded_body(spaced):
                kind, spec = "CONTEXT_OPAQUE", {"body": text, "context": spaced}
        semantics[opcode] = kind, spec, pmap
        handlers[opcode] = text
    print("[*] roles:", roles)
    print("[*] %d handlers; opcode array %s" % (len(opmap), opcode_array))
    if flow_engine:
        try:
            contextual = {'generated': True, **flow_engine.export_module(outdir, max(observed))}
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
            # Edges should never advertise handlers whose contextual export
            # was rejected by the parser or binding checks.
            flow_engine = None
            contextual = {'generated': False, 'reason': str(exc)}
    reports = {}
    for num in sorted(protos, key=int):
        n = lift_proto(num, protos[num], semantics, outdir, opcode_array, handlers=handlers, reports=reports,
                       guarded_flow=flow_engine)
        if n:
            info = reports[num]
            print("[*] proto #%s: %d/%d lowered; %d unresolved; %d opaque" % (
                num, info["lowered"], info["instructions"], info["unresolved"], info["opaque"]))
    unresolved = sum(r["unresolved"] for r in reports.values())
    opaque = sum(r["opaque"] for r in reports.values())
    completeness = summarize_completeness(reports)
    report = {"source": str(args.obfuscated), "opcode_array": opcode_array,
                "excluded_protos": excluded,
                "contextual": contextual,
                "format": "lua-analysis-listing", "executable": False,
                **completeness,
                "requires_vm_context": any(r["requires_vm_context"] for r in reports.values()),
                "ssa_verified": all(r["ssa"]["verified"] for r in reports.values()),
                "unresolved": unresolved, "opaque": opaque, "protos": reports}
    (outdir / "lift_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print("[*] report:", outdir / "lift_report.json")
    if not report["ssa_verified"] or (args.strict and unresolved):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
