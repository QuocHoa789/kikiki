"""Live Luau REPL transport and lossless envlog VM dump conversion."""
import json
import os
from pathlib import Path
import selectors
import subprocess
import time

import parse_envlog


class RuntimeSession:
    def __init__(self, luau, combined):
        self.combined = Path(combined).resolve()
        self.proc = subprocess.Popen([luau], cwd=self.combined.parent,
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT)
        self.selector = selectors.DefaultSelector()
        self.selector.register(self.proc.stdout, selectors.EVENT_READ)
        self.pending = b""
        self.transcript = bytearray()

    def request(self, code, timeout):
        self.proc.stdin.write((code + "\n").encode())
        self.proc.stdin.flush()
        deadline = time.monotonic() + timeout
        while True:
            begin = self.pending.find(b"\0ENVLOG-BEGIN")
            end = self.pending.find(b"\0ENVLOG-END", begin) if begin >= 0 else -1
            if end >= 0:
                end += len(b"\0ENVLOG-END")
                raw, self.pending = self.pending[:end], self.pending[end:]
                return parse_envlog.parse(raw.decode("utf-8", "replace"))
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("live runtime response timed out")
            if not self.selector.select(remaining):
                raise TimeoutError("live runtime response timed out")
            chunk = os.read(self.proc.stdout.fileno(), 65536)
            if not chunk:
                raise RuntimeError("Luau REPL exited before producing a result block")
            self.pending += chunk
            self.transcript.extend(chunk)

    def start(self, timeout):
        module = "./" + self.combined.stem
        return self.request('__S=require(%s); __S("","","start")' % json.dumps(module), timeout)

    def fetch(self, paths, timeout):
        return self.request('__S(%s,"=","fetch")' % json.dumps(";".join(paths)), timeout)

    def close(self):
        if self.proc.poll() is None:
            self.proc.terminate()
        try:
            self.proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.selector.close()
        self.proc.stdin.close()
        self.proc.stdout.close()


def table_values(table):
    values = {str(i): value for i, value in enumerate(table.get("arr", []), 1) if value is not None}
    for key, value in table.get("kv", []):
        if isinstance(key, (int, float)) and not isinstance(key, bool) and int(key) == key:
            values[str(int(key))] = value
    return values


def dereference(graph, reference):
    if isinstance(reference, dict) and "t" in reference:
        return graph.get("tables", {}).get(str(reference["t"]), {})
    return {}


def pending_constants(graph, dispatches, attempted, limit=128):
    requests = []
    for proto in graph.get("protos", {}).values():
        seq = proto.get("__seq")
        if not isinstance(seq, int):
            continue
        for dispatch in dispatches:
            pcs = table_values(dereference(graph, proto.get(dispatch["opcode_array"])))
            if not pcs:
                continue
            for name in dispatch["arrays"]:
                if name == dispatch["opcode_array"]:
                    continue
                table = dereference(graph, proto.get(name))
                if not table.get("mt"):
                    continue
                raw = table_values(table)
                for pc in sorted(pcs, key=int):
                    path = "%d,%s,%s" % (seq, name, pc)
                    if pc not in raw and path not in attempted:
                        attempted.add(path)
                        requests.append(path)
                        if len(requests) >= limit:
                            return requests
    return requests


def merge_fetch(graph, fetched, requests):
    graph.setdefault("tables", {}).update(fetched.get("tables", {}))
    scopes = {p.get("__seq"): p for p in graph.get("protos", {}).values()}
    decoded = 0
    for path, value in fetched.get("values", []):
        if path not in requests or value is None:
            continue
        parts = path.split(",")
        if len(parts) != 3:
            continue
        seq, name, index = int(parts[0]), parts[1], int(parts[2])
        table = dereference(graph, scopes.get(seq, {}).get(name))
        if not table:
            continue
        arr = table.get("arr", [])
        if 1 <= index <= len(arr):
            arr[index - 1] = value
        else:
            kv = table.setdefault("kv", [])
            kv[:] = [pair for pair in kv if pair[0] != index]
            kv.append([index, value])
        decoded += 1
    return decoded


def scalar(value):
    if isinstance(value, dict) and set(value) == {"s"}:
        data = bytes.fromhex(value["s"])
        try:
            return data.decode("utf-8")
        except UnicodeDecodeError:
            return {"bytes": value["s"]}
    if isinstance(value, dict) and set(value) == {"num"}:
        return {"nan": float("nan"), "inf": float("inf"), "-inf": -float("inf"), "-0": -0.0}.get(value["num"], value)
    return value


def export_protos(graph, trace, outdir):
    protos, metadata, closures = {}, {}, {}
    for pi, captured in graph.get("protos", {}).items():
        if not str(pi).isdigit():
            continue
        arrays = {}
        for name, reference in captured.items():
            if name in ("self", "__seq", "__kind", "__maker", "__closures", "__source"):
                continue
            if not isinstance(reference, dict) or "t" not in reference:
                continue
            table = dereference(graph, reference)
            arrays[name] = {key: scalar(value) for key, value in table_values(table).items()}
        protos[str(pi)] = arrays
        kind = scalar(captured.get('__kind'))
        metadata[str(pi)] = {
            'kind': kind if kind in ('maker', 'dispatch') else 'dispatch',
            'prototype': captured.get('self'),
            'maker': scalar(captured.get('__maker')),
            'source_sha256': scalar(captured.get('__source')),
        }
        records = table_values(dereference(graph, captured.get('__closures')))
        for reference in records.values():
            record = table_values(dereference(graph, reference))
            function = record.get('1')
            if not isinstance(function, dict) or 'lf' not in function:
                continue
            if function.get('pf') != captured.get('self'):
                raise ValueError('captured closure prototype identity disagrees with its maker')
            closure = {'proto': str(pi), 'prototype': function['pf'],
                       'upvalues': record.get('2'), 'upvalues_identified': record.get('3') is True}
            key = str(function['lf'])
            if key in closures and closures[key] != closure:
                raise ValueError('one function identity has conflicting closure captures')
            closures[key] = closure
    ptraces = {pi: [] for pi in protos}
    for pi, pc, _ in (trace or {}).get("entries", []):
        ptraces.setdefault(str(pi), []).append(pc)
    for pi, info in metadata.items():
        info['execution_observed'] = bool(ptraces.get(pi))
    trace_complete = (bool(trace) and not trace.get('capture_truncated', False)
                      and trace.get('total') == trace.get('captured') == len(trace.get('entries', [])))
    capture_summary = {key: trace[key] for key in (
        'closure_total', 'closure_captured', 'closure_limit', 'proto_dropped',
        'prototype_limit', 'capture_truncated') if trace and key in trace}
    result = {"protos": protos, "ptraces": ptraces,
              "proto_metadata": metadata, "closures": closures, "capture_summary": capture_summary}
    Path(outdir, "protos.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
    identity_graph = {'reference_source': 'vm_dump.json', 'protos': metadata, 'trace_complete': trace_complete,
                      'closures': closures, 'capture_summary': capture_summary, 'complete_source_recovery': False}
    Path(outdir, 'closure_graph.json').write_text(json.dumps(identity_graph, indent=2, ensure_ascii=False) + '\n')
    return result
