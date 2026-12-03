#!/usr/bin/env python3
"""AST-instrumented dynamic analysis using the bundled kikikiki runtime."""
import argparse
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import time
import signal

import build_runtime
import parse_envlog
from clean_export import export_clean, pipeline_stages, remove_internal_markers
from runtime_bridge import RuntimeSession, export_protos, merge_fetch, pending_constants

ROOT = Path(__file__).resolve().parent


def behavioral_source(parsed):
    body = remove_internal_markers(parsed['source'])
    return "-- Behavioral reconstruction from observed runtime operations.\n" + parsed['header'] + "\n\n" + body


def mapping_source(source, chunks, manifest, out_dir):
    main = manifest.get('main', {})
    if main.get('makers'):
        return source
    candidates = {}
    for path in chunks:
        raw = path.read_bytes()
        h = 0
        for byte in raw:
            h = (h * 31 + byte) % 2147483648
        key = f'{len(raw)}_{h}'
        info = manifest.get("chunks", {}).get(key)
        if info and info["dispatches"]:
            candidates[key] = (raw, bool(info.get('makers')))
    proved = [raw for raw, maker in candidates.values() if maker]
    if len(proved) > 1:
        return None
    if proved:
        raw = proved[0]
    elif main.get('dispatches'):
        return source
    elif candidates:
        raw = next(iter(candidates.values()))[0]
    else:
        return None
    target = out_dir / 'stage2.original.lua'
    target.write_bytes(raw)
    return target


def fallback_capture(source, out_dir, luau, timeout, bytecode=None):
    """Keep VM state analysis useful when envlog cannot pass a 14.9 check."""
    out_dir.mkdir(exist_ok=True)
    command = [sys.executable, str(ROOT / "src/luraph_deobf.py"), str(source), str(out_dir), '--dump-only']
    environment = dict(os.environ, LUAU=luau)
    if bytecode:
        environment['LURAPH_BYTECODE'] = str(bytecode)
    proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            env=environment, start_new_session=True)
    try:
        output, _ = proc.communicate(timeout=timeout)
        timed_out = False
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        output, _ = proc.communicate()
        timed_out = True
    (out_dir / "pipeline.log").write_bytes(output)
    proto_path = out_dir / "protos.json"
    captured = json.loads(proto_path.read_text()) if not timed_out and proc.returncode == 0 and proto_path.exists() else None
    return captured, {"engine": "instrumented-fake-environment", "exit_code": proc.returncode,
                      "timed_out": timed_out, "protos": len(captured["protos"]) if captured else 0}


def run_runtime(source, out_dir, luau=None, timeout=60, max_stmts=300000,
                time_budget=20, ast_tool=None, live=True, constant_rounds=2,
                 capture_makers='auto', bytecode_path=None, prototype_limit=128,
                 closure_limit=512, trace_limit=20000, clean=False):
    source = Path(source).resolve()
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    bytecode_path = Path(bytecode_path).resolve() if bytecode_path is not None else None
    luau = luau or shutil.which("luau")
    report = {"source": str(source), "mode": "live-repl" if live else "one-shot",
              "status": "not-started", "complete_source_recovery": False,
               "stages": {}, "constant_rounds": [], "warnings": []}
    report['input_scope'] = 'extracted-loader-with-external-buffer' if bytecode_path is not None else 'source-file'
    report['stages']['ssa'] = {'implemented': True, 'generated': False,
                               'scope': 'register analysis over captured instructions and proven CFG edges',
                               'complete_source_recovery': False}
    logs, parsed, manifest, graph, exports = [], None, {}, {}, None
    status_code = 2
    session = None
    started = time.monotonic()
    try:
        if not luau:
            raise RuntimeError("luau CLI not found; install Luau or pass --luau PATH")
        if min(timeout, max_stmts, time_budget) <= 0 or constant_rounds < 0:
            raise ValueError("budgets must be positive and constant rounds nonnegative")
        if capture_makers not in ('auto', 'on', 'off'):
            raise ValueError('capture_makers must be auto, on, or off')
        if prototype_limit < 1 or closure_limit < 0 or trace_limit < 0:
            raise ValueError('prototype limit must be positive; closure and trace limits must be nonnegative')
        chunks = list(out_dir.parent.glob("*.out*.bin"))
        combined = out_dir / "combined.luau"
        for attempt in range(2):
            cfg = ["max_stmts=%d" % int(max_stmts), "time_budget=%s" % min(time_budget, timeout),
                   "heartbeat=2", "serve=%s" % ("true" if live else "false"),
                   'capture_makers=' + capture_makers, 'prototype_limit=%d' % prototype_limit,
                   'closure_limit=%d' % closure_limit, 'trace_limit=%d' % trace_limit]
            manifest = build_runtime.build(source, combined, cfg, ast_tool=ast_tool, chunk_paths=chunks,
                                           bytecode_path=bytecode_path)
            report["stages"]["ast_hooks"] = manifest
            checked = subprocess.run([ast_tool or shutil.which('luau-ast'), str(combined)],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=30)
            if checked.returncode:
                raise ValueError('combined runtime syntax error: ' + checked.stderr.decode('utf-8', 'replace')[:1500])
            remaining = timeout - (time.monotonic() - started)
            if remaining <= 0:
                raise TimeoutError("runtime wall-clock budget exhausted during build")
            if live:
                session = RuntimeSession(luau, combined)
                parsed = session.start(remaining)
            else:
                try:
                    proc = subprocess.run([luau, str(combined)], cwd=out_dir, stdin=subprocess.DEVNULL,
                                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=remaining)
                except subprocess.TimeoutExpired as exc:
                    logs.append((exc.stdout or b"").decode("utf-8", "replace"))
                    raise TimeoutError("one-shot runtime timed out") from exc
                text = proc.stdout.decode("utf-8", "replace")
                logs.append(text)
                parsed = parse_envlog.parse(text)
            if not parsed:
                raise RuntimeError("runtime did not produce an ENVLOG result block")
            graph = parsed["metadata"].get("PROTOS") or {}
            unseen = []
            for key, hex_source in parsed["chunks"]:
                if key in manifest.get("chunks", {}) or not key.replace("_", "").isdigit():
                    continue
                try:
                    raw = bytes.fromhex(hex_source)
                except ValueError:
                    continue
                chunk_dir = out_dir / "chunks"
                chunk_dir.mkdir(exist_ok=True)
                path = chunk_dir / (key + ".lua")
                path.write_bytes(raw)
                unseen.append(path)
            if unseen and not graph.get("protos") and attempt == 0:
                chunks.extend(unseen)
                if session:
                    logs.append(bytes(session.transcript).decode("utf-8", "replace"))
                    session.close()
                    session = None
                continue
            break
        report["status"] = parsed["status"] or "missing runtime status"
        report["stages"]["simulation"] = {"status": parsed["status"], "statements": parsed["statements"],
                                             "terminated": parsed["terminated"]}
        report["warnings"].extend(parsed["protocol_errors"])
        # Keep the initial result even if a later live request times out.
        if parsed["source"]:
            (out_dir / "source.luau").write_text(behavioral_source(parsed))
        if graph:
            (out_dir / "vm_dump.json").write_text(json.dumps(graph, ensure_ascii=False) + "\n")
        dispatches = list(manifest.get("main", {}).get("dispatches", []))
        for chunk in manifest.get("chunks", {}).values():
            dispatches.extend(chunk.get("dispatches", []))
        attempted = set()
        if live and graph:
            for round_no in range(constant_rounds):
                requests = pending_constants(graph, dispatches, attempted)
                if not requests:
                    break
                remaining = timeout - (time.monotonic() - started)
                if remaining <= 0:
                    raise TimeoutError("runtime wall-clock budget exhausted during live decoding")
                result = session.fetch(requests, remaining)
                response = result["metadata"].get("FETCH")
                if not isinstance(response, dict):
                    report["warnings"].extend(result["protocol_errors"] or ["live decode returned no FETCH object"])
                    break
                decoded = merge_fetch(graph, response, requests)
                report["constant_rounds"].append({"round": round_no + 1, "requested": len(requests), "decoded": decoded})
        if graph:
            (out_dir / "vm_dump.json").write_text(json.dumps(graph, ensure_ascii=False) + "\n")
            exports = export_protos(graph, parsed["metadata"].get("LPH_TRACE"), out_dir)
            report["stages"]["vm_capture"] = {
                "protos": len(exports["protos"]), "closures": len(exports['closures']),
                "capture_summary": exports['capture_summary'],
                "maker_protos": sum(info['kind'] == 'maker' for info in exports['proto_metadata'].values()),
                "identity_graph": "closure_graph.json"}
            if exports['capture_summary'].get('capture_truncated'):
                report['warnings'].append('VM capture reached its prototype/closure budget; retained records are partial')
        trace = parsed["metadata"].get("LPH_TRACE")
        if trace:
            (out_dir / "vm_trace.json").write_text(json.dumps(trace) + "\n")
        if parsed["source"]:
            (out_dir / "source.luau").write_text(behavioral_source(parsed))
            report["stages"]["behavioral_source"] = {"path": "source.luau", "naming": "runtime semantic hints"}
            syntax = subprocess.run([ast_tool or shutil.which('luau-ast'), str(out_dir / 'source.luau')],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=10)
            report["stages"]["behavioral_source"]["syntax_valid"] = syntax.returncode == 0
            if syntax.returncode:
                report['warnings'].append('Reconstructed Luau has syntax errors: ' + syntax.stderr.decode('utf-8', 'replace')[:1500])
        if parsed["strings"]:
            (out_dir / "strings.txt").write_text("\n".join(parsed["strings"]) + "\n")
        status_code = 0 if parsed["status"] == "finished" and parsed["terminated"] and not report["warnings"] else 3
        # The recovered VM arrays feed the actual 14.9 lifter. Compression
        # wrappers use their extracted, original stage-2 source as the mapping.
        lift_source = mapping_source(source, chunks, manifest, out_dir)
        dump_dir = out_dir
        remaining = timeout - (time.monotonic() - started)
        if (not exports or not exports["protos"]) and lift_source and remaining > 1:
            dump_dir = out_dir / "fallback-vm"
            bytecode = bytecode_path
            if bytecode is None and lift_source != source:
                candidates = []
                for path in chunks:
                    if path.suffix != '.bin':
                        continue
                    raw = path.read_bytes()
                    h = 0
                    for byte in raw:
                        h = (h * 31 + byte) % 2147483648
                    if f'{len(raw)}_{h}' not in manifest.get('chunks', {}):
                        candidates.append(path)
                if len(candidates) == 1:
                    bytecode = candidates[0]
            exports, capture_report = fallback_capture(lift_source, dump_dir, luau, min(20, remaining), bytecode=bytecode)
            capture_report['external_bytecode'] = str(bytecode) if bytecode else None
            report["stages"]["fallback_capture"] = capture_report
        if exports and exports["protos"]:
            if lift_source:
                lifted = out_dir / "lifted"
                lift_command = [sys.executable, str(ROOT / "src/lift.py"), str(lift_source), str(dump_dir), str(lifted)]
                if ast_tool:
                    lift_command.extend(['--luau-ast', str(ast_tool)])
                result = subprocess.run(lift_command,
                                        capture_output=True, text=True, timeout=max(1, timeout - (time.monotonic() - started)))
                (out_dir / "lift.log").write_text(result.stdout + result.stderr)
                if result.returncode == 0:
                    info = json.loads((lifted / "lift_report.json").read_text())
                    report["stages"]["vm_lift"] = {"unresolved": info["unresolved"], "report": "lifted/lift_report.json"}
                    report["stages"]["cfg"] = {"path": "lifted/cfg_pN.json", "policy": "unknown handlers are explicit control-flow barriers"}
                    report['stages']['contextual_handlers'] = info.get('contextual', {'generated': False})
                    report['stages']['guarded_control_flow'] = {
                        'scope': 'captured instruction-array snapshot; dynamic state guards retain both paths',
                        'recovered_instructions': sum(proto.get('contextual_flow_recovered', 0) for proto in info['protos'].values()),
                        'complete_source_recovery': False}
                    summaries = [proto['ssa'] for proto in info['protos'].values()]
                    report['stages']['ssa'].update(
                        generated=bool(summaries), path='lifted/ssa_pN.json',
                        verified=info['ssa_verified'], protos=len(summaries),
                        instructions=sum(item['instructions'] for item in summaries),
                        phis=sum(item['phis'] for item in summaries),
                        opaque_instructions=sum(item['opaque_instructions'] for item in summaries),
                        stack_barriers=sum(item['stack_barriers'] for item in summaries),
                        control_flow_complete=bool(summaries) and all(item['control_flow_complete'] for item in summaries),
                        register_effects_complete=bool(summaries) and all(item['register_effects_complete'] for item in summaries))
                else:
                    report["warnings"].append("VM lifting failed; inspect lift.log")
                    status_code = 2
    except (TimeoutError, subprocess.TimeoutExpired) as exc:
        report["status"] = "timeout"
        report["warnings"].append(str(exc))
        status_code = 124
    except (OSError, RuntimeError, ValueError) as exc:
        report["status"] = "error"
        report["warnings"].append(str(exc))
        status_code = 2
    finally:
        if session:
            logs.append(bytes(session.transcript).decode("utf-8", "replace"))
            session.close()
        (out_dir / "run.log").write_text("\n".join(logs))
        report["exit_code"] = status_code
        if clean:
            report['stages']['clean_source'] = export_clean(parsed, out_dir, ast_tool)
            if not report['stages']['clean_source']['generated']:
                report['warnings'].append('Clean Luau export unavailable; inspect clean_report.json')
                if status_code == 0:
                    status_code = 2
                    report['exit_code'] = status_code
        report['pipeline'] = pipeline_stages(report)
        report["elapsed_seconds"] = round(time.monotonic() - started, 3)
        (out_dir / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print("[runtime] %s; report: %s" % (report["status"], out_dir / "report.json"))
    return status_code


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("outdir")
    parser.add_argument("timeout", type=int, nargs="?", default=60)
    parser.add_argument("--luau")
    parser.add_argument("--luau-ast")
    parser.add_argument("--one-shot", action="store_true")
    parser.add_argument("--constant-rounds", type=int, default=2)
    parser.add_argument('--capture-makers', choices=('auto', 'on', 'off'), default='auto')
    parser.add_argument('--bytecode', help='bind an extracted compression-loader buffer and call its returned entrypoint')
    parser.add_argument('--max-protos', type=int, default=128)
    parser.add_argument('--max-closures', type=int, default=512)
    parser.add_argument('--trace-limit', type=int, default=20000)
    parser.add_argument('--clean', action='store_true', help='export parser-checked observed Luau and provenance')
    args = parser.parse_args()
    sys.exit(run_runtime(args.source, args.outdir, args.luau, args.timeout,
                         ast_tool=args.luau_ast, live=not args.one_shot, constant_rounds=args.constant_rounds,
                         capture_makers=args.capture_makers, bytecode_path=args.bytecode,
                         prototype_limit=args.max_protos, closure_limit=args.max_closures,
                         trace_limit=args.trace_limit, clean=args.clean))
