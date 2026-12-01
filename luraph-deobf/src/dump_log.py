"""Parse bounded VM dump sections without leaking constants into instructions."""
import json


def parse_value(text):
    if text == 'nil':
        return None
    try:
        value = json.loads(text)
    except ValueError:
        return {'unresolved': text}
    if isinstance(value, str):
        try:
            raw = value.encode('latin-1')
        except UnicodeEncodeError:
            return value
        try:
            return raw.decode('utf-8')
        except UnicodeDecodeError:
            return {'bytes': raw.hex()}
    return value


def parse_log(text):
    state, ptraces, protos = {}, {}, {}
    destination, array, trace = state, None, None
    state_done = False
    for line in text.splitlines():
        if line.startswith('==='):
            array, trace = None, None
            if line == '=== STATE BEGIN ===':
                destination = None if state_done else state
            elif line == '=== STATE END ===':
                state_done = True
                destination = None
            elif line.startswith('=== PROTO '):
                pi = int(line.split()[2])
                destination = protos.setdefault(pi, {})
            elif line.startswith('=== PTRACE '):
                parts = line.split()
                trace = int(parts[2])
                ptraces[trace] = {'count': int(parts[3]), 'pcs': []}
                destination = None
            else:
                # ERROR, DONE, PCONST, PREGS, and legacy TRACE end an array.
                destination = None
        elif trace is not None and line.strip():
            try:
                ptraces[trace]['pcs'] = [int(pc) for pc in line.split()]
            except ValueError:
                pass
            trace = None
        elif line.startswith('##ARR ') and destination is not None:
            array = destination.setdefault(line[6:].strip(), {})
        elif array is not None and '\t' in line:
            index, _, value = line.partition('\t')
            try:
                int(index)
            except ValueError:
                continue
            array[index] = parse_value(value)
    if 1 in ptraces:
        state['__TRACE'] = ptraces[1]['pcs']
    return state, ptraces, protos
