"""Conservative, per-handler semantics for the Luraph 14.9 lifter.

Match complete handlers. A partial regex match must never hide a closure,
return, loop, or a write to the interpreter's shared scratch state.
"""
import math
import re

from parse_dispatch import tokenize


def abstract_handler(text, roles):
    """Rename identifiers simultaneously, without touching strings or fields.

    Scratch identifiers have their own namespace, so an original local named
    A, C, E, or V cannot masquerade as an operand, helper, environment, or stack.
    """
    tokens = tokenize(text)
    names = {}
    pmap = {}
    operands = set(roles.get("operands", []))
    constants = set(roles.get("constants", [])) - {roles.get("oparr")}
    oi = ci = 0
    for i, (kind, name) in enumerate(tokens):
        if kind != "id" or (i and tokens[i - 1][1] in (".", ":")):
            continue
        if name in names:
            continue
        if name == roles.get("pc"):
            names[name] = "n"
        elif name == roles.get("reg_stack"):
            names[name] = "V"
        elif name == roles.get("env"):
            names[name] = "ENV"
        elif name in operands:
            token = "ABCDEF"[oi] if oi < 6 else "O%d" % oi
            oi += 1
            names[name] = token
            pmap[token] = name
        elif name in constants:
            token = "K" + chr(ord("A") + ci)
            ci += 1
            names[name] = token
            pmap[token] = name
        else:
            names[name] = "s_" + name
    parts = []
    for i, (kind, value) in enumerate(tokens):
        if kind == "id" and not (i and tokens[i - 1][1] in (".", ":")):
            value = names[value]
        elif kind == "num" and value == int(value):
            value = str(int(value))
        parts.append(str(value))
    return "".join(parts), pmap


def unwrap(text):
    """Remove enclosing parentheses only when they enclose the whole value."""
    while text.startswith("(") and text.endswith(")"):
        depth = 0
        for i, ch in enumerate(text):
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
            if depth == 0 and i != len(text) - 1:
                return text
        if depth:
            break
        text = text[1:-1]
    return text


OP = r"[A-F]"
CONST = r"K[A-Z]"
REG = r"V\[([A-F])\[n\]\]"
VALUE = r"(?:V\[[A-F]\[n\]\]|K[A-Z]\[n\])"
OPER = r"(//|\.\.|==|~=|<=|>=|[+*/%^<>-])"


def value_spec(text):
    text = unwrap(text)
    m = re.fullmatch(REG, text)
    if m:
        return {"type": "register", "token": m[1]}
    m = re.fullmatch(r"(K[A-Z])\[n\]", text)
    if m:
        return {"type": "constant", "token": m[1]}
    return None


def parse_template(text, roles=None):
    # Parentheses around atomic references never change their meaning.
    atom = r"(?:V\[[A-F]\[n\]\]|[A-F]\[n\]|K[A-Z]\[n\]|s_\w+|V|ENV|nil|true|false)"
    t = text
    while True:
        simplified = re.sub(r"\((" + atom + r")\)", r"\1", t)
        if simplified == t:
            break
        t = simplified
    if not t:
        return "EMPTY", {}

    m = re.fullmatch(r"n=\(?([A-F])\[n\]\)?;?", t)
    if m:
        return "JMP", {"tgt": m[1]}
    m = re.fullmatch(r"if(.+?)then(else)?n=\(?([A-F])\[n\]\)?;end;?", t)
    if m and valid_condition(m[1]):
        return ("JMP_IF_NOT" if m[2] else "JMP_IF"), {"cond": m[1], "tgt": m[3]}

    m = re.fullmatch(REG + r"=(.+);", t)
    if m:
        dst, rhs = m[1], unwrap(m[2])
        val = value_spec(rhs)
        if val:
            if val["type"] == "register":
                return "MOVE", {"dst": dst, "src": val["token"]}
            return "LOADK", {"dst": dst, "carr": val["token"]}
        if rhs == "nil":
            return "LOADNIL", {"dst": dst}
        if rhs == "{}":
            return "NEWTABLE", {"dst": dst}
        m2 = re.fullmatch(r"ENV\[(K[A-Z])\[n\]\]", rhs)
        if m2:
            return "GETGLOBAL", {"dst": dst, "carr": m2[1]}
        m2 = re.fullmatch(REG + r"\[(.+)\]", rhs)
        if m2:
            key = value_spec(m2[2])
            if key:
                return "GETTABLE_VALUE", {"dst": dst, "table": m2[1], "key": key}
        m2 = re.fullmatch(r"(not|#|-)" + REG, rhs)
        if m2:
            return {"not": "NOT", "#": "LEN", "-": "UNM"}[m2[1]], {"dst": dst, "src": m2[2]}
        m2 = re.fullmatch(r"(" + VALUE + r")" + OPER + r"(" + VALUE + r")", rhs)
        if m2:
            return "BINARY", {"dst": dst, "a": value_spec(m2[1]), "op": m2[2], "b": value_spec(m2[3])}

    m = re.fullmatch(REG + r"\[(.+)\]=(.+);", t)
    if m:
        key, val = value_spec(m[2]), value_spec(m[3])
        if key and val:
            return "SETTABLE_VALUE", {"table": m[1], "key": key, "value": val}

    # A few VM handlers only update the dispatch function's shared scratch
    # locals.  They are common around table access and used to be rejected as
    # UNKNOWN, which also discarded otherwise useful alias information.  Keep
    # this deliberately small: only assignments whose RHS is a chain of table
    # references are accepted and their reads are emitted in order. Calls,
    # arithmetic, loops and control flow stay unresolved.
    scratch = parse_scratch(t)
    if scratch:
        return "SCRATCH", {"statements": scratch}

    # SELF: first save the object at base+1, then its method at base.
    m = re.fullmatch(
        r"(s_\w+)=([A-F])\[n\];(s_\w+)=" + REG +
        r";V\[\1\+1\]=\3;V\[\1\]=\(?\3\[(K[A-Z])\[n\]\]\)?;", t)
    if m:
        return "SELF", {"dst": m[2], "obj": m[4], "carr": m[5]}

    # Fixed calls. Check the actual argument references, not just comma count.
    m = re.fullmatch(
        r"(s_\w+)=([A-F])\[n\];(V\[\1\]=)?V\[\1\]\((.*?)\);(.*)", t)
    if m:
        temp, dst, assignment, args, tail = m.groups()
        valid_tail = tail in ("", "%s=%s;" % (temp, temp), "%s-=1;" % temp)
        valid_tail = valid_tail or bool(re.fullmatch(
            r"s_\w+=\(?" + re.escape(temp) + (r"\)?;" if assignment else r"-1\)?;"), tail))
        argv = args.split(",") if args else []
        expected = ["V[%s+%s]" % (temp, i + 1) for i in range(len(argv))]
        if valid_tail and argv == expected:
            return ("CALL" if assignment else "CALL_DISCARD"), {"dst": dst, "nargs": len(argv)}

    # Variable instruction argument count, unpacked from the register stack.
    m = re.fullmatch(
        r"(s_\w+)=([A-F])\[n\];(s_\w+)=\(?\1\+([A-F])\[n\]-1\)?;"
        r"(V\[\1\]=)?V\[\1\]\(s_\w+\[\d+\]\(\3,\1\+1,V\)\);"
        r"\3=\1(-1)?;", t)
    if m and bool(m[5]) != bool(m[6]):
        return ("CALL_RANGE_RET" if m[5] else "CALL_RANGE_VOID"), {"dst": m[2], "count": m[4]}

    # Shared scratch-state handlers, closures, varargs, loops, and returns need
    # their own proven lowering. Report them rather than matching an inner op.
    return "UNKNOWN", {}


_SCRATCH_BASE = r"(?:V|s_\w+)"
_SCRATCH_INDEX = r"(?:s_\w+|[A-F]\[n\]|K[A-Z]\[n\]|V\[[A-F]\[n\]\]|\d+)"
_SCRATCH_EXPR = (r"\(?\s*" + _SCRATCH_BASE + r"\s*\)?"
                 r"(?:\[\s*" + _SCRATCH_INDEX + r"\s*\])*"
                 r"|[A-F]\[n\]|K[A-Z]\[n\]|\d+")
_SCRATCH_LHS = (r"\(?\s*" + _SCRATCH_BASE + r"\s*\)?"
                r"(?:\[\s*" + _SCRATCH_INDEX + r"\s*\])*" )


def parse_scratch(text):
    """Return simple scratch assignments, or None for a non-trivial handler.

    ``abstract_handler`` has already renamed dispatch locals to ``s_*`` and
    the VM stack to ``V``.  Keeping this parser here makes the safety boundary
    explicit instead of letting the main lifter partially match a compound
    handler.
    """
    statements = [part for part in text.split(";") if part]
    if not statements:
        return None
    parsed = []
    has_plain_scratch = False
    for statement in statements:
        match = re.fullmatch(r"(.+?)=(.+)", statement)
        if not match or not re.fullmatch(_SCRATCH_LHS, match[1]):
            return None
        if match[1] == "V":
            return None
        if re.fullmatch(r"s_\w+", match[1]):
            has_plain_scratch = True
        rhs = match[2]
        while rhs.startswith("(") and rhs.endswith(")"):
            depth = 0
            enclosed = True
            for index, char in enumerate(rhs):
                if char == "(":
                    depth += 1
                elif char == ")":
                    depth -= 1
                if depth == 0 and index != len(rhs) - 1:
                    enclosed = False
                    break
            if not enclosed or depth != 0:
                break
            rhs = rhs[1:-1]
        if not re.fullmatch(_SCRATCH_EXPR, rhs):
            return None
        # A lone V[...] write is a VM register/table operation. It must go
        # through the dedicated semantics above; accepting it here would make
        # GETGLOBAL and partial compound handlers look like scratch aliases.
        if re.match(r"^\(?V\s*\)?\[", match[1]) and re.match(r"^\(?V\s*\)?\[", rhs):
            return None
        parsed.append({"lhs": match[1], "rhs": rhs})
    if any(re.match(r"^\(?V\s*\)?\[", item["lhs"]) for item in parsed) and not has_plain_scratch:
        return None
    return parsed


def valid_condition(text):
    rest = re.sub(r"V\[[A-F]\[n\]\]|K[A-Z]\[n\]", "x", text)
    return bool(re.fullmatch(r"(?:x|not|and|or|true|false|nil|[()<>=~])+", rest))


def lua_literal(value):
    """Lua literals, including byte escapes and non-finite IEEE numbers."""
    if value is None:
        return "nil"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, dict) and set(value) == {"bytes"}:
        return '"' + ''.join('\\%03d' % b for b in bytes.fromhex(value['bytes'])) + '"'
    if isinstance(value, str):
        parts = []
        for ch in value:
            if ch in ('"', "\\"):
                parts.append("\\" + ch)
            elif ord(ch) < 32 or ord(ch) == 127:
                parts.append("\\%03d" % ord(ch))
            else:
                parts.append(ch)
        return '"' + "".join(parts) + '"'
    if isinstance(value, (int, float)):
        if isinstance(value, float):
            if math.isnan(value):
                return "(0/0)"
            if math.isinf(value):
                return "(-1/0)" if value < 0 else "(1/0)"
            if value == 0 and math.copysign(1, value) < 0:
                return "-0.0"
            if value.is_integer() and abs(value) < 2 ** 53:
                return str(int(value))
        return str(value)
    raise ValueError("unresolved non-scalar constant: %r" % (value,))
