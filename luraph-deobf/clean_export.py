"""Export parser-checked observed Luau, with explicit recovery provenance."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

from source_scan import tokens


def remove_internal_markers(source):
    """Remove ENVLOG marker comments without changing multiline literals."""
    literals = [(start, end) for kind, _, start, end in tokens(source)
                if kind in ('string', 'longstring')]
    markers = list(re.finditer(r'(?m)^[ \t]*--@\d+[^\n]*(?:\n|$)', source))
    parts, cursor, index = [], 0, 0
    for marker in markers:
        while index < len(literals) and literals[index][1] <= marker.start():
            index += 1
        if index < len(literals) and literals[index][0] < marker.end():
            continue
        parts.extend((source[cursor:marker.start()], ''))
        cursor = marker.end()
    parts.append(source[cursor:])
    return ''.join(parts)


def export_clean(parsed, out_dir, ast_tool=None):
    """A clean artifact describes observed operations, never full recovery."""
    out_dir = Path(out_dir)
    target = out_dir / 'clean.luau'
    report = {'generated': False, 'scope': 'observed-runtime-operations',
              'complete_source_recovery': False, 'syntax_valid': False,
              'naming': 'runtime semantic hints',
              'limitations': ['unobserved branches and callbacks are not recovered',
                              'simulation can stop before script completion']}
    # An earlier successful artifact must not survive a failed rerun.
    target.unlink(missing_ok=True)
    if not parsed or not parsed.get('source', '').strip():
        report['reason'] = 'current execution produced no observed source'
    else:
        report['execution_status'] = parsed.get('status')
        report['execution_completed'] = bool(parsed.get('terminated') and parsed.get('status') == 'finished')
        try:
            body = remove_internal_markers(parsed['source'])
            source = ('-- Luau reconstructed from observed runtime operations.\n'
                      '-- Unobserved code is not recovered.\n' + body)
            candidate = out_dir / 'clean.candidate.luau'
            candidate.write_text(source, encoding='utf-8')
            parser = ast_tool or shutil.which('luau-ast')
            if not parser:
                raise RuntimeError('luau-ast not found; clean source was not certified')
            checked = subprocess.run([parser, str(candidate)], stdout=subprocess.DEVNULL,
                                     stderr=subprocess.PIPE, timeout=15)
            if checked.returncode:
                raise ValueError('Luau syntax check failed: ' + checked.stderr.decode('utf-8', 'replace')[:1500])
            candidate.replace(target)
            report.update(generated=True, syntax_valid=True, path=target.name,
                          sha256=hashlib.sha256(target.read_bytes()).hexdigest())
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
            report['reason'] = str(exc)
    (out_dir / 'clean_report.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


def pipeline_stages(report):
    """Summarize each requested stage, preserving missing/error states."""
    stages = report['stages']
    return [
        {'stage': 'ast_hooking', 'generated': bool(stages.get('ast_hooks'))},
        {'stage': 'sandboxed_simulation', 'generated': 'simulation' in stages,
         'isolation': 'Luau CLI with simulated Roblox APIs; no OS sandbox',
         'result': stages.get('simulation')},
        {'stage': 'live_repl_decryption', 'enabled': report['mode'] == 'live-repl',
         'rounds': report['constant_rounds']},
        {'stage': 'cfg_ssa_lifting', 'generated': stages.get('ssa', {}).get('generated', False),
         'verified': stages.get('ssa', {}).get('verified', False)},
        {'stage': 'polish_naming', 'generated': 'behavioral_source' in stages,
         'naming': 'runtime semantic hints'},
        {'stage': 'clean_luau_source', **stages.get('clean_source', {'generated': False})},
    ]
