#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Publish a runtime run into a sample directory.

Usage: python3 publish_outputs.py <run_output.txt> <out_dir>

Writes:
  runtime_source.luau   the reconstructed readable Luau (stage 5 output)
  runtime_run.txt       header (status / statements / URLs / remotes) + source
  runtime_strings.txt   the collected string constants (if any)
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parse_envlog


def clean(source):
    """Strip the runtime's statement markers (`--@N`) and the blank lines
    they leave behind, so the result is plain Luau."""
    out = []
    for line in source.split('\n'):
        if re.fullmatch(r'--@\d+ *', line):
            continue
        out.append(line)
    text = '\n'.join(out)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.lstrip('\n')


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    text = open(sys.argv[1], encoding='utf-8', errors='replace').read()
    parsed = parse_envlog.parse(text)
    if parsed is None:
        sys.exit('no ENVLOG block found')
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'runtime_source.luau'), 'w', encoding='utf-8') as f:
        f.write(clean(parsed['source']))
    with open(os.path.join(out, 'runtime_run.txt'), 'w', encoding='utf-8') as f:
        f.write(parsed['header'])
        f.write('\n\n')
        f.write(parsed['source'])
    if parsed['strings']:
        with open(os.path.join(out, 'runtime_strings.txt'), 'w', encoding='utf-8') as f:
            f.write('\n'.join(parsed['strings']) + '\n')
    n = parsed['source'].count('\n')
    print(f"{out}: {n} lines, {len(parsed['strings'])} strings")


if __name__ == '__main__':
    main()
