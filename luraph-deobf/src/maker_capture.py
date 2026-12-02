"""Capture real 14.9 prototype identities at closure creation, before execution.

Dispatch-only snapshots cannot reconstruct the closure maker's environment or
attribute functions to child protos. Resolve local declarations through the AST
and keep the original proto table as the capture key. No dump-derived table is
used as a replacement for an original object.
"""
import hashlib
import json
import re

from runtime_hooks import local_name, positions, ungroup, walk

if __package__:
    from .native_export import child_nodes, find_dispatch
else:
    from native_export import child_nodes, find_dispatch


def chunk_key(source):
    value = 0
    for byte in source:
        value = (value * 31 + byte) % 2147483648
    return '%d_%d' % (len(source), value)


def own_nodes(node):
    """Visit one lexical function body, excluding nested function bodies."""
    yield node
    for child in child_nodes(node):
        if child.get('type') != 'AstExprFunction':
            yield from own_nodes(child)


def visible_bindings(path):
    """Resolve locals in scope immediately after the final statement.

    Declarations in sibling blocks have already gone out of scope. A name's
    spelling alone cannot prove that a capture still refers to the same cell.
    """
    bindings = {}

    def declare(statement):
        if statement.get('type') == 'AstStatLocal':
            for local in statement['vars']:
                bindings[local['name']] = local
        elif statement.get('type') == 'AstStatLocalFunction':
            local = statement['name']
            bindings[local['name']] = local

    for index, node in enumerate(path):
        kind = node.get('type')
        child = path[index + 1] if index + 1 < len(path) else None
        if kind == 'AstExprFunction':
            for local in node.get('args', []):
                bindings[local['name']] = local
            if node.get('self'):
                local = node['self']
                bindings[local['name']] = local
        elif kind == 'AstStatBlock':
            for statement in node.get('body', []):
                if statement is child:
                    break
                declare(statement)
        elif kind == 'AstStatLocalFunction':
            declare(node)
        elif kind == 'AstStatFor' and child is node.get('body'):
            local = node['var']
            bindings[local['name']] = local
        elif kind == 'AstStatForIn' and child is node.get('body'):
            for local in node['vars']:
                bindings[local['name']] = local
    declare(path[-1])
    return bindings


def maker_info(root, source):
    dispatch = find_dispatch(root)
    path = None

    def visit(node, ancestors):
        nonlocal path
        if node is dispatch['loop']:
            path = ancestors + [node]
            return
        for child in child_nodes(node):
            visit(child, ancestors + [node])

    visit(root, [])
    if not path:
        raise ValueError('selected dispatch is absent from source AST')
    functions = [node for node in path if node.get('type') == 'AstExprFunction']
    vm_index = next((index for index in range(len(functions) - 1, -1, -1)
                     if functions[index].get('vararg') and not functions[index].get('args')), None)
    if vm_index is None or vm_index == 0:
        raise ValueError('no enclosing VM closure and closure maker were proved')
    vm, maker = functions[vm_index], functions[vm_index - 1]
    if len(maker.get('args', [])) < 2:
        raise ValueError('closure maker needs distinct prototype and upvalue parameters')
    statement, closure = None, None
    for node in path[:path.index(vm)][::-1]:
        if node.get('type') == 'AstExprFunction':
            break
        if node.get('type') not in ('AstStatAssign', 'AstStatLocal'):
            continue
        for target, value in zip(node['vars'], node['values']):
            if ungroup(value) is vm:
                name = target.get('name') if node['type'] == 'AstStatLocal' else local_name(target)
                if name:
                    statement, closure = node, name
                    break
        if statement:
            break
    if statement is None:
        raise ValueError('VM closure is not assigned to an unambiguous maker-local binding')
    statement_path = path[:path.index(statement) + 1]
    visible = visible_bindings(statement_path)
    if '__LPH_MAKER' in visible:
        raise ValueError('VM capture hook is shadowed by a local binding')
    offset = positions(source)
    vm_start = offset(vm['location'])
    parameters = {arg['location']: (index, arg) for index, arg in enumerate(maker['args'])}
    opcode_expr = ungroup(dispatch['head']['values'][0])['expr']
    opcode_binding = ungroup(opcode_expr)['local']['location']
    origin = None
    for node in own_nodes(maker['body']):
        if node.get('type') != 'AstStatLocal':
            continue
        for index, variable in enumerate(node['vars']):
            if variable['location'] == opcode_binding and index < len(node['values']):
                origin = ungroup(node['values'][index])
    if not origin or origin.get('type') != 'AstExprIndexExpr':
        raise ValueError('opcode array is not read directly from a prototype parameter')
    proto_ref = ungroup(origin['expr'])
    if proto_ref.get('type') != 'AstExprLocal' or proto_ref['local']['location'] not in parameters:
        raise ValueError('opcode array origin does not prove the prototype parameter')
    proto_index, proto = parameters[proto_ref['local']['location']]
    overwritten = set()
    for node in own_nodes(maker['body']):
        kind = node.get('type')
        if kind not in ('AstStatAssign', 'AstStatCompoundAssign', 'AstStatFunction'):
            continue
        if offset(node['location']) > offset(statement['location']):
            continue
        targets = node.get('vars', []) if kind == 'AstStatAssign' else (
            [node['var']] if kind == 'AstStatCompoundAssign' else
            [node['name']] if kind == 'AstStatFunction' else [])
        for target in targets:
            target = ungroup(target)
            if target.get('type') == 'AstExprLocal':
                overwritten.add(target['local']['location'])
    if proto['location'] in overwritten or opcode_binding in overwritten:
        raise ValueError('prototype parameter or opcode-array binding is reassigned before capture')
    remaining = [index for index, arg in enumerate(maker['args'])
                 if index != proto_index and arg['location'] not in overwritten
                 and visible.get(arg['name'], {}).get('location') == arg['location']]
    upvalues_index = remaining[0] if len(remaining) == 1 else None
    upvalues = maker['args'][upvalues_index] if upvalues_index is not None else None

    # All referenced outer bindings must be visible at the assignment end.
    # Reject two lexical bindings with one spelling instead of conflating them.
    captures = {}
    for local in [proto] + ([upvalues] if upvalues else []):
        if visible.get(local['name'], {}).get('location') != local['location']:
            raise ValueError('maker parameter is shadowed at capture: ' + local['name'])
        captures[local['name']] = local
    for node in walk(vm):
        if node.get('type') != 'AstExprLocal':
            continue
        local = node['local']
        if offset(local['location']) >= vm_start:
            continue
        prior = captures.setdefault(local['name'], local)
        if prior['location'] != local['location']:
            raise ValueError('ambiguous maker capture binding: ' + local['name'])
        if visible.get(local['name'], {}).get('location') != local['location']:
            raise ValueError('maker capture binding is no longer visible: ' + local['name'])
    # The VM object may be used only by helper closures, rather than directly
    # by the interpreter. Outer function arguments are visible here too, unless
    # a maker-local declaration shadows them.
    for function in functions[:vm_index - 1][::-1]:
        for arg in function.get('args', []):
            if (visible.get(arg['name'], {}).get('location') == arg['location']
                    and arg['name'] not in captures):
                captures[arg['name']] = arg
    reserved = {'self', '__seq', '__maker', '__closures', '__kind', '__source'} & captures.keys()
    if reserved:
        raise ValueError('maker capture uses reserved metadata name: ' + ', '.join(sorted(reserved)))
    at = tuple(map(int, re.search(r' - (\d+),(\d+)$', statement['location']).groups()))
    tag = '%s@%d,%d' % ((chunk_key(source),) + at)
    return [{'at': at, 'stmt': statement, 'var': closure, 'proto': proto['name'],
             'proto_index': proto_index, 'upvals_index': upvalues_index,
             'maker': maker, 'vm': vm, 'dispatch': dispatch,
              'captures': sorted(captures), 'bindings': captures, 'tag': tag,
              'pf_key': proto['name'], 'upvalues': upvalues['name'] if upvalues else None,
              'upvalues_status': 'identified' if upvalues else 'not-identified'}]


def capture_edits(source, root):
    edits, manifest = [], []
    offset = positions(source)
    for info in maker_info(root, source):
        fields = ['[%s]=%s' % (json.dumps(name), name) for name in info['captures']]
        fields.append('__maker=' + json.dumps(info['tag']))
        fields.append('__source=' + json.dumps(hashlib.sha256(source).hexdigest()))
        position = offset(info['stmt']['location'], end=True)
        if source[position:position + 1] == b';':
            position += 1
        prefix = ' ' if source[position - 1:position] == b';' else ';'
        code = prefix + '__LPH_MAKER(%s,%s,{%s},%s,%s,%s); ' % (
            info['var'], info['proto'], ','.join(fields), info['dispatch']['opcode_array'],
            info['upvalues'] or 'nil', 'true' if info['upvalues'] else 'false')
        edits.append((position, code))
        manifest.append({key: info[key] for key in
                         ('at', 'var', 'proto', 'proto_index', 'upvals_index', 'upvalues',
                          'upvalues_status', 'captures', 'tag')})
    return edits, manifest
