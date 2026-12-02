#!/usr/bin/env python3
"""Export AST-specialized VM handlers and a runnable, self-contained Luau loader.

This preserves the interpreter context through live variable accessors. It is
an executable transformed loader, not a claim of original-source recovery.
Unknown/dynamic guards remain intact and out-of-range opcodes use the complete
original dispatch body. No dump-derived operand or proto object is invented.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))
from runtime_hooks import decode_ast, local_name, positions, ungroup, walk


UNKNOWN = object()
COMPARE = {"CompareLt": lambda a, b: a < b, "CompareLe": lambda a, b: a <= b,
           "CompareGt": lambda a, b: a > b, "CompareGe": lambda a, b: a >= b,
           "CompareEq": lambda a, b: a == b, "CompareNe": lambda a, b: a != b}


def parse_ast(raw, ast_tool=None):
    ast_tool = ast_tool or shutil.which('luau-ast')
    if not ast_tool:
        raise RuntimeError('luau-ast is required for native handler export')
    result = subprocess.run([str(ast_tool), '-'], input=raw, capture_output=True, timeout=60)
    if result.returncode:
        raise ValueError('native Luau parse failed: ' + result.stderr.decode('utf-8', 'replace')[:1500])
    tree = decode_ast(result.stdout).get('root')
    if not tree:
        raise ValueError('native parser returned no AST root')
    return tree


def truth(value):
    return value is not False and value is not None


def constant(expr, binding, opcode):
    expr = ungroup(expr)
    if not isinstance(expr, dict):
        return UNKNOWN
    kind = expr.get('type')
    if kind == 'AstExprLocal' and expr['local']['location'] == binding:
        return opcode
    if kind == 'AstExprConstantNumber':
        return expr['value']
    if kind == 'AstExprConstantBool':
        return expr['value']
    if kind == 'AstExprConstantNil':
        return None
    if kind == 'AstExprUnary' and expr.get('op') == 'Not':
        value = constant(expr.get('expr'), binding, opcode)
        return UNKNOWN if value is UNKNOWN else not truth(value)
    if kind == 'AstExprBinary':
        left = constant(expr.get('left'), binding, opcode)
        op = expr.get('op')
        # Even an expression whose other branch is unknown can be skipped if
        # Lua's actual short-circuit semantics prove it is never evaluated.
        if op == 'And' and left is not UNKNOWN and not truth(left):
            return left
        if op == 'Or' and left is not UNKNOWN and truth(left):
            return left
        right = constant(expr.get('right'), binding, opcode)
        if left is UNKNOWN or right is UNKNOWN:
            return UNKNOWN
        if op == 'And':
            return right if truth(left) else left
        if op == 'Or':
            return left if truth(left) else right
        if op in COMPARE:
            if op in ('CompareEq', 'CompareNe'):
                equal = type(left) is type(right) and left == right
                if type(left) in (int, float) and type(right) in (int, float):
                    equal = left == right
                return equal if op == 'CompareEq' else not equal
            if type(left) not in (int, float) or type(right) not in (int, float):
                return UNKNOWN
            return COMPARE[op](left, right)
    return UNKNOWN


def child_nodes(node):
    for key, value in node.items():
        if key == 'local':
            continue
        if isinstance(value, dict) and value.get('type'):
            yield value
        elif isinstance(value, list):
            yield from (item for item in value if isinstance(item, dict) and item.get('type'))


def find_dispatch(root):
    candidates = []
    def visit(node, function=None):
        if not isinstance(node, dict):
            return
        if node.get('type') == 'AstExprFunction':
            function = node
        if node.get('type') in ('AstStatWhile', 'AstStatRepeat'):
            statements = node.get('body', {}).get('body', [])
            for index, statement in enumerate(statements[:4]):
                if statement.get('type') != 'AstStatLocal' or len(statement.get('vars', [])) != 1 or len(statement.get('values', [])) != 1:
                    continue
                value = ungroup(statement['values'][0])
                if value.get('type') != 'AstExprIndexExpr':
                    continue
                array, pc = local_name(value.get('expr')), local_name(value.get('index'))
                if not array or not pc or index != 0 or len(statements) < 3:
                    continue
                tail = statements[-1]
                if tail.get('type') != 'AstStatCompoundAssign' or tail.get('op') != 'Add':
                    continue
                if local_name(tail.get('var')) != pc or ungroup(tail.get('value')).get('value') != 1:
                    continue
                pc_binding = ungroup(value['index'])['local']['location']
                if ungroup(tail['var'])['local']['location'] != pc_binding:
                    continue
                candidates.append({'loop': node, 'function': function, 'head': statement,
                                   'statements': statements[1:-1], 'tail': tail,
                                   'opcode': statement['vars'][0], 'opcode_array': array,
                                   'pc': pc, 'pc_binding': pc_binding})
        for child in child_nodes(node):
            visit(child, function)
    visit(root)
    if not candidates:
        raise ValueError('expected one unambiguous VM dispatch with a post-increment; found %d' % len(candidates))
    for candidate in candidates:
        binding = candidate['opcode']['location']
        def is_opcode(expr):
            expr = ungroup(expr)
            return expr.get('type') == 'AstExprLocal' and expr['local']['location'] == binding
        candidate['comparisons'] = sum(
            1 for node in walk(candidate['statements'])
            if node.get('type') == 'AstExprBinary' and node.get('op') in COMPARE and
            (is_opcode(node.get('left', {})) or is_opcode(node.get('right', {}))))
    largest = max(candidate['comparisons'] for candidate in candidates)
    selected = [candidate for candidate in candidates if candidate['comparisons'] == largest]
    if len(selected) != 1:
        raise ValueError('expected one unambiguous VM dispatch with a post-increment; '
                         'found %d with no unique largest opcode comparison tree' % len(candidates))
    dispatch = selected[0]
    # Several real loaders also have small bootstrap interpreters. Transform
    # the uniquely most discriminating dispatch and preserve all other loops.
    # This is selection of an optimization target, not a claim to have removed
    # every VM in the input.
    dispatch['candidates'] = [{'location': candidate['loop']['location'],
                               'opcode': candidate['opcode']['name'],
                               'comparisons': candidate['comparisons']}
                              for candidate in candidates]
    return dispatch


class HandlerRenderer:
    def __init__(self, source, dispatch, context_name, opcode_name, break_name, continue_name):
        self.source = source
        self.dispatch = dispatch
        self.offset = positions(source)
        self.context = context_name
        self.opcode_name = opcode_name
        self.break_name, self.continue_name = break_name, continue_name
        self.binding = dispatch['opcode']['location']
        self.loop_start = self.offset(dispatch['loop']['location'])
        self.external, self.globals = {}, set()
        self.folded = 0
        self.opcode_written = False
        for statement in dispatch['statements']:
            for node in walk(statement):
                if node.get('type') == 'AstExprLocal':
                    local = node['local']
                    if local['location'] != self.binding and self.offset(local['location']) < self.loop_start:
                        previous = self.external.setdefault(local['name'], local['location'])
                        if previous != local['location']:
                            raise ValueError('ambiguous external binding: ' + local['name'])
                elif node.get('type') == 'AstExprGlobal':
                    self.globals.add(node['global'])
                if node.get('type') in ('AstStatAssign', 'AstStatCompoundAssign', 'AstStatFunction'):
                    if node['type'] == 'AstStatAssign':
                        targets = node.get('vars', [])
                    else:
                        targets = [node['name'] if node['type'] == 'AstStatFunction' else node['var']]
                    if any(ungroup(target).get('type') == 'AstExprLocal' and
                           ungroup(target)['local']['location'] == self.binding for target in targets):
                        self.opcode_written = True

    def span(self, node):
        return self.offset(node['location']), self.offset(node['location'], end=True)

    def render(self, nodes, opcode=None, bounds=None, depths=(0, 0), promote_elseif=False):
        if bounds is None:
            bounds = self.span(nodes[0])[0], self.span(nodes[-1])[1]
        begin, end = bounds
        edits = []
        def visit(node, loops=0, functions=0):
            kind = node.get('type')
            if 'location' not in node:
                for child in child_nodes(node):
                    visit(child, loops, functions)
                return
            start, stop = self.span(node)
            is_elseif = kind == 'AstStatIf' and self.source[start:start + 6] == b'elseif'
            promoted = promote_elseif and node is nodes[0]
            if kind == 'AstStatIf' and opcode is not None and not self.opcode_written:
                value = constant(node.get('condition'), self.binding, opcode)
                if value is not UNKNOWN:
                    selected = node.get('thenbody') if truth(value) else node.get('elsebody')
                    text = b''
                    if selected:
                        children = selected.get('body', []) if selected.get('type') == 'AstStatBlock' else [selected]
                        if children:
                            text = self.render(children, opcode, self.span(selected), (loops, functions),
                                               promote_elseif=selected.get('type') == 'AstStatIf')
                    self.folded += 1
                    # An elseif inside an unfurled dynamic parent must keep
                    # its else branch and the parent's final end. A selected
                    # elseif rendered on its own instead becomes a plain if.
                    replacement = b'do ' + text + b' end '
                    if is_elseif and not promoted:
                        replacement = b'else ' + replacement + b'end '
                    # A space is safe whether the AST includes a semicolon or
                    # leaves one in the source; `;;` is invalid Luau.
                    edits.append((start, stop, replacement))
                    return
            if is_elseif and promoted:
                edits.append((start, start + 4, b''))
            if kind == 'AstExprLocal':
                local = node['local']
                if local['location'] == self.binding:
                    edits.append((start, stop, self.opcode_name.encode()))
                elif self.external.get(local['name']) == local['location']:
                    edits.append((start, stop, ('%s[%s]' % (self.context, json.dumps(local['name']))).encode()))
                elif self.offset(local['location']) < begin:
                    # A binding declared inside the dispatch but outside this
                    # slice must be retained by a surrounding selected block.
                    pass
                return
            if kind == 'AstExprGlobal':
                edits.append((start, stop, ('%s[%s]' % (self.context, json.dumps('$global:' + node['global']))).encode()))
                return
            if kind in ('AstStatBreak', 'AstStatContinue') and loops == 0 and functions == 0:
                marker = self.break_name if kind == 'AstStatBreak' else self.continue_name
                edits.append((start, stop, ('return ' + marker + ' ').encode()))
                return
            if kind in ('AstStatWhile', 'AstStatRepeat', 'AstStatFor', 'AstStatForIn'):
                loops += 1
            if kind == 'AstExprFunction':
                functions += 1
            for child in child_nodes(node):
                visit(child, loops, functions)
        for node in nodes:
            visit(node, *depths)
        result = self.source[begin:end]
        previous = end
        for start, stop, text in sorted(edits, reverse=True):
            if stop > previous or start < begin:
                raise ValueError('overlapping AST rewrite')
            result = result[:start - begin] + text + result[stop - begin:]
            previous = start
        return result


def render_handler_module(renderer, maximum, fallthrough):
    """Render the complete dispatch protocol for native and contextual lifting."""
    context, opcode = renderer.context, renderer.opcode_name
    def function(body):
        return ('function(%s,%s,...)\ndo\n' % (context, opcode)).encode() + body + ('\nend\nreturn %s\nend' % fallthrough).encode()
    original = renderer.render(renderer.dispatch['statements'])
    functions = [('[%d]=' % number).encode() + function(renderer.render(renderer.dispatch['statements'], number))
                 for number in range(maximum + 1)]
    return (('local %s,%s,%s={},{},{}\nlocal handlers={\n' %
             (fallthrough, renderer.break_name, renderer.continue_name)).encode() +
            b',\n'.join(functions) + b'\n}\nlocal fallback=' + function(original) +
            ('\nreturn {next=%s,stop=%s,again=%s,step=function(c,o,...)\n'
             'return (handlers[o] or fallback)(c,o,...)\nend}\n' %
             (fallthrough, renderer.break_name, renderer.continue_name)).encode())


def validate_handler_scope(renderer):
    """Bindings moved into handlers must not escape into surrounding loop control."""
    dispatch = renderer.dispatch
    body_begin = renderer.span(dispatch['statements'][0])[0]
    body_end = renderer.span(dispatch['statements'][-1])[1]
    for node in walk(dispatch['loop']):
        if node.get('type') != 'AstExprLocal':
            continue
        start, end = renderer.span(node)
        if body_begin <= start and end <= body_end:
            continue
        local = node['local']
        declaration = renderer.offset(local['location'])
        if body_begin <= declaration < body_end:
            raise ValueError('dispatch-local binding escapes into loop control: ' + local['name'])
        if local['location'] == renderer.binding and renderer.opcode_written:
            raise ValueError('mutated opcode escapes into loop control: ' + local['name'])
    for statement in dispatch['statements']:
        for node in walk(statement):
            if node.get('type') != 'AstExprLocal':
                continue
            local = node['local']
            if (local['location'] != renderer.binding and
                    renderer.offset(local['location']) < renderer.span(dispatch['head'])[1] and
                    local['name'] not in renderer.external):
                raise ValueError('loop-local binding cannot be captured before dispatch: ' + local['name'])
    return body_begin, body_end


def export_native(source_path, outdir, maximum=255, ast_tool=None, bytecode_path=None):
    source_path, outdir = Path(source_path).resolve(), Path(outdir).resolve()
    if not 0 <= maximum <= 1023:
        raise ValueError('maximum opcode must be between 0 and 1023')
    raw = source_path.read_bytes()
    root = parse_ast(raw, ast_tool)
    dispatch = find_dispatch(root)
    prefix = '__lph_native'
    while prefix.encode() in raw:
        prefix += '_'
    context, opcode = prefix + '_ctx', prefix + '_op'
    fallthrough, stop, again = prefix + '_next', prefix + '_break', prefix + '_continue'
    renderer = HandlerRenderer(raw, dispatch, context, opcode, stop, again)
    # A repeat condition (or future dispatch shape) can refer to a local
    # declared inside the extracted body. Moving its declaration into a
    # handler would otherwise silently turn that reference into a global.
    body_begin, body_end = validate_handler_scope(renderer)
    module = render_handler_module(renderer, maximum, fallthrough)
    offset = renderer.offset
    loop_begin = offset(dispatch['loop']['location'])
    readers, writers = [], []
    for name in sorted(renderer.external):
        key = json.dumps(name)
        readers.append('[%s]=function()return %s end' % (key, name))
        writers.append('[%s]=function(v)%s=v end' % (key, name))
    for name in sorted(renderer.globals):
        key = json.dumps('$global:' + name)
        readers.append('[%s]=function()return %s end' % (key, name))
        writers.append('[%s]=function(v)%s=v end' % (key, name))
    module_name, result_name = prefix + '_module', prefix + '_result'
    helpers = prefix + '_helpers'
    setup = ('local %s=%s.context({%s},{%s});\n' % (context, helpers, ','.join(readers), ','.join(writers))).encode()
    dispatch_marker = ('-- ' + prefix + '_dispatch\n').encode()
    setup += dispatch_marker
    has_varargs = dispatch['function'] is None or bool(dispatch['function'].get('vararg'))
    invoke = (('local %s=%s.pack(%s.step(%s,%s%s));\n' %
               (result_name, helpers, module_name, context, dispatch['opcode']['name'], ',...' if has_varargs else '')) +
              ('if %s[1]==%s.stop then break elseif %s[1]==%s.again then continue '
                'elseif %s[1]~=%s.next then return %s.unpack(%s,1,%s.n) end ' %
               (result_name, module_name, result_name, module_name, result_name, module_name,
                helpers, result_name, result_name))).encode()
    header = (('--!nocheck\n-- Native AST-specialized Luraph loader. VM helpers/context remain; not original-source recovery.\n'
               'local %s={pack=table.pack,unpack=table.unpack,context=function(readers,writers)\n'
               'return setmetatable({}, {__index=function(_,k)return readers[k]() end,'
               '__newindex=function(_,k,v)return writers[k](v) end}) end}\n'
               'local %s=(function()\n' % (helpers, module_name)).encode() + module + b'\nend)();\n')
    transformed = raw[:body_begin] + invoke + raw[body_end:]
    transformed = transformed[:loop_begin] + setup + transformed[loop_begin:]
    transformed = header + transformed
    bytecode = None
    if bytecode_path:
        bytecode = Path(bytecode_path).read_bytes()
        literal = b'"' + ''.join('\\%03d' % byte for byte in bytecode).encode() + b'"'
        transformed = (b'--!nocheck\n-- Bound compression loader and original bytecode buffer.\n'
                       b'local ' + prefix.encode() + b'_input=buffer.fromstring(' + literal + b')\n'
                       b'local ' + prefix.encode() + b'_entry=(function(...)\n' + transformed +
                       b'\nend)(' + prefix.encode() + b'_input)\nreturn ' + prefix.encode() + b'_entry(...)\n')
    # Parse both outputs before writing files, so an unsupported construct
    # cannot leave an apparently usable but syntactically broken loader.
    parse_ast(module, ast_tool)
    parse_ast(transformed, ast_tool)
    outdir.mkdir(parents=True, exist_ok=True)
    module_path, mapped_path = outdir / 'native_handlers.luau', outdir / 'native_loader.luau'
    module_path.write_bytes(module)
    mapped_path.write_bytes(transformed)
    arrays = {dispatch['opcode_array']}
    for statement in dispatch['statements']:
        for node in walk(statement):
            if node.get('type') == 'AstExprIndexExpr' and local_name(node.get('index')) == dispatch['pc']:
                index = ungroup(node['index'])
                array = ungroup(node.get('expr'))
                name = local_name(array)
                if (name and index['local']['location'] == dispatch['pc_binding'] and
                        renderer.external.get(name) == array['local']['location']):
                    arrays.add(name)
    report = {'source': str(source_path), 'source_sha256': hashlib.sha256(raw).hexdigest(),
              'format': 'native-context-preserving-loader', 'executable_luau': True,
              'self_contained': True, 'uses_virtual_machine': True,
              'complete_source_recovery': False, 'requires_original_vm_helpers': True,
              'handlers': maximum + 1, 'fallback': 'complete original dispatch for other opcodes',
              'folded_opcode_conditions': renderer.folded,
              'captured_locals': sorted(renderer.external), 'captured_globals': sorted(renderer.globals),
              'instruction_arrays': sorted(arrays), 'bytecode_embedded': bytecode is not None,
              'bytecode_sha256': hashlib.sha256(bytecode).hexdigest() if bytecode is not None else None,
              'opcode_array': dispatch['opcode_array'], 'pc': dispatch['pc'],
              'varargs_forwarded': has_varargs, 'opcode_mutations_disable_folding': renderer.opcode_written,
              'dispatch_location': dispatch['loop']['location'], 'dispatch_candidates': dispatch['candidates'],
              'dispatch_source_offset': loop_begin,
              'native_dispatch_source_offset': transformed.index(dispatch_marker) + len(dispatch_marker),
              'native_dispatch_marker': dispatch_marker.decode('ascii'),
              'other_dispatch_loops_preserved': len(dispatch['candidates']) - 1,
              'module': module_path.name, 'loader': mapped_path.name, 'syntax_valid': True}
    (outdir / 'native_report.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


def validate_native(source_path, outdir, report, luau=None, timeout=20, bytecode_path=None):
    """Compare full ordered per-proto PC traces against the original fake runner.

    This measures the paths observed in this environment, not equivalence for
    unexecuted paths or reflective debug/stack-inspection behavior.
    """
    from concurrent.futures import ThreadPoolExecutor
    if __package__:
        from . import make_runner
        from .dump_log import parse_log, parse_value
    else:
        import make_runner
        from dump_log import parse_log, parse_value
    luau = luau or shutil.which('luau')
    if not luau:
        raise RuntimeError('luau is required for differential validation')
    outdir = Path(outdir).resolve()
    paths = [('original', Path(source_path).resolve(), bytecode_path, report.get('dispatch_source_offset')),
             ('native', outdir / report['loader'], None, report.get('native_dispatch_source_offset'))]
    def run(item):
        name, source, data, dispatch_offset = item
        if name == 'native' and report.get('native_dispatch_marker'):
            marker = report['native_dispatch_marker'].encode('ascii')
            raw = source.read_bytes()
            if raw.count(marker) != 1:
                raise ValueError('native loader must contain exactly one selected dispatch marker')
            dispatch_offset = raw.index(marker) + len(marker)
        target = outdir / 'validation' / name
        target.mkdir(parents=True, exist_ok=True)
        runner = target / 'runner.luau'
        make_runner.build_runner(source, runner, bytecode_path=data,
                                 capture_arrays=report['instruction_arrays'], dispatch_offset=dispatch_offset)
        try:
            process = subprocess.run([str(luau), str(runner)], capture_output=True, timeout=timeout)
            log = process.stdout.decode('utf-8', 'replace')
            stderr = process.stderr.decode('utf-8', 'replace')
            timed_out = False
            exit_code = process.returncode
        except subprocess.TimeoutExpired as exc:
            log = (exc.stdout or b'').decode('utf-8', 'replace')
            stderr, timed_out, exit_code = 'validation timed out', True, 124
        (target / 'run.log').write_text(log + '\n' + stderr)
        state, traces, protos = parse_log(log)
        success = re.search(r'^=== DONE ok=(true|false) ===$', log, re.M)
        results = re.search(r'^=== RESULTS (\d+) ===\n', log, re.M)
        result_values = log[results.end():].splitlines()[:int(results[1])] if results else None
        if result_values is not None:
            result_values = [parse_value(value) for value in result_values]
            if success and success[1] == 'false':
                # Handler extraction changes generated lines, not error text.
                result_values = [re.sub(re.escape(str(runner)) + r':\d+', '<source>', value)
                                 if isinstance(value, str) else value for value in result_values]
        event_match = re.search(r'^=== EVENTS (\d+) ===\n([^\n]*)', log, re.M)
        events = event_match[2].split() if event_match else None
        output_match = re.search(r'^=== OUTPUTS (\d+) comparable=(true|false) ===\n', log, re.M)
        output = log[output_match.end():].splitlines()[:int(output_match[1])] if output_match else None
        observations_complete = bool(results and event_match and output_match) and (
            len(result_values) == int(results[1]) and len(events) == int(event_match[1]) and
            len(output) == int(output_match[1]))
        return name, {'exit_code': exit_code, 'timed_out': timed_out,
                      'vm_success': success[1] == 'true' if success else None,
                      'results': result_values, 'events': events, 'output': output,
                      'output_comparable': bool(output_match and output_match[2] == 'true'),
                      'observations_complete': observations_complete,
                      'traces': {str(k): v['pcs'] for k, v in traces.items()},
                      'protos': protos, 'state_present': bool(state)}
    with ThreadPoolExecutor(max_workers=2) as executor:
        runs = dict(executor.map(run, paths))
    before, after = runs['original'], runs['native']
    trace_equal = before['traces'] == after['traces']
    event_order_equal = before['events'] == after['events']
    scalar_mismatches, compared = [], 0
    def scalar(value):
        return value is None or type(value) in (str, bool, int, float) or (isinstance(value, dict) and set(value) == {'bytes'})
    def scalar_arrays(protos):
        return {(proto, name, pc): value for proto, arrays in protos.items()
                for name, values in arrays.items()
                if name in report['instruction_arrays'] and isinstance(values, dict)
                for pc, value in values.items() if scalar(value)}
    a, b = scalar_arrays(before['protos']), scalar_arrays(after['protos'])
    for proto, name, pc in sorted(set(a) | set(b)):
        key = proto, name, pc
        compared += 1
        if key not in a or key not in b or type(a[key]) is not type(b[key]) or a[key] != b[key]:
            scalar_mismatches.append({'proto': proto, 'array': name, 'pc': pc})
    events = sum(len(trace) for trace in before['traces'].values())
    results_comparable = all(run['results'] is not None and all(scalar(v) for v in run['results']) for run in runs.values())
    results_equal = results_comparable and before['results'] == after['results'] and [type(v) for v in before['results']] == [type(v) for v in after['results']]
    output_equal = all(run['output_comparable'] for run in runs.values()) and before['output'] == after['output']
    complete_runs = all(not run['timed_out'] and run['exit_code'] == 0 and run['vm_success'] is not None and run['observations_complete'] for run in runs.values())
    passed = (complete_runs and bool(events) and trace_equal and event_order_equal and results_equal and
              output_equal and not scalar_mismatches and before['vm_success'] == after['vm_success'])
    result = {'passed': passed, 'scope': 'observed fake-environment executions only',
               'complete_source_recovery': False, 'trace_equal': trace_equal,
               'event_order_equal': event_order_equal, 'results_comparable': results_comparable,
               'event_format': 'proto:pc:opcode',
               'results_equal': results_equal, 'output_equal': output_equal,
               'execution_completed': all(run['vm_success'] is True for run in runs.values()),
              'original_protos': len(before['protos']), 'native_protos': len(after['protos']),
              'trace_events': events, 'scalar_values_compared': compared,
              'scalar_mismatches': scalar_mismatches,
               'runs': {name: {k: v for k, v in run.items() if k not in ('traces', 'protos', 'events', 'output')}
                       for name, run in runs.items()}}
    (outdir / 'native_validation.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('outdir')
    parser.add_argument('--max-opcode', type=int, default=255)
    parser.add_argument('--luau-ast')
    parser.add_argument('--bytecode', help='embed an extracted compression-loader buffer')
    parser.add_argument('--validate', action='store_true', help='compare observed traces with the original loader')
    parser.add_argument('--luau')
    parser.add_argument('--timeout', type=float, default=20)
    args = parser.parse_args()
    try:
        report = export_native(args.source, args.outdir, args.max_opcode, args.luau_ast, args.bytecode)
        if args.validate:
            report['validation'] = validate_native(args.source, args.outdir, report, args.luau, args.timeout, args.bytecode)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    return 0 if not args.validate or report['validation']['passed'] else 2


if __name__ == '__main__':
    sys.exit(main())
