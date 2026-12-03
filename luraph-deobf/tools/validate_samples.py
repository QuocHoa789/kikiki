#!/usr/bin/env python3
"""Check a collected corpus by hash, static extraction and optional native parse.

No protected script executes. Runtime verification is a separate operation.
"""
import argparse
import contextlib
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
# The legacy VM driver in src/ has the same module name. Load the static
# pipeline by filename so prior imports cannot select the wrong implementation.
_spec = importlib.util.spec_from_file_location('_luraph_static_pipeline', ROOT / 'luraph_deobf.py')
_static = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_static)
analyze = _static.analyze


def validate(corpus, output, native=False, resume=False):
    corpus, output = Path(corpus).resolve(), Path(output).resolve()
    manifest = json.loads((corpus / 'manifest.json').read_text())
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    with (output / 'analysis.log').open('a' if resume else 'w') as log, contextlib.redirect_stdout(log):
        for item in manifest['samples']:
            source = corpus / item['sample']
            row = {'repository': item['repository'], 'original_path': item['original_path'],
                   'sha256': item['sha256'], 'static_ok': False}
            rows.append(row)
            try:
                if hashlib.sha256(source.read_bytes()).hexdigest() != item['sha256']:
                    raise ValueError('sample SHA-256 mismatch')
                outdir = output / item['sha256']
                static_path = outdir / 'static_report.json'
                result = None
                if resume and static_path.exists():
                    try:
                        cached = json.loads(static_path.read_text())
                        required = [cached.get('native_source'), cached.get('native_bytecode')]
                        required.extend(payload.get('output') for payload in cached.get('payloads', []))
                        if (cached.get('source') == str(source) and cached.get('status') == 'ok'
                                and all(Path(path).is_file() for path in required if path)):
                            result = cached
                            row['static_reused'] = True
                    except (OSError, ValueError):
                        pass
                if result is None:
                    result = analyze(source, outdir)
                row.update(static_ok=result['status'] == 'ok', static_report=str(outdir / 'static_report.json'))
                if not row['static_ok']:
                    raise ValueError('static extraction incomplete')
                if native:
                    from src.native_export import export_native
                    native_dir = outdir / 'native'
                    exported = None
                    native_report = native_dir / 'native_report.json'
                    if resume and native_report.exists():
                        try:
                            cached = json.loads(native_report.read_text())
                            source_hash = hashlib.sha256(Path(result['native_source']).read_bytes()).hexdigest()
                            bytecode = result.get('native_bytecode')
                            bytecode_hash = hashlib.sha256(Path(bytecode).read_bytes()).hexdigest() if bytecode else None
                            if (cached.get('source_sha256') == source_hash
                                    and cached.get('bytecode_sha256') == bytecode_hash
                                    and (native_dir / cached['loader']).is_file()
                                    and (native_dir / cached['module']).is_file()):
                                exported = cached
                                row['native_reused'] = True
                        except (OSError, ValueError, KeyError):
                            pass
                    if exported is None:
                        exported = export_native(result['native_source'], native_dir,
                                                 bytecode_path=result.get('native_bytecode'))
                    compiler = shutil.which('luau-compile')
                    if not compiler:
                        raise RuntimeError('luau-compile not found')
                    checked = subprocess.run([compiler, '--null', str(native_dir / exported['loader'])],
                                             capture_output=True, timeout=30)
                    row['native_compile_ok'] = checked.returncode == 0
                    if checked.returncode:
                        raise ValueError(checked.stderr.decode('utf-8', 'replace')[:1500])
            except Exception as exc:
                row['error'] = str(exc)
            # Keep an atomic checkpoint even when a later sample is interrupted.
            progress = output / 'progress.json.tmp'
            progress.write_text(json.dumps(rows, indent=2) + '\n')
            progress.replace(output / 'progress.json')
    report = {'samples': len(rows), 'static_ok': sum(row['static_ok'] for row in rows),
              'native_requested': native,
              'native_compile_ok': sum(row.get('native_compile_ok', False) for row in rows),
              'execution_performed': False, 'complete_source_recovery': False, 'results': rows}
    (output / 'summary.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('corpus')
    parser.add_argument('output')
    parser.add_argument('--native', action='store_true')
    parser.add_argument('--resume', action='store_true', help='reuse matching extraction/export artifacts after interruption')
    args = parser.parse_args()
    report = validate(args.corpus, args.output, args.native, args.resume)
    print(json.dumps({key: value for key, value in report.items() if key != 'results'}, indent=2))
    return int(any('error' in row for row in report['results']))


if __name__ == '__main__':
    sys.exit(main())
