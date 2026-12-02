"""Small lexical scanner for payload boundaries and embedded inline loaders."""
import re


BRACKET = re.compile(r'\[(=*)\[')
IDENTIFIER = re.compile(r'[A-Za-z_]\w*', re.ASCII)


def tokens(source):
    index = 0
    while index < len(source):
        char = source[index]
        if char.isspace():
            index += 1
            continue
        start = index
        comment = source.startswith('--', index)
        bracket = BRACKET.match(source, index + 2 if comment else index)
        if bracket:
            closing = ']' + bracket[1] + ']'
            end = source.find(closing, bracket.end())
            if end < 0:
                raise ValueError('unterminated long string/comment at character %d' % index)
            content = source[bracket.end():end]
            index = end + len(closing)
            if not comment:
                if content.startswith('\r\n'):
                    content = content[2:]
                elif content.startswith(('\n', '\r')):
                    content = content[1:]
                yield 'longstring', content, start, index
            continue
        if comment:
            end = source.find('\n', index + 2)
            index = len(source) if end < 0 else end + 1
            continue
        if char in ('"', "'", '`'):
            index += 1
            while index < len(source):
                if source[index] == '\\':
                    index += 2
                elif source[index] == char:
                    index += 1
                    break
                else:
                    index += 1
            else:
                raise ValueError('unterminated quoted string at character %d' % start)
            yield 'string', source[start:index], start, index
            continue
        name = IDENTIFIER.match(source, index)
        if name:
            index = name.end()
            yield 'identifier', name[0], start, index
        else:
            index += 1
            yield 'symbol', char, start, index


def payload_tokens(source):
    return [token for token in tokens(source) if token[0] == 'longstring' and token[1].startswith('LPH')]


def strip_payloads(source):
    parts, start = [], 0
    for _, _, begin, end in payload_tokens(source):
        parts.extend((source[start:begin], '[[ /* bytecode payload */ ]]'))
        start = end
    parts.append(source[start:])
    return ''.join(parts)


def find_inline_loaders(source):
    """Find return({methods}):entry()(...), even inside a concatenated dump.

    Only candidates containing a real LPH long-string token are accepted.
    Comments and quoted strings cannot create fake loader/table boundaries.
    """
    stream = list(tokens(source))
    results = []
    for i, token in enumerate(stream[:-3]):
        if token[:2] != ('identifier', 'return') or [t[1] for t in stream[i + 1:i + 3]] != ['(', '{']:
            continue
        depth, has_payload, j = 1, False, i + 3
        while j < len(stream) and depth:
            kind, value, _, _ = stream[j]
            if kind == 'symbol':
                depth += value == '{'
                depth -= value == '}'
            has_payload = has_payload or (kind == 'longstring' and value.startswith('LPH'))
            j += 1
        if depth or not has_payload or [t[1] for t in stream[j:j + 2]] != [')', ':']:
            continue
        j += 2
        if j + 1 >= len(stream) or stream[j][0] != 'identifier' or stream[j + 1][1] != '(':
            continue
        j += 1
        calls = 0
        while j < len(stream) and stream[j][1] == '(' and calls < 2:
            depth = 1
            j += 1
            while j < len(stream) and depth:
                if stream[j][0] == 'symbol':
                    depth += stream[j][1] == '('
                    depth -= stream[j][1] == ')'
                j += 1
            if depth:
                break
            calls += 1
        if depth or calls == 0:
            continue
        if j < len(stream) and stream[j][1] == ';':
            j += 1
        begin, end = token[2], stream[j - 1][3]
        results.append({'start': begin, 'end': end, 'source': source[begin:end],
                        'embedded': i != 0 or j != len(stream)})
    return results
