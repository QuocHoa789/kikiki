#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Insert a watchdog statement at the top of every loop body.

The envlog runtime can only check its statement/time budget when the script
touches the environment (emit / proxy call). A Luraph VM that spins inside
pure local arithmetic never gets there, so the run hangs with no output.
Luau has no debug.sethook, so the only portable way to break such a loop is
to put a counter in the loop itself.

This tool rewrites the protected source so every `while ... do`, `for ... do`
and `repeat` body starts with

    if __SPIN then __SPIN.n+=1; if __SPIN.n>=__SPIN.step then __SPIN.f() end end

`__SPIN` is installed by envlog when --cfg spin=N is given (and is nil in a
real Roblox session, so the guard is inert there).

Usage: python3 loop_guard.py <in.lua> <out.lua>
"""

import re
import sys

KEYWORDS = set("""and break do else elseif end false for function if in local nil
not or repeat return then true until while continue type export""".split())


def tokenize(src):
    """Yield (kind, start, end, text) for identifiers/keywords/strings.

    kind is 'kw' for keywords, 'id' otherwise; strings/comments are skipped
    (returned as 'str'/'comment' so positions stay aligned).
    """
    toks = []
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        # long bracket string / comment
        if c == "[":
            j = i + 1
            eq = 0
            while j < n and src[j] == "=":
                eq += 1
                j += 1
            if j < n and src[j] == "[":
                closer = "]" + "=" * eq + "]"
                k = src.find(closer, j + 1)
                if k < 0:
                    k = n - len(closer)
                end = k + len(closer)
                toks.append(("str", i, end, src[i:end]))
                i = end
                continue
        if c == "-" and i + 1 < n and src[i + 1] == "-":
            j = i + 2
            if j < n and src[j] == "[":
                eq = 0
                k = j + 1
                while k < n and src[k] == "=":
                    eq += 1
                    k += 1
                if k < n and src[k] == "[":
                    closer = "]" + "=" * eq + "]"
                    m = src.find(closer, k + 1)
                    end = (m + len(closer)) if m >= 0 else n
                    toks.append(("comment", i, end, src[i:end]))
                    i = end
                    continue
            end = src.find("\n", j)
            if end < 0:
                end = n
            toks.append(("comment", i, end, src[i:end]))
            i = end
            continue
        if c in "\"'":
            q = c
            j = i + 1
            while j < n:
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == q:
                    j += 1
                    break
                j += 1
            toks.append(("str", i, j, src[i:j]))
            i = j
            continue
        if c.isalpha() or c == "_":
            j = i + 1
            while j < n and (src[j].isalnum() or src[j] == "_"):
                j += 1
            word = src[i:j]
            toks.append(("kw" if word in KEYWORDS else "id", i, j, word))
            i = j
            continue
        if c.isdigit():
            j = i + 1
            while j < n and (src[j].isalnum() or src[j] in "._"):
                j += 1
            toks.append(("num", i, j, src[i:j]))
            i = j
            continue
        if c in "([{":
            toks.append(("open", i, i + 1, c))
            i += 1
            continue
        if c in ")]}":
            toks.append(("close", i, i + 1, c))
            i += 1
            continue
        i += 1
    return toks


GUARD = "__SPIN.n+=1;if __SPIN.n>=__SPIN.step then __SPIN.f(%d) end;"
# the leading space matters: `do`/`repeat` followed directly by `if` would
# tokenize as the identifier `doif`/`repeatif`
FULL_GUARD_T = " if __SPIN then " + GUARD + " end;"


def body_positions(toks):
    """Return source offsets where a guard may be inserted (start of body)."""
    pos = []
    for idx, (kind, start, end, text) in enumerate(toks):
        if kind != "kw":
            continue
        if text == "repeat":
            pos.append(end)
            continue
        if text not in ("while", "for"):
            continue
        # find the `do` that opens the body: first `do` token at paren depth 0
        depth = 0
        j = idx + 1
        while j < len(toks):
            k2, s2, e2, t2 = toks[j]
            if k2 == "open":
                depth += 1
            elif k2 == "close":
                depth -= 1
            elif k2 == "kw" and depth == 0:
                if t2 == "do":
                    pos.append(e2)
                    break
                # a nested loop/function in the header: skip its body
                if t2 in ("while", "for", "function", "repeat"):
                    # cannot easily skip; bail out of this header scan
                    break
            j += 1
    return pos


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    src = open(sys.argv[1], encoding="utf-8", errors="replace").read()
    toks = tokenize(src)
    pos = sorted(set(body_positions(toks)))
    out = []
    prev = 0
    for p in pos:
        out.append(src[prev:p])
        out.append(FULL_GUARD_T % p)
        prev = p
    out.append(src[prev:])
    dst = "".join(out)
    open(sys.argv[2], "w", encoding="utf-8").write(dst)
    print(f"guarded {len(pos)} loop bodies -> {sys.argv[2]} "
          f"({len(src)} -> {len(dst)} bytes)", file=sys.stderr)


if __name__ == "__main__":
    main()
