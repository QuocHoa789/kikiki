"""Insert runtime capture hooks using the native Luau parser's source ranges."""
from collections import defaultdict
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


LOOPS = {"AstStatWhile", "AstStatRepeat", "AstStatFor", "AstStatForIn"}
GUARD = " __SPIN.n+=1;if __SPIN.n>=__SPIN.step then __SPIN.f() end;"


def walk(node):
    if isinstance(node, dict):
        yield node
        for key, value in node.items():
            # Local binding metadata is repeated at every reference.
            if key != "local":
                yield from walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from walk(value)


def positions(source):
    starts = [0]
    starts.extend(i + 1 for i, byte in enumerate(source) if byte == 10)
    def offset(location, end=False):
        match = re.fullmatch(r"(\d+),(\d+) - (\d+),(\d+)", location)
        if not match:
            raise ValueError("invalid AST location: %r" % location)
        row, col = map(int, match.groups()[2:] if end else match.groups()[:2])
        return starts[row] + col
    return offset


def ungroup(expr):
    while isinstance(expr, dict) and expr.get("type") == "AstExprGroup":
        expr = expr.get("expr")
    return expr


def local_name(expr):
    expr = ungroup(expr)
    if isinstance(expr, dict) and expr.get("type") == "AstExprLocal":
        return expr["local"]["name"]
    return None


def decode_ast(output):
    """Read parser JSON without treating arbitrary Lua string bytes as UTF-8.

    luau-ast emits the decoded contents of string literals directly, including
    bytes >= 128. Surrogate escapes preserve those bytes without changing the
    source locations or confusing them with valid Unicode text.
    """
    sys.setrecursionlimit(max(sys.getrecursionlimit(), 10000))
    return json.loads(output.decode('utf-8', 'surrogateescape'))


def instrument(source, ast_tool=None, capture_makers=False):
    """Return instrumented bytes and an auditable hook manifest.

    Native locations use byte columns, so edits are applied to bytes, backwards.
    Strings, comments, scopes, and original line numbers remain intact.
    """
    if isinstance(source, str):
        source = source.encode("utf-8")
    ast_tool = ast_tool or shutil.which("luau-ast")
    if not ast_tool:
        raise RuntimeError("luau-ast CLI is required for runtime AST hooks")
    with tempfile.TemporaryDirectory(prefix="lph-ast-") as directory:
        path = Path(directory) / "input.luau"
        path.write_bytes(source)
        result = subprocess.run([ast_tool, str(path)], capture_output=True, timeout=30)
    if result.returncode:
        raise ValueError("Luau AST parse failed: " + result.stderr.decode("utf-8", "replace")[:1500])
    # Deep dispatch trees are legal Luau and can exceed Python's JSON depth.
    tree = decode_ast(result.stdout)
    root = tree.get("root")
    if not root:
        raise ValueError("Luau parser returned no AST root")
    offset = positions(source)
    edits = defaultdict(list)
    loops, dispatches = 0, []
    if capture_makers not in (False, True, 'auto'):
        raise ValueError('capture_makers must be false, true, or auto')
    makers = []
    maker_status = {'mode': 'auto' if capture_makers == 'auto' else 'on' if capture_makers else 'off',
                    'status': 'disabled'}
    if capture_makers:
        from src.maker_capture import capture_edits
        try:
            maker_edits, makers = capture_edits(source, root)
        except ValueError as exc:
            if capture_makers != 'auto':
                raise
            maker_edits = []
            maker_status.update(status='dispatch-fallback', reason=str(exc))
        else:
            maker_status['status'] = 'enabled'
        for position, code in maker_edits:
            edits[position].append(code)
    for node in walk(root):
        if node.get("type") not in LOOPS:
            continue
        body = node.get("body")
        if not isinstance(body, dict):
            continue
        loops += 1
        start = offset(body["location"])
        edits[start].append(GUARD)
        for statement in body.get("body", [])[:4]:
            if statement.get("type") != "AstStatLocal" or len(statement.get("vars", [])) != 1 or len(statement.get("values", [])) != 1:
                continue
            expr = ungroup(statement["values"][0])
            if expr.get("type") != "AstExprIndexExpr":
                continue
            array, pc = local_name(expr.get("expr")), local_name(expr.get("index"))
            if not array or not pc:
                continue
            pc_binding = ungroup(expr["index"])["local"]["location"]
            names = set()
            for part in walk(body):
                if part.get("type") != "AstExprIndexExpr":
                    continue
                index = ungroup(part.get("index"))
                table = ungroup(part.get("expr"))
                if local_name(index) != pc or index["local"]["location"] != pc_binding or not local_name(table):
                    continue
                # A local declared inside this loop is not visible at its head.
                if offset(table["local"]["location"]) < start:
                    names.add(local_name(table))
            if array not in names or len(names) < 3:
                continue
            loop_id = len(dispatches) + 1
            opcode = statement["vars"][0]["name"]
            fields = ",".join("%s=%s" % (name, name) for name in sorted(names))
            capture = (" if not __LPH_SEEN[%s] then __LPH_CAPTURE(%s,{%s}) end;" % (array, array, fields))
            trace = (" __LPH_T.n+=1;if __LPH_T.n<=__LPH_T.N then "
                     "__LPH_T[__LPH_T.n]={__LPH_SEEN[%s],%s,%s} end;" % (array, pc, opcode))
            edits[offset(statement["location"])].append(capture)
            trace_at = offset(statement["location"], end=True)
            if source[trace_at - 1:trace_at] == b';':
                pass
            elif source[trace_at:trace_at + 1] == b';':
                trace_at += 1
            else:
                trace = ';' + trace
            edits[trace_at].append(trace)
            dispatches.append({"id": loop_id, "opcode": opcode, "opcode_array": array, "pc": pc, "arrays": sorted(names), "location": node["location"]})
            break
    for position in sorted(edits, reverse=True):
        source = source[:position] + "".join(edits[position]).encode() + source[position:]
    manifest = {"parser": str(ast_tool), "loop_guards": loops, "dispatches": dispatches}
    if capture_makers:
        manifest['makers'] = makers
    manifest['maker_capture'] = maker_status
    return source, manifest
