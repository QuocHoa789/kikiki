"""Conservative, per-handler semantics for the Luraph 14.9 lifter.

Match complete handlers. A partial regex match must never hide a closure,
return, loop, or a write to the interpreter's shared scratch state.
"""
import math
import re

from parse_dispatch import tokenize
from structured_handlers import parse_guarded_prefix, parse_structured


def _abstract_parts(text, roles):
    """Rename handler tokens and return them separately with their pmap.

    Keeping the tokens separate lets callers choose compact text for pattern
    matching or whitespace-separated text for opaque rendering.  The latter
    matters because compacting ``while s_x`` into ``whiles_x`` would silently
    turn a keyword and a local into one unrelated identifier.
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
    return parts, pmap


def abstract_handler(text, roles):
    """Rename identifiers simultaneously, without touching strings or fields.

    Scratch identifiers have their own namespace, so an original local named
    A, C, E, or V cannot masquerade as an operand, helper, environment, or stack.
    """
    parts, pmap = _abstract_parts(text, roles)
    return "".join(parts), pmap


def abstract_handler_spaced(text, roles):
    """Rename identifiers but keep adjacent tokens from merging.

    Used for context-preserving rendering, where keyword/local boundaries must
    survive.  String contents are single tokens and remain unchanged.
    """
    parts, pmap = _abstract_parts(text, roles)
    return " ".join(parts), pmap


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
    delimiters = []
    for match in re.finditer(r'''"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[()\[\]{}]''', text):
        char = match[0]
        if len(char) != 1:
            continue
        if char in "([{":
            delimiters.append(char)
        elif not delimiters or delimiters.pop() != {")": "(", "]": "[", "}": "{"}[char]:
            return "UNKNOWN", {}
    if delimiters:
        return "UNKNOWN", {}
    # Inspect the raw handler before the parenthesis normalizer rewrites
    # dispatch-local expressions.  The shared-state prologue is matched
    # against the exact source spelling captured from the VM.
    peeled = parse_guarded_prefix(text) if roles else None
    if peeled:
        name, bindings, rest = peeled
        inner_kind, inner_spec = parse_template(rest, roles)
        if inner_kind != "UNKNOWN":
            return "GUARDED", {"guards": [{"rule": name, "bindings": bindings}],
                               "inner": (inner_kind, inner_spec)}
        if parse_guarded_body(rest):
            return "GUARDED_RAW", {"guard": {"rule": name, "bindings": bindings},
                                    "body": rest}
    # Parentheses around atomic references never change their meaning.
    atom = r"(?:V\[[A-F]\[n\]\]|[A-F]\[n\]|K[A-Z]\[n\]|s_\w+|V|ENV|nil|true|false)"
    t = text
    while True:
        def simplify(match):
            # In helper[index](value), (value) is the argument list, not an
            # atomic grouping. The same applies to scratch_fn(value). Removing
            # it corrupts calls before the complete-handler matcher sees them.
            prefix = t[:match.start()]
            if prefix.endswith(("]", ")", "}")) or re.search(r"(?:s_\w+|ENV|V|[A-F]|K[A-Z])$", prefix):
                return match[0]
            return match[1]
        simplified = re.sub(r"\((" + atom + r")\)", simplify, t)
        if simplified == t:
            break
        t = simplified
    if not t:
        return "EMPTY", {}

    structured = parse_structured(t) if roles else None
    if structured:
        return structured

    loop = parse_numeric_loop(t)
    if loop:
        return loop
    ranges = parse_range_handler(t)
    if ranges:
        return ranges
    call_write = parse_scratch_call(t)
    if call_write:
        return call_write
    compound = parse_scratch_compound(t)
    if compound:
        return compound
    helper = parse_helper_call(t)
    if helper:
        return helper
    close = parse_upvalue_close(t)
    if close:
        return close
    multi = parse_multireturn_call(t)
    if multi:
        return multi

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

    stack = parse_stack_assignment(t) if roles else None
    if stack:
        return "SETSTACK", stack

    # A few VM handlers only update the dispatch function's shared scratch
    # locals.  They are common around table access and used to be rejected as
    # UNKNOWN, which also discarded otherwise useful alias information.  Keep
    # this deliberately small: only assignments whose RHS is a chain of table
    # references are accepted and their reads are emitted in order. Calls,
    # arithmetic, loops and control flow stay unresolved.
    scratch = parse_scratch(t, allow_stack=bool(roles))
    if scratch:
        return "SCRATCH", {"statements": scratch}

    # SELF: first save the object at base+1, then its method at base.
    m = re.fullmatch(
        r"(s_\w+)=([A-F])\[n\];(s_\w+)=" + REG +
        r";V\[\1\+1\]=\3;V\[\1\]=\(?\3\[(K[A-Z])\[n\]\]\)?;", t)
    if m:
        return "SELF", {"dst": m[2], "obj": m[4], "carr": m[5], "temp": m[1], "object_temp": m[3]}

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
            return ("CALL" if assignment else "CALL_DISCARD"), {"dst": dst, "nargs": len(argv), "temp": temp, "tail": tail}

    # Variable instruction argument count, unpacked from the register stack.
    m = re.fullmatch(
        r"(s_\w+)=([A-F])\[n\];(s_\w+)=\(?\1\+([A-F])\[n\]-1\)?;"
        r"(V\[\1\]=)?V\[\1\]\((s_\w+)\[(\d+)\]\(\3,\1\+1,V\)\);"
        r"\3=\1(-1)?;", t)
    if m and bool(m[5]) != bool(m[8]):
        return ("CALL_RANGE_RET" if m[5] else "CALL_RANGE_VOID"), {
            "dst": m[2], "count": m[4], "temp": m[1], "top_temp": m[3], "helper": m[6], "helper_index": m[7]}

    jump = parse_guarded_jump(t)
    if jump:
        return jump

    # The compression variant prefixes most handlers with the same proven
    # dispatch-state guard.  Peel that exact prefix and parse the remainder;
    # if the remainder is not proven, keep the whole handler unresolved rather
    # than emitting half of it.
    # Shared scratch-state handlers, closures, varargs, loops, and returns need
    # their own proven lowering. Report them rather than matching an inner op.
    return "UNKNOWN", {}


_JUMP_BODY = re.compile(r"(?:s_\w+|\d+|and|or|not|while|do|end|nil|true|false|"
                        r"[][().,;+\-*/%^<>=~ ])+")


def parse_guarded_jump(text):
    """Match ``if <scratch test> then <scratch-only body> else pc=target end``.

    This is the common shared-state conditional jump.  The body may contain a
    constant-condition ``while`` loop, but no call, return, break or goto, so
    it cannot hide flow the listing would drop.
    """
    match = re.fullmatch(
        r"if(?P<cond>s_\w+(?:\[(?:[A-F]\[n\]|K[A-Z]\[n\]|s_\w+|\d+)\])?"
        r"[=~]=s_\w+(?:\[(?:[A-F]\[n\]|K[A-Z]\[n\]|s_\w+|\d+)\])?)"
        r"then(?P<body>.+?)elsen=\(?(?P<tgt>[A-F])\[n\]\);?end;", text)
    if not match:
        return None
    body = match["body"]
    if re.search(r"return|break|continue|goto|function|ENV|\bV\b", body):
        return None
    if not _JUMP_BODY.fullmatch(body):
        return None
    # A word immediately followed by "(" is a call; none are allowed here.
    if re.search(r"[A-Za-z_]\w*\s*\(", body):
        return None
    return "GUARDED_JUMP", {"cond": match["cond"], "body": body, "tgt": match["tgt"]}


def parse_guarded_body(text):
    """Validate a guarded body for context-preserving rendering.

    This is deliberately not an opcode semantic matcher.  It only accepts a
    tokenizable body whose brackets and parentheses balance; block keywords
    are not reinterpreted.  The body remains opaque to SSA and is emitted with
    VM-context references, so no inner operation is silently reinterpreted as
    a register instruction.
    """
    try:
        tokens = tokenize(text)
    except (TypeError, ValueError):
        return False
    if not tokens:
        return False
    stack = []
    pairs = {")": "(", "]": "[", "}": "{",
    }
    for kind, value in tokens:
        if not isinstance(value, str):
            continue
        if value in "([{":
            stack.append(value)
        elif value in pairs:
            if not stack or stack.pop() != pairs[value]:
                return False
    return not stack


def parse_numeric_loop(text):
    """Recognize complete numeric loop handlers, including shared locals.

    Every accepted arithmetic expression below has just one operator; wrapping
    parentheses do not alter its grouping. Field order and all repeated names
    are checked so unrelated state handlers cannot be confused with loops.
    """
    t = text
    m = re.fullmatch(
        r"(?P<state>s_\w+)={\[4\]=(?P<index>s_\w+),\[5\]=(?P=state),"
        r"\[1\]=(?P<limit>s_\w+),\[3\]=(?P<step>s_\w+)};"
        r"(?P<base>s_\w+)=(?P<base_array>[A-F])\[n\];"
        r"(?P=step)=\(?V\[(?P=base)\+2\]\+0\)?;"
        r"(?P=limit)=\(?V\[(?P=base)\+1\]\+0\)?;"
        r"(?P=index)=\(?V\[(?P=base)\]-(?P=step)\)?;"
        r"n=(?P<tgt>[A-F])\[n\];", t)
    if m:
        spec = m.groupdict()
        if len({spec[k] for k in ("state", "index", "limit", "step", "base")}) == 5:
            return "FORPREP", spec
    m = re.fullmatch(
        r"(?P<test>s_\w+)=false;(?P<index>s_\w+)\+=(?P<step>s_\w+);"
        r"if(?P=step)<=0then(?P=test)=\(?(?P=index)>=(?P<limit>s_\w+)\)?;"
        r"else(?P=test)=\(?(?P=index)<=(?P=limit)\)?;end;"
        r"ifnot(?P=test)thenelseV\[(?P<base_array>[A-F])\[n\]\+3\]=(?P=index);"
        r"n=(?P<tgt>[A-F])\[n\];end;", t)
    if m:
        spec = m.groupdict()
        if len({spec[k] for k in ("test", "index", "step", "limit")}) == 4:
            return "FORLOOP", spec
    m = re.fullmatch(
        r"(?P<index>s_\w+)=\(?(?P<state>s_\w+)\[4\]\)?;"
        r"(?P<limit>s_\w+)=\(?(?P=state)\[1\]\)?;"
        r"(?P<step>s_\w+)=\(?(?P=state)\[3\]\)?;"
        r"(?P=state)=\(?(?P=state)\[5\]\)?;", t)
    if m:
        spec = m.groupdict()
        if len(set(spec.values())) == 4:
            return "FORRESTORE", spec
    return None


def parse_range_handler(text):
    """Fixed register ranges only; no assumptions about vararg layout."""
    t = text
    m = re.fullmatch(r"for(?P<var>s_\w+)=(?P<first>[A-F])\[n\],(?P<last>[A-F])\[n\]"
                     r"doV\[(?P=var)\]=nil;end;", t)
    if m:
        return "LOADNIL_RANGE", m.groupdict()
    m = re.fullmatch(r"for(?P<var>s_\w+)=1,(?P<count>[A-F])\[n\]"
                     r"doV\[(?P=var)\]=(?P<source>s_\w+)\[(?P=var)\];end;", t)
    if m and m["var"] != m["source"]:
        return "COPYARGS", m.groupdict()
    return None


def parse_scratch_call(text):
    m = re.fullmatch(r"(?P<result>s_\w+)=\(?\s*(?P<table>s_\w+)\[(?P<key>s_\w+)\]\s*\)?;"
                     r"(?P=result)=\(?\s*(?P=result)\s*\)?\(\);"
                     r"\(?\s*(?P<target>s_\w+)\s*\)?\[\s*(?P<slot>s_\w+)\s*\]"
                     r"=\(?\s*(?P=result)\s*\)?;", text)
    if m:
        return "SCRATCH_CALL", m.groupdict()
    return None


def parse_scratch_compound(text):
    t = text
    m = re.fullmatch(r"(?P<first>s_\w+)=\(?(?P<table>s_\w+)\[(?P<key>s_\w+)\]\)?;"
                     r"(?P<second>s_\w+)(?P<op>[+\-*/])=(?P<value>s_\w+);", t)
    if m and m["first"] == m["value"]:
        return "SCRATCH_COMPOUND", m.groupdict()
    m = re.fullmatch(r"(?P<first>s_\w+)=(?P<const>K[A-Z]\[n\]);"
                     r"(?P<second>s_\w+)(?P<op>[+\-*/])=(?P<value>s_\w+);"
                     r"(?P<target>s_\w+)\[(?P<slot>s_\w+)\]=(?P<result>s_\w+);", t)
    if m and m["second"] == m["result"] and m["first"] == m["value"]:
        return "SCRATCH_COMPOUND_WRITE", m.groupdict()
    return None


def parse_helper_call(text):
    m = re.fullmatch(
        r"(?P<dst>s_\w+)=A\[n\];V\[(?P=dst)\]=V\[(?P=dst)\]"
        r"\(s_(?P<helper>\w+)\[27\]\(s_(?P<base>\w+),(?P=dst)\+1,V\)\);"
        r"s_(?P=base)=(?P=dst);", text)
    if m:
        return "CALL_RANGE_HELPER", m.groupdict()
    m = re.fullmatch(
        r"(?P<dst>s_\w+)=A\[n\];(?P<slot>s_\w+)=B\[n\];"
        r"(?P<value>s_\w+)=\(?V\[(?P=dst)\]\)?;s_(?P<helper>\w+)\[59\]"
        r"\(V,(?P=dst)\+1,s_(?P<base>\w+),(?P=slot)\+1,(?P=value)\);", text)
    if m:
        return "CALL_STACK_HELPER", m.groupdict()
    return None


def parse_upvalue_close(text):
    """Match the complete cell-closing sequence and the VM return protocol."""
    t = text
    prefix, scoped = [], False
    local = re.match(r"local(s_\w+)=([A-F]\[n\]);", t)
    fixed = re.match(r"(?P<dst>s_\w+)=(?P<a>[A-F]\[n\]);(?P<count>s_\w+)=(?P<b>[A-F]\[n\]);"
                     r"(?P<top>s_\w+)=\(?(?P=dst)\+(?P=count)-1\)?;", t)
    if local:
        prefix = [{"lhs": local[1], "rhs": local[2]}]
        scoped, t = True, t[local.end():]
    elif fixed:
        if len({fixed[k] for k in ("dst", "count", "top")}) != 3:
            return None
        prefix = [{"lhs": fixed["dst"], "rhs": fixed["a"]},
                  {"lhs": fixed["count"], "rhs": fixed["b"]},
                  {"lhs": fixed["top"], "rhs": fixed["dst"] + "+" + fixed["count"] + "-1"}]
        t = t[fixed.end():]
    guard = re.match(
        r"if(?P<outer_not>not)?(?P<open>s_\w+)then(?P<outer_else>else)?"
        r"for(?P<key>s_\w+),(?P<cell>s_\w+)in(?P=open)do"
        r"if(?:(?P=key)>=(?P<minimum>1|s_\w+)then|"
        r"not\((?P=key)>=(?P<neg_minimum>1|s_\w+)\)thenelse)"
        r"(?P=cell)\[1\]=(?P=cell);(?P=cell)\[2\]=\(?V\[(?P=key)\]\)?;"
        r"(?P=cell)\[3\]=\(?2\)?;(?P=open)\[(?P=key)\]=nil;end;end;end;", t)
    if not guard:
        return None
    close = guard.groupdict()
    if bool(close["outer_not"]) != bool(close["outer_else"]):
        return None
    close["minimum"] = close["minimum"] or close["neg_minimum"]
    if len({close[k] for k in ("open", "key", "cell")}) != 3:
        return None
    if close["minimum"] != (local[1] if local else "1"):
        return None
    tail = t[guard.end():]
    spec = {"prefix": prefix, "close": close, "scoped": scoped, "suffix": []}
    if not tail:
        return ("CLOSE_UPVALUES", spec) if not fixed else None
    if scoped:
        return None
    if tail == "return;":
        spec["returns"] = []
    elif fixed and tail == "returntrue,%s,%s;" % (fixed["dst"], fixed["count"]):
        spec["returns"] = ["true", fixed["dst"], fixed["count"]]
    else:
        if fixed:
            return None
        m = re.fullmatch(r"returntrue,([A-F]\[n\]),0;", tail)
        if m:
            spec["returns"] = ["true", m[1], "0"]
        else:
            m = re.fullmatch(r"returnfalse,([A-F]\[n\]),(s_\w+);", tail)
            if m:
                spec["returns"] = ["false", m[1], m[2]]
            else:
                m = re.fullmatch(r"(s_\w+)=([A-F]\[n\]);returnfalse,\1,\1(\+[A-F]\[n\]-2)?;", tail)
                if not m:
                    return None
                spec["suffix"] = [{"lhs": m[1], "rhs": m[2]}]
                spec["returns"] = ["false", m[1], m[1] + (m[3] or "")]
    return "VM_RETURN", spec


def parse_multireturn_call(text):
    """Keep VM pack/unpack helpers and every scratch/top update explicit."""
    m = re.fullmatch(
        r"(?P<dst>s_\w+)=A\[n\];(?P<nargs>s_\w+)=B\[n\];(?P<nrets>s_\w+)=C\[n\];"
        r"if(?P=nargs)==0thenelse(?P<top>s_\w+)=(?P=dst)\+(?P=nargs)-1;end;"
        r"(?P<last>s_\w+),(?P<results>s_\w+)=nil;"
        r"if(?P=nargs)~=1then(?P=last),(?P=results)=(?P<helpers>s_\w+)\[57\]"
        r"\(V\[(?P=dst)\]\((?P=helpers)\[27\]\((?P=top),(?P=dst)\+1,V\)\)\);"
        r"else(?P=last),(?P=results)=(?P=helpers)\[57\]\(V\[(?P=dst)\]\(\)\);end;"
        r"if(?P=nrets)~=1thenif(?P=nrets)==0then(?P=last)=\(?(?P=last)\+(?P=dst)-1\)?;"
        r"(?P=top)=(?P=last);else(?P=last)=(?P=dst)\+(?P=nrets)-2;(?P=top)=\(?(?P=last)\+1\)?;end;"
        r"(?P=nargs)=\(?0\)?;for(?P<loop>s_\w+)=(?P=dst),(?P=last)do(?P=nargs)\+=1;"
        r"V\[(?P=loop)\]=\(?(?P=results)\[(?P=nargs)\]\)?;end;"
        r"else(?P=top)=(?P=dst)-1;end;", text)
    if m and len(set(m.groupdict().values())) == len(m.groupdict()):
        return "VM_CALL_MULTI", m.groupdict()
    return None


_SCRATCH_BASE = r"(?:V|ENV|s_\w+)"
_SCRATCH_INDEX = (r"(?:s_\w+\[(?:[A-F]\[n\]|K[A-Z]\[n\]|\d+)\]|"
                  r"s_\w+|[A-F]\[n\]|K[A-Z]\[n\]|V\[[A-F]\[n\]\]|\d+)")
_SCRATCH_EXPR = (r"\(?\s*" + _SCRATCH_BASE + r"\s*\)?"
                 r"(?:\[\s*" + _SCRATCH_INDEX + r"\s*\])*"
                 r"|[A-F]\[n\]|K[A-Z]\[n\]|\d+|nil|true|false|\{\}")
_SCRATCH_LHS = (r"\(?\s*(?:V|s_\w+)\s*\)?"
                r"(?:\[\s*" + _SCRATCH_INDEX + r"\s*\])*" )


def parse_scratch(text, allow_stack=False):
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
        if re.match(r"^\(?V\s*\)?\[", match[1]) and not allow_stack:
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


def parse_stack_assignment(text):
    """Recognize a stack write whose RHS is a non-calling scratch chain."""
    match = re.fullmatch(REG + r"=(.+);", text)
    if not match:
        return None
    rhs = unwrap(match[2])
    if "s_" not in rhs or not re.fullmatch(_SCRATCH_EXPR, rhs):
        return None
    return {"dst": match[1], "value": rhs}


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
