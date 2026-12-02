#!/usr/bin/env python3
"""
Per-file role detection for the Luraph 14.9 deobfuscator.

From the obfuscated file's dispatch region, detects which local variables play
which role in the VM:

  opc        - the shuffled opcode variable
  oparr      - the opcode array
  pc         - the program counter variable
  reg_stack  - the register stack (written most via operand arrays)
  operands   - the per-instruction operand arrays (used as register indices)
  constants  - the per-instruction constant arrays (used as literal values)
  env        - the environment scalar (source of GETGLOBAL)
"""
import re
from collections import Counter
from parse_dispatch import tokenize

def detect_roles(data, dispatch_body=None):
    m = re.search(
        r'(?:while\s+true\s+do|repeat)(?:[^;{]{0,120}?;)??\s*local\s+(\w+)\s*=\(?\s*(\w+)\s*\[\s*(\w+)\s*\]\s*\)?\s*;',
        data)
    if not m:
        return None
    opc, arr, pc = m.group(1), m.group(2), m.group(3)
    start = m.end()
    inc = re.search(re.escape(pc) + r'\s*(?:\+=|=\s*' + re.escape(pc) + r'\s*\+)', data[start:])
    disp = dispatch_body if dispatch_body is not None else data[start:start + (inc.start() if inc else 100000)]
    # Work on tokens: deleting whitespace can turn `else G[pc]` into the fake
    # array `elseG`, and scanning strings can invent roles from string data.
    tokens = tokenize(disp)
    values = [value for _, value in tokens]
    while True:
        simplified = []
        i = 0
        while i < len(values):
            if i + 2 < len(values) and values[i] == '(' and values[i + 2] == ')' and isinstance(values[i + 1], str) and re.fullmatch(r'[A-Za-z_]\w*', values[i + 1]):
                simplified.append(values[i + 1])
                i += 3
            else:
                simplified.append(values[i])
                i += 1
        if values == simplified:
            break
        values = simplified
    ids = sorted({values[i] for i in range(len(values) - 3)
                  if isinstance(values[i], str) and re.fullmatch(r'[A-Za-z_]\w*', values[i])
                  and values[i + 1:i + 4] == ['[', pc, ']']} - {arr})
    non_pc = {value for kind, value in tokens if kind == 'id'} - set(ids) - {arr, pc}

    # reg stack: non-pc id used most as ID[<expr containing [pc]>]
    regstack_use = Counter()
    for i in range(len(values) - 6):
        if values[i] in non_pc and values[i + 1] == '[' and values[i + 2] in ids and values[i + 3:i + 7] == ['[', pc, ']', ']']:
            regstack_use[values[i]] += 1
    reg_stack = min(regstack_use, key=lambda name: (-regstack_use[name], name)) if regstack_use else None

    operands, constants = [], []
    if reg_stack:
        for i in ids:
            n = any(values[j:j + 4] == [reg_stack, '[', i, '['] for j in range(len(values) - 3))
            (operands if n else constants).append(i)
    else:
        constants = list(ids)

    # A global lookup uses a CONSTANT key. A scratch local or upvalue table
    # indexed by an operand must not be mistaken for the environment. Sorting
    # also makes role detection independent of Python's randomized set order.
    env = None
    if reg_stack and operands and constants:
        counts = {}
        for i in range(len(values) - 14):
            if values[i:i + 2] != [reg_stack, '['] or values[i + 2] not in operands or values[i + 3:i + 8] != ['[', pc, ']', ']', '=']:
                continue
            j = i + 8
            while j < len(values) and values[j] == '(':
                j += 1
            if j + 6 >= len(values):
                continue
            cand = values[j]
            if cand in non_pc - {reg_stack} and values[j + 1] == '[' and values[j + 2] in constants and values[j + 3:j + 7] == ['[', pc, ']', ']']:
                counts[cand] = counts.get(cand, 0) + 1
        if counts:
            env = min(counts, key=lambda cand: (-counts[cand], cand))

    return {'opc': opc, 'oparr': arr, 'pc': pc, 'reg_stack': reg_stack,
            'operands': operands, 'constants': constants, 'env': env}


def abstract(txt, roles):
    """Abstract per-file identifiers to canonical tokens:
    reg_stack -> STK, operands -> OPR, constants -> CST, env -> ENV."""
    t = re.sub(r'\s+', '', txt).replace('(', '').replace(')', '')
    pc = roles['pc']
    # 1. constants FIRST (their names may collide with canonical tokens)
    for k in roles['constants']:
        t = re.sub(r'\b' + re.escape(k) + r'\b(?=\[)', 'CST', t)
    # 2. reg stack
    if roles['reg_stack']:
        t = re.sub(r'\b' + re.escape(roles['reg_stack']) + r'\b(?=\[)', 'STK', t)
    # 3. operands
    for op in roles['operands']:
        t = re.sub(r'\b' + re.escape(op) + r'\b(?=\[)', 'OPR', t)
    # 4. env
    if roles.get('env'):
        t = re.sub(r'\b' + re.escape(roles['env']) + r'\b(?=\[)', 'ENV', t)
    # 5. strip pc indexing LAST
    t = t.replace(f'[{pc}]', '')
    # any remaining identifiers -> R (generic scalars/tables)
    others = sorted(set(re.findall(r'\b([A-Za-z_]\w*)\b', t))
                    - {'STK', 'OPR', 'CST', 'ENV'})
    for i, name in enumerate(others):
        t = re.sub(r'\b' + re.escape(name) + r'\b', f'R{i}', t)
    return t
