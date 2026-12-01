#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Parse the output of the luraphruntime (envlog.luau) run.

Extracts from a combined-runtime `luau` run:
  * run status + statement count (header lines)
  * the reconstructed readable Luau source (stage 5 output: clean source)
  * the opcode trace ring (\0TR entries, if inline tracing was enabled)
  * collected string constants (\0ENVLOG-STRINGS section, if dump_strings=1)

Usage: python3 parse_envlog.py <run_output.txt> [-o out_dir]
Writes out_dir/source.luau, out_dir/strings.txt, out_dir/trace.txt (when present)
and prints a summary.
"""

import sys
import os
import re
import json


def parse_blocks(text):
    """Read independent one-shot/REPL blocks without mixing protocol and code."""
    blocks = []
    cursor = 0
    while True:
        begin = text.find('\0ENVLOG-BEGIN', cursor)
        if begin < 0:
            return blocks
        start = begin + len('\0ENVLOG-BEGIN')
        end = text.find('\0ENVLOG-END', start)
        block = text[start:end if end >= 0 else None]
        parsed = {'header': '', 'source': '', 'tr': [], 'chunks': [],
                  'strings': [], 'metadata': {}, 'terminated': end >= 0,
                  'status': None, 'statements': None, 'protocol_errors': []}
        header, body = [], []
        phase = 'header'
        lines = block.lstrip('\r\n').split('\n')
        i = 0
        while i < len(lines):
            line = lines[i].rstrip('\r')
            if line == '\0ENVLOG-STRINGS':
                phase = 'strings'
            elif line.startswith('\0'):
                kind, _, rest = line[1:].partition(' ')
                if kind == 'TR':
                    parsed['tr'].append(rest)
                elif kind == 'CHUNK':
                    parsed['chunks'].append((rest, lines[i + 1].strip() if i + 1 < len(lines) else ''))
                    i += 1
                elif kind in ('PROTOS', 'FETCH', 'LPH_TRACE'):
                    try:
                        parsed['metadata'][kind] = json.loads(rest)
                    except (ValueError, TypeError):
                        parsed['protocol_errors'].append(kind + ': ' + rest[:1000])
                else:
                    parsed['metadata'].setdefault(kind, []).append(rest)
            elif phase == 'strings':
                if line.strip():
                    parsed['strings'].append(line)
            elif phase == 'header':
                if line.startswith('--'):
                    header.append(line)
                elif header or line.strip():
                    phase = 'body'
                    if line.strip():
                        body.append(line)
            else:
                body.append(line)
            i += 1
        parsed['header'] = '\n'.join(header)
        parsed['source'] = '\n'.join(body).strip('\n')
        if parsed['source']:
            parsed['source'] += '\n'
        status = re.search(r'^-- run status: (.+)$', parsed['header'], re.M)
        count = re.search(r'^-- (\d+) statements recorded', parsed['header'], re.M)
        parsed['status'] = status[1] if status else None
        parsed['statements'] = int(count[1]) if count else None
        blocks.append(parsed)
        if end < 0:
            return blocks
        cursor = end + len('\0ENVLOG-END')


def parse(text):
    blocks = parse_blocks(text)
    return blocks[0] if blocks else None


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    flags = [a for a in sys.argv[1:] if a.startswith('-')]
    if not args:
        sys.exit(__doc__)
    text = open(args[0], encoding='utf-8', errors='replace').read()
    parsed = parse(text)
    if parsed is None:
        print('no \0ENVLOG-BEGIN block found — runtime did not produce output')
        sys.exit(1)

    out_dir = args[1] if len(args) > 1 else 'envlog-out'
    os.makedirs(out_dir, exist_ok=True)
    src_path = os.path.join(out_dir, 'source.luau')
    with open(src_path, 'w', encoding='utf-8') as f:
        f.write(parsed['source'])
    print(parsed['header'])
    n_lines = parsed['source'].count('\n')
    print(f"reconstructed source: {src_path} ({n_lines} lines)")
    if parsed['strings']:
        sp = os.path.join(out_dir, 'strings.txt')
        with open(sp, 'w', encoding='utf-8') as f:
            f.write('\n'.join(parsed['strings']) + '\n')
        print(f"strings: {sp} ({len(parsed['strings'])})")
    if parsed['tr']:
        tp = os.path.join(out_dir, 'trace.txt')
        with open(tp, 'w', encoding='utf-8') as f:
            f.write('\n'.join(parsed['tr']) + '\n')
        print(f"opcode trace: {tp} ({len(parsed['tr'])} entries)")
    if parsed['chunks']:
        cp = os.path.join(out_dir, 'chunks.txt')
        with open(cp, 'w', encoding='utf-8') as f:
            for k, h in parsed['chunks']:
                f.write(f"== {k}\n{h}\n")
        print(f"chunks: {cp} ({len(parsed['chunks'])})")


if __name__ == '__main__':
    main()
