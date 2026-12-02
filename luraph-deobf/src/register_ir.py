"""Register effects for analysis SSA, with explicit shared-stack barriers.

This models captured operands, not runtime mutation of the bytecode arrays.
Unknown/shared-state handlers remain opaque and may read/write every tracked
register. Calls and metamethod-capable operations may also change escaped stack
cells; their result overwrites its destination *after* those changes.
"""
import re


MEMORY = "memory"


def build_register_ir(lifter, pcs):
    unresolved = {item["pc"]: item["reason"] for item in lifter.unresolved}
    instructions, registers = {}, set()

    def register(index):
        name = "r%d" % index
        registers.add(name)
        return name

    for pc in pcs:
        opcode = lifter.arrval(lifter.opcode_array, pc, {})
        kind, spec, pmap = lifter.sem.get(opcode, ("UNKNOWN", {}, {}))
        item = {"pc": pc, "opcode": opcode, "kind": kind,
                "reads": [], "writes": [], "effect": "pure"}

        def operand(token):
            return lifter.operand(token, pc, pmap)

        def reg(token):
            name = register(operand(token))
            if name not in item["reads"]:
                item["reads"].append(name)
            return {"register": name}

        def constant(token):
            return {"literal": lifter.constant(token, pc, pmap)}

        def value(value_spec):
            return (reg(value_spec["token"]) if value_spec["type"] == "register"
                    else constant(value_spec["token"]))

        def write(token):
            item["writes"].append(register(operand(token)))

        def opaque(reason):
            item.update(effect="opaque", reason=reason)

        try:
            if pc in unresolved:
                opaque(unresolved[pc])
            elif "rule" in spec:
                opaque("shared VM state: " + spec["rule"])
            elif kind in ("MOVE", "LOADK", "LOADNIL", "NEWTABLE"):
                write(spec["dst"])
                item["expression"] = (reg(spec["src"]) if kind == "MOVE" else
                                      constant(spec["carr"]) if kind == "LOADK" else
                                      {"literal": "nil"} if kind == "LOADNIL" else {"allocate": "table"})
            elif kind in ("BINARY", "LEN", "NOT", "UNM"):
                write(spec["dst"])
                item["expression"] = ({"operator": spec["op"], "arguments": [value(spec["a"]), value(spec["b"])]}
                                      if kind == "BINARY" else
                                      {"operator": {"LEN": "#", "NOT": "not", "UNM": "-"}[kind],
                                       "arguments": [reg(spec["src"])]})
                if kind != "NOT":
                    item["effect"] = "may_clobber_stack"
            elif kind == "GETGLOBAL":
                write(spec["dst"])
                item["expression"] = {"environment_lookup": constant(spec["carr"])}
                item["effect"] = "may_clobber_stack"
            elif kind == "GETTABLE_VALUE":
                write(spec["dst"])
                item["expression"] = {"table_read": reg(spec["table"]), "key": value(spec["key"])}
                item["effect"] = "may_clobber_stack"
            elif kind == "SETTABLE_VALUE":
                item["expression"] = {"table_write": reg(spec["table"]), "key": value(spec["key"]),
                                      "value": value(spec["value"])}
                item["effect"] = "may_clobber_stack"
            elif kind in ("CALL", "CALL_DISCARD"):
                base = operand(spec["dst"])
                args = []
                for index in range(base, base + spec["nargs"] + 1):
                    name = register(index)
                    item["reads"].append(name)
                    args.append({"register": name})
                item["expression"] = {"call": args[0], "arguments": args[1:], "results": 1 if kind == "CALL" else 0}
                if kind == "CALL":
                    item["writes"].append(register(base))
                item["effect"] = "may_clobber_stack"
            elif kind in ("JMP", "JMP_IF", "JMP_IF_NOT", "EMPTY"):
                if kind in ("JMP_IF", "JMP_IF_NOT"):
                    condition = []
                    for match in re.finditer(r"V\[([A-F])\[n\]\]|(K[A-Z])\[n\]", spec["cond"]):
                        condition.append(reg(match[1]) if match[1] else constant(match[2]))
                    item["condition"] = {"template": spec["cond"], "operands": condition,
                                         "negated": kind == "JMP_IF_NOT"}
                    # Comparisons can call __eq/__lt/__le; truth tests cannot.
                    comparisons = re.findall(r"==|~=|<=|>=|<|>", spec["cond"])
                    if comparisons:
                        if len(comparisons) > 1 or re.search(r"and|or", spec["cond"]):
                            # A first comparison may mutate a stack cell read
                            # later by a short-circuited/nested comparison.
                            # One before/after barrier cannot rename those
                            # interleaved reads correctly.
                            opaque("compound condition may interleave register reads and metamethods")
                        else:
                            item["effect"] = "may_clobber_stack"
            else:
                opaque("register effects not specialized for " + kind)
        except (ValueError, TypeError, KeyError, OverflowError) as exc:
            opaque(str(exc))
        instructions[pc] = item

    tracked = sorted(registers, key=lambda name: int(name[1:]))
    for item in instructions.values():
        effect = item["effect"]
        if effect == "opaque":
            item["reads"] = tracked + [MEMORY]
            item["writes"] = tracked + [MEMORY]
            item.pop("expression", None)
            item.pop("condition", None)
        elif effect == "may_clobber_stack":
            # The memory token includes the escaped stack, heap and scratch
            # state. Read all cells to keep effects visible to liveness too.
            item["reads"] = list(dict.fromkeys(item["reads"] + tracked + [MEMORY]))
            item["clobbers"] = [name for name in tracked if name not in item["writes"]] + [MEMORY]
        item.setdefault("clobbers", [])
    return instructions, tracked
