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
from runtime_bridge import RuntimeSession, export_protos, merge_fetch, pending_constants

ROOT = Path(__file__).resolve().parent


def behavioral_source(parsed):
    body = re.sub(r'(?m)^[ \t]*--@\d+[^\n]*\n', '', parsed['source'])
    return "-- Behavioral reconstruction from observed runtime operations.\n" + parsed['header'] + "\n\n" + body


def mapping_source(source, chunks, manifest, out_dir):
    if manifest.get("main", {}).get("dispatches"):
        return source
    for path in chunks:
        raw = path.read_bytes()
        h = 0
        for byte in raw:
            h = (h * 31 + byte) % 2147483648
        info = manifest.get("chunks", {}).get(f"{len(raw)}_{h}")
        if info and info["dispatches"]:
            target = out_dir / "stage2.original.lua"
            target.write_bytes(raw)
            return target
    return None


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
                time_budget=20, ast_tool=None, live=True, constant_rounds=2):
    source = Path(source).resolve()
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    luau = luau or shutil.which("luau")
    report = {"source": str(source), "mode": "live-repl" if live else "one-shot",
              "status": "not-started", "complete_source_recovery": False,
              "stages": {}, "constant_rounds": [], "warnings": []}
    logs, parsed, manifest, graph, exports = [], None, {}, {}, None
    status_code = 2
    session = None
    started = time.monotonic()
    try:
        if not luau:
            raise RuntimeError("luau CLI not found; install Luau or pass --luau PATH")
        if min(timeout, max_stmts, time_budget) <= 0 or constant_rounds < 0:
            raise ValueError("budgets must be positive and constant rounds nonnegative")
        chunks = list(out_dir.parent.glob("*.out*.bin"))
        combined = out_dir / "combined.luau"
        for attempt in range(2):
            cfg = ["max_stmts=%d" % int(max_stmts), "time_budget=%s" % min(time_budget, timeout),
                   "heartbeat=2", "serve=%s" % ("true" if live else "false")]
            manifest = build_runtime.build(source, combined, cfg, ast_tool=ast_tool, chunk_paths=chunks)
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
            report["stages"]["vm_capture"] = {"protos": len(exports["protos"])}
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
            bytecode = None
            if lift_source != source:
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
                result = subprocess.run([sys.executable, str(ROOT / "src/lift.py"), str(lift_source), str(dump_dir), str(lifted)],
                                        capture_output=True, text=True, timeout=max(1, timeout - (time.monotonic() - started)))
                (out_dir / "lift.log").write_text(result.stdout + result.stderr)
                if result.returncode == 0:
                    info = json.loads((lifted / "lift_report.json").read_text())
                    report["stages"]["vm_lift"] = {"unresolved": info["unresolved"], "report": "lifted/lift_report.json"}
                    report["stages"]["cfg"] = {"path": "lifted/cfg_pN.json", "policy": "unknown handlers are explicit control-flow barriers"}
                else:
                    report["warnings"].append("VM lifting failed; inspect lift.log")
        report["stages"]["ssa"] = {"implemented": False, "reason": "full register/closure semantics are still incomplete"}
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
    args = parser.parse_args()
    sys.exit(run_runtime(args.source, args.outdir, args.luau, args.timeout,
                         ast_tool=args.luau_ast, live=not args.one_shot, constant_rounds=args.constant_rounds))
