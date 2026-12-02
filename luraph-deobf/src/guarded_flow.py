"""Preserve guarded handlers and recover their possible normal PC successors.

The module executes with live VM bindings. CFG analysis separately interprets
only the PC/opcode and captured instruction-array scalars. Dynamic guards take
both paths. A captured array is a snapshot, never proof of immutability.
"""
import hashlib
import math
from pathlib import Path

from native_export import (UNKNOWN, HandlerRenderer, child_nodes, constant,
                           find_dispatch, parse_ast, render_handler_module, truth)
from native_export import validate_handler_scope
from runtime_hooks import positions, ungroup


class GuardedFlow:
    def __init__(self, source, ast_tool=None):
        self.source = source
        self.ast_tool = ast_tool
        self.root = parse_ast(source, ast_tool)
        self.dispatch = find_dispatch(self.root)
        self.offset = positions(source)
        self.pc_binding = self.dispatch['pc_binding']
        self.op_binding = self.dispatch['opcode']['location']
        self.array_bindings = {}
        self.mutable_arrays = set()
        self.pc_escapes = False
        self.opcode_written = False
        begin = self.offset(self.dispatch['loop']['location'])

        def visit(node, nested=False):
            if node.get('type') == 'AstExprFunction':
                nested = True
            if nested and self.writes_pc(node):
                self.pc_escapes = True
            targets = (node.get('vars', []) if node.get('type') == 'AstStatAssign' else
                       [node.get('var')] if node.get('type') == 'AstStatCompoundAssign' else
                       [node.get('name')] if node.get('type') == 'AstStatFunction' else [])
            for target in targets:
                target = ungroup(target)
                if (isinstance(target, dict) and target.get('type') == 'AstExprLocal' and
                        target['local']['location'] == self.op_binding):
                    self.opcode_written = True
            if node.get('type') == 'AstExprIndexExpr':
                index, array = ungroup(node.get('index')), ungroup(node.get('expr'))
                if (self.is_pc(index) and array.get('type') == 'AstExprLocal' and
                        self.offset(array['local']['location']) < begin):
                    self.array_bindings[array['local']['location']] = array['local']['name']
            for child in child_nodes(node):
                visit(child, nested)
        for node in self.dispatch['statements']:
            visit(node)
        array_locations = set(self.array_bindings)
        def find_mutation(node, parent=None, field=None):
            kind = node.get('type')
            targets = (node.get('vars', []) if kind == 'AstStatAssign' else
                       [node.get('var')] if kind == 'AstStatCompoundAssign' else [])
            for target in targets:
                target = ungroup(target)
                if target.get('type') == 'AstExprLocal' and target['local']['location'] in array_locations:
                    self.mutable_arrays.add(target['local']['location'])
                elif target.get('type') == 'AstExprIndexExpr':
                    array = ungroup(target.get('expr'))
                    if array.get('type') == 'AstExprLocal' and array['local']['location'] in array_locations:
                        self.mutable_arrays.add(array['local']['location'])
            if kind == 'AstExprLocal' and node['local']['location'] in array_locations:
                # Plain references can escape through aliases, returns,
                # closures, table fields and helper calls. An index base is
                # the only use whose identity remains locally constrained.
                indexed = parent and parent.get('type') == 'AstExprIndexExpr' and field == 'expr'
                if not indexed:
                    self.mutable_arrays.add(node['local']['location'])
            if kind == 'AstExprCall':
                for argument in node.get('args', []):
                    argument = ungroup(argument)
                    if (argument.get('type') == 'AstExprLocal' and
                            argument['local']['location'] in array_locations):
                        self.mutable_arrays.add(argument['local']['location'])
            for key, value in node.items():
                if key == 'local':
                    continue
                if isinstance(value, dict) and value.get('type'):
                    find_mutation(value, node, key)
                elif isinstance(value, list):
                    for child in value:
                        if isinstance(child, dict) and child.get('type'):
                            find_mutation(child, node, key)
        for node in self.dispatch['statements']:
            find_mutation(node)
        # A closure created before the loop can also hold the PC cell.
        function = self.dispatch.get('function')
        owner = function['body'] if function else self.root
        if owner:
            def escaped(node):
                if node.get('type') == 'AstExprFunction':
                    def writing(part):
                        return self.writes_pc(part) or any(writing(child) for child in child_nodes(part))
                    if writing(node):
                        self.pc_escapes = True
                    return
                for child in child_nodes(node):
                    escaped(child)
            escaped(owner)
        # The PC can be an outer captured cell, with a setter in a sibling
        # function outside the VM closure itself. Resolve by binding identity.
        def external_writes(node, inside=False):
            inside = inside or node is function
            if not inside and self.writes_pc(node):
                self.pc_escapes = True
            for child in child_nodes(node):
                external_writes(child, inside)
        if function:
            external_writes(self.root)

    @property
    def loop_source(self):
        location = self.dispatch['loop']['location']
        return self.source[self.offset(location):self.offset(location, end=True)].decode('latin-1')

    @property
    def dispatch_body(self):
        nodes = self.dispatch['statements']
        return self.source[self.offset(nodes[0]['location']):self.offset(nodes[-1]['location'], end=True)].decode('latin-1')

    def is_pc(self, node):
        node = ungroup(node)
        return isinstance(node, dict) and node.get('type') == 'AstExprLocal' and node['local']['location'] == self.pc_binding

    def writes_pc(self, node):
        kind = node.get('type')
        targets = (node.get('vars', []) if kind == 'AstStatAssign' else
                   [node.get('var')] if kind == 'AstStatCompoundAssign' else
                   [node.get('name')] if kind == 'AstStatFunction' else [])
        return any(self.is_pc(target) for target in targets)

    def value(self, expr, pc, opcode, arrays):
        expr = ungroup(expr)
        if not isinstance(expr, dict):
            return UNKNOWN
        if self.is_pc(expr):
            return pc
        kind = expr.get('type')
        if kind == 'AstExprIndexExpr':
            # State/helper fields are live. Only instruction-style array[pc]
            # reads participate in this snapshot model; N[40] is never a
            # constant merely because a capture happened to contain N.
            if not self.is_pc(expr.get('index')):
                return UNKNOWN
            array = ungroup(expr.get('expr'))
            if array.get('type') != 'AstExprLocal':
                return UNKNOWN
            if array['local']['location'] in self.mutable_arrays:
                return UNKNOWN
            name = self.array_bindings.get(array['local']['location'])
            index = self.value(expr.get('index'), pc, opcode, arrays)
            if name not in arrays or type(index) not in (int, float) or not math.isfinite(index) or int(index) != index:
                return UNKNOWN
            value = arrays[name].get(str(int(index)), arrays[name].get(int(index), UNKNOWN))
            # Table/string byte records are not scalar PC/guard evidence.
            return value if value is None or type(value) in (int, float, bool, str) else UNKNOWN
        if kind == 'AstExprUnary':
            value = self.value(expr.get('expr'), pc, opcode, arrays)
            if value is UNKNOWN:
                return UNKNOWN
            if expr.get('op') == 'Not':
                return not truth(value)
            if expr.get('op') == 'Minus' and type(value) in (int, float):
                return -value
            return UNKNOWN
        if kind == 'AstExprBinary':
            op = expr.get('op')
            left = self.value(expr.get('left'), pc, opcode, arrays)
            if left is not UNKNOWN:
                if op == 'And' and not truth(left):
                    return left
                if op == 'Or' and truth(left):
                    return left
            right = self.value(expr.get('right'), pc, opcode, arrays)
            if left is UNKNOWN or right is UNKNOWN:
                return UNKNOWN
            if op == 'And':
                return right if truth(left) else left
            if op == 'Or':
                return left if truth(left) else right
            if op in ('CompareEq', 'CompareNe'):
                equal = (type(left) == type(right) or type(left) in (int, float) and type(right) in (int, float)) and left == right
                return equal if op == 'CompareEq' else not equal
            if type(left) not in (int, float) or type(right) not in (int, float):
                return UNKNOWN
            if op in ('CompareLt', 'CompareLe', 'CompareGt', 'CompareGe'):
                return {'CompareLt': lambda: left < right, 'CompareLe': lambda: left <= right,
                        'CompareGt': lambda: left > right, 'CompareGe': lambda: left >= right}[op]()
            # Restrict arithmetic to exact small integers. Python's unbounded
            # integers must not introduce precision absent from Luau doubles.
            if op in ('Add', 'Sub', 'Mul') and all(math.isfinite(v) and int(v) == v and abs(v) <= 2**26 for v in (left, right)):
                return {'Add': lambda: left + right, 'Sub': lambda: left - right, 'Mul': lambda: left * right}[op]()
            return UNKNOWN
        return constant(expr, self.op_binding, UNKNOWN if self.opcode_written else opcode)

    def analyze(self, pc, opcode, arrays):
        outcomes = {'return': set(), 'stop': set(), 'again': set()}

        def has_pc_write(node):
            if node.get('type') == 'AstExprFunction':
                return False
            return self.writes_pc(node) or any(has_pc_write(child) for child in child_nodes(node))

        def block(node, states, depth=0):
            if not node:
                return states
            if node.get('type') == 'AstStatBlock':
                for statement in node.get('body', []):
                    states = block(statement, states, depth)
                    if not states:
                        break
                return states
            kind = node.get('type')
            if kind == 'AstStatIf':
                yes, no = set(), set()
                for state in states:
                    condition = self.value(node.get('condition'), state, opcode, arrays)
                    if condition is UNKNOWN or truth(condition):
                        yes.add(state)
                    if condition is UNKNOWN or not truth(condition):
                        no.add(state)
                return block(node.get('thenbody'), yes, depth) | block(node.get('elsebody'), no, depth)
            if kind == 'AstStatReturn':
                outcomes['return'].update(states)
                return set()
            if kind in ('AstStatBreak', 'AstStatContinue'):
                if depth:
                    # Loop-local control does not leave the VM dispatch.
                    return set()
                outcomes['stop' if kind == 'AstStatBreak' else 'again'].update(states)
                return set()
            if kind in ('AstStatWhile', 'AstStatRepeat', 'AstStatFor', 'AstStatForIn'):
                if kind == 'AstStatWhile' and all(
                        (value := self.value(node.get('condition'), state, opcode, arrays)) is not UNKNOWN and not truth(value)
                        for state in states):
                    return states
                # Analyze possible VM returns, but do not pretend to solve
                # mutable loop-carried PCs. Loops without PC writes preserve
                # the PC on every normal completion, regardless of iterations.
                block(node.get('body'), states, depth + 1)
                return {UNKNOWN} if states and has_pc_write(node) else states
            if kind == 'AstStatAssign' and self.writes_pc(node):
                assigned = set()
                for state in states:
                    for index, target in enumerate(node.get('vars', [])):
                        if self.is_pc(target):
                            values = node.get('values', [])
                            # Missing RHS may expand a final call/vararg.
                            value = self.value(values[index], state, opcode, arrays) if index < len(values) else UNKNOWN
                            assigned.add(value if type(value) in (int, float) and math.isfinite(value) else UNKNOWN)
                return assigned
            if kind == 'AstStatCompoundAssign' and self.writes_pc(node):
                assigned = set()
                for state in states:
                    value = self.value(node.get('value'), state, opcode, arrays)
                    if node.get('op') in ('Add', 'Sub') and all(type(v) in (int, float) and math.isfinite(v) and abs(v) <= 2**26 for v in (state, value)):
                        assigned.add(state + value if node['op'] == 'Add' else state - value)
                    else:
                        assigned.add(UNKNOWN)
                return assigned
            if self.writes_pc(node):
                return {UNKNOWN} if states else set()
            if kind == 'AstStatDo':
                return block(node.get('body'), states, depth)
            return states

        states = {pc}
        for statement in self.dispatch['statements']:
            states = block(statement, states)
        successors, dynamic = set(), self.pc_escapes
        condition_exits = False
        for state, increment in [(state, 1) for state in states] + [(state, 0) for state in outcomes['again']]:
            if type(state) in (int, float) and math.isfinite(state) and int(state) == state and abs(state) <= 2**52:
                target = int(state) + increment
                loop = self.dispatch['loop']
                condition = self.value(loop.get('condition'), target, opcode, arrays)
                if loop['type'] == 'AstStatRepeat':
                    # Repeat evaluates its condition on normal completion and
                    # continue alike. A true condition exits the VM loop.
                    if condition is UNKNOWN or truth(condition):
                        condition_exits = True
                    if condition is UNKNOWN or not truth(condition):
                        successors.add(target)
                else:
                    if condition is UNKNOWN or not truth(condition):
                        condition_exits = True
                    if condition is UNKNOWN or truth(condition):
                        successors.add(target)
            else:
                dynamic = True
        if self.pc_escapes:
            # Nested closures can change the cell between explicit assignments.
            successors.clear()
        return {'pc': pc, 'kind': 'GUARDED_AST', 'successors': sorted(successors),
                'unknown_successors': dynamic,
                'possible_exits': [key for key in ('return', 'stop') if outcomes[key]] +
                                  (['loop_condition'] if condition_exits else []),
                'basis': 'captured instruction arrays; dynamic state guards retain both paths',
                'snapshot_limits': 'array reads describe capture-time values; external aliasing and runtime bytecode changes are not proven absent',
                'pc_cell_escapes': self.pc_escapes,
                'mutable_instruction_arrays': sorted(self.array_bindings[location]
                                                      for location in self.mutable_arrays)}

    def export_module(self, outdir, maximum):
        if not 0 <= maximum <= 1023:
            raise ValueError('contextual maximum opcode must be between 0 and 1023')
        prefix = '__lph_contextual'
        while prefix.encode() in self.source:
            prefix += '_'
        renderer = HandlerRenderer(self.source, self.dispatch, prefix + '_ctx', prefix + '_op',
                                   prefix + '_stop', prefix + '_again')
        validate_handler_scope(renderer)
        module = render_handler_module(renderer, maximum, prefix + '_next')
        parse_ast(module, self.ast_tool)
        path = Path(outdir) / 'contextual_handlers.luau'
        path.write_bytes(module)
        return {'module': path.name, 'syntax_valid': True, 'executable_luau': True,
                'standalone': False, 'requires_live_vm_context': True, 'uses_virtual_machine': True,
                'complete_source_recovery': False, 'source_sha256': hashlib.sha256(self.source).hexdigest(),
                'captured_locals': sorted(renderer.external), 'captured_globals': sorted(renderer.globals),
                'dispatch_location': self.dispatch['loop']['location'], 'pc_cell_escapes': self.pc_escapes,
                'mutable_instruction_arrays': sorted(self.array_bindings[location]
                                                      for location in self.mutable_arrays),
                'opcode_mutations_disable_folding': self.opcode_written,
                'instruction_array_policy': 'disable snapshot reads for writes/escapes found in dispatch; external mutations remain outside the snapshot model',
                'protocol': 'step(context,opcode,...): next/stop/again markers or original return values'}
