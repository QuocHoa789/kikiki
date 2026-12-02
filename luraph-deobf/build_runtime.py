#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build a combined runtime script from the luraphruntime modules.

Assembles the 4-file dynamic deobfuscation runtime (envlog.luau + datatypes.luau
+ unicode_data.luau) around a protected Luraph script so `luau combined.luau`
executes the payload against a fake Roblox environment and prints the
reconstructed readable Luau source between \0ENVLOG-BEGIN / \0ENVLOG-END.

Usage:
  python3 build_runtime.py <protected.lua> <combined_out.luau> [key=val ...]

Options (key=val, forwarded to __CONFIG):
  serve=1        run the REPL serve loop instead of one-shot
  inline_probe=1 dump last N opcodes after an error (needs __OPDUMP support)
  dump_strings=1 also print every collected string constant
  prelude=CODE   Lua code that runs untraced before the script
  max_stmts=N    statement budget (default 250000)
   time_budget=N  seconds (default 30)
   capture_makers=auto  capture proved closure/proto identities; on requires a maker

Note: envlog.luau expects globals __SOURCE (protected script), __CONFIG,
__ROBLOX (datatypes/enums/classes) and __UNICODE (decomp/ccc/comp tables);
this builder provides all of them.
"""

import re
import hashlib
import sys
import os
import json
from pathlib import Path

from runtime_hooks import instrument

HERE = os.path.dirname(os.path.abspath(__file__))
RUNTIME = os.path.join(HERE, 'runtime')


def lua_str(s):
    """Encode a Python string as a Lua long-bracket string."""
    # pick a bracket level that does not appear in the source
    for lvl in range(0, 6):
        eq = '=' * lvl
        if f"]{eq}]" not in s:
            # Lua discards the first newline of a long string. Supply that
            # newline ourselves so a leading newline in s is preserved.
            return f"[{eq}[\n{s}]{eq}]"
    raise ValueError("cannot find a safe long-bracket level")


def lua_bytes(raw):
    """Embed source bytes without UTF-8 replacement or newline normalization."""
    try:
        if b'\r' in raw:
            raise ValueError('long strings normalize carriage returns')
        return lua_str(raw.decode('utf-8'))
    except (UnicodeDecodeError, ValueError):
        return '"' + ''.join('\\%03d' % byte for byte in raw) + '"'


def build(protected_path, out_path, cfg_pairs, ast_tool=None, chunk_paths=(), bytecode_path=None):
    raw = Path(protected_path).read_bytes()
    envlog = Path(RUNTIME, 'envlog.luau').read_text(encoding='utf-8')
    datatypes = Path(RUNTIME, 'datatypes.luau').read_text(encoding='utf-8')
    unicode_data = Path(RUNTIME, 'unicode_data.luau').read_text(encoding='utf-8')

    cfg = {}
    for pair in cfg_pairs:
        if '=' not in pair:
            sys.exit(f"bad option (want key=val): {pair}")
        k, v = pair.split('=', 1)
        if not re.fullmatch(r'[A-Za-z_]\w*', k):
            raise ValueError(f'invalid config key: {k}')
        cfg[k] = v

    maker_option = cfg.get('capture_makers', 'auto')
    if maker_option not in ('auto', 'on', 'off', 'true', 'false', '1', '0'):
        raise ValueError('capture_makers must be auto, on, or off')
    capture_makers = 'auto' if maker_option == 'auto' else maker_option in ('on', 'true', '1')
    hook_mode = 'auto' if capture_makers else False
    patched, hooks = instrument(raw, ast_tool=ast_tool, capture_makers=hook_mode)
    src = patched
    external = None
    if bytecode_path is not None:
        data = Path(bytecode_path).read_bytes()
        literal = '"' + ''.join('\\%03d' % byte for byte in data) + '"'
        # Match the compression wrapper's F(buffer)(...) entry protocol without
        # re-running its already decoded arithmetic compression loop.
        src = b'return (function(...)\n' + src + ('\nend)(buffer.fromstring(' + literal + '))(...)\n').encode()
        external = {'source': str(Path(bytecode_path).resolve()), 'bytes': len(data),
                    'sha256': hashlib.sha256(data).hexdigest()}

    cfg.setdefault('spin', '8')
    cfg.setdefault('devirt', 'true')
    cfg.setdefault('dump_strings', 'true')
    adapter = Path(RUNTIME, 'capture14.luau').read_text()
    cfg['plugin_rt'] = adapter

    chunks, chunk_hooks = [], {}
    for chunk_path in chunk_paths:
        chunk = Path(chunk_path).read_bytes()
        try:
            patched_chunk, chunk_info = instrument(chunk, ast_tool=ast_tool, capture_makers=hook_mode)
        except ValueError:
            continue  # bytecode/data blobs are not source chunks
        h = 0
        for byte in chunk:
            h = (h * 31 + byte) % 2147483648
        key = f'{len(chunk)}_{h}'
        chunks.append(f'[{json.dumps(key)}] = {lua_bytes(patched_chunk)}')
        chunk_hooks[key] = chunk_info

    # One proven source chunk can use maker hooks while the wrapper/bootstrap
    # or other chunks retain their independent dispatch-only fallback.
    cfg['capture_makers'] = 'true' if hooks.get('makers') or any(
        info.get('makers') for info in chunk_hooks.values()) else 'false'
    if capture_makers is True and cfg['capture_makers'] != 'true':
        raise ValueError('closure-maker capture was required but no provable maker was found: '
                         + hooks.get('maker_capture', {}).get('reason', 'no source chunk with a proven maker'))

    # Roblox API data (classes/enums for GetService validation + proxies):
    # generated once; embed directly so the runtime works offline
    roblox_data = Path(RUNTIME, 'roblox_api_data.luau').read_text(encoding='utf-8')
    cfg_fields = []
    for k, v in cfg.items():
        if v in ('true', 'false') or (k in {'serve', 'devirt', 'dump_strings', 'native', 'fold', 'inline_probe'} and v in ('1', '0')):
            vv = 'true' if v in ('1', 'true') else 'false'
        elif re.fullmatch(r"-?\d+(\.\d+)?", v):
            vv = v  # numeric option: keep as a number
        else:
            vv = lua_str(v)
        cfg_fields.append(f"{k} = {vv}")

    prelude = f"""--!nocheck
-- generated by build_runtime.py from {os.path.basename(protected_path)}
__SOURCE = {lua_bytes(src)}
__CONFIG = {{ {', '.join(cfg_fields)} }}
__CHUNKS = {{ {', '.join(chunks)} }}
__ROBLOX = (function()
    -- datatypes.luau needs the native vector library
    local ok, dt = pcall(function() return (function()
{datatypes}
    end)() end)
    -- Roblox API data (enums/classes): from gen_roblox_data.py
    local ok2, api = pcall(function() return (function()
{roblox_data}
    end)() end)
    if ok2 then
        return {{ datatypes = ok and dt or nil,
                  enums = api.enums, classes = api.classes }}
    end
    return {{ enums = "", classes = "" }}
end)()
__UNICODE = (function()
    local ok, u = pcall(function() return (function()
{unicode_data}
    end)() end)
    if ok then return u end
    return {{ decomp = "", ccc = "", comp = "" }}
end)()

-- ===== envlog runtime (dynamic deobfuscation) =====
{envlog}
"""
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(prelude)
    manifest = {'source': str(protected_path), 'main': hooks, 'chunks': chunk_hooks,
                'maker_capture': {'mode': 'auto' if capture_makers == 'auto' else 'on' if capture_makers else 'off',
                                  'enabled_sources': int(bool(hooks.get('makers'))) + sum(
                                      bool(info.get('makers')) for info in chunk_hooks.values())}}
    if external is not None:
        manifest['external_bytecode'] = external
    Path(out_path).with_suffix('.hooks.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(f"combined written: {out_path} ({len(prelude)}B)")
    return manifest


if __name__ == '__main__':
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    build(sys.argv[1], sys.argv[2], sys.argv[3:])
