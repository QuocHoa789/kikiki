# Validation: 14.9-v5

Tested locally in Termux with the installed native Luau CLI and AST parser.
These results describe observed behavior; they do not establish complete
devirtualization or equivalence to the original source.

## Automated regressions

Run `python3 -m unittest discover -s tests -v`.

37 tests pass, covering:

- Full-handler matching, identifier collisions, role/environment detection.
- Branch polarity and the VM's post-handler PC increment.
- Register joins, no repeated calls/allocations/reads, SELF assignment order.
- Binary/UTF-8 strings, nil, nonfinite numbers, and separated dump sections.
- CFG joins and explicit barriers at unknown handlers.
- AST insertion using byte offsets, preserving comments and Unicode strings.
- A real persistent Luau REPL: capture, two lazy constants decoded by the
  VM fixture's own `__index`, export, and clean behavioral source validation.
- Hooked `loadstring` chunks and an external bytecode buffer passed to a loader.

The live-decryption fixtures are controlled programs, not claims that every
14.9 lazy-decoding layout has been solved.

## Real inline 14.9 sample

Input: `sixzens-samples/Luraph/V14.9/8.lua`.

The integrated upstream runtime with the local AST/capture adapter produced:

- 32 exported proto records; 9,369 instructions in the lifted records.
- 29 observed statements, including Instance/Frame/Path2D creation and calls.
- Behavioral source that passed `luau-compile --null`.
- 1,901 instructions still unresolved by the conservative lifter.
- Runtime status: `aborted: endless loop in the script's own code (no environment access)`.

This is partial behavioral reconstruction. A trace prefix of 20,000 events was
retained; the recorded total exceeded that limit. It is not complete path coverage.

The separate instrumented VM dump on the same input captured 14 protos and
7,010 instructions. The lifter lowered 6,026 instructions and explicitly marked
984 unresolved. Checking the known branch successors against the executed trace
covered 586 transitions with zero mismatches. This verifies those observed
successors, not every unexecuted branch or all handler semantics.

The two environments exercise different paths and therefore capture different
proto sets; their counts should not be combined as a coverage percentage.

## Real compression-wrapper 14.9 sample

Input: `samples/zain_sample3.lua`.

- Static extraction recovered a 73,323-byte loader and 152,853-byte data buffer.
- AST instrumentation identified one dispatch in the extracted loader.
- The runtime reported an abort and one observed statement; the partial
  behavioral source passed syntax checking. No proto was exported on that run.
- The separate external-buffer fallback was also attempted and still produced
  no VM dump for this sample.

The runtime exit status is nonzero for these partial runs. Their generated files
must not be interpreted as fully recovered scripts.

## Remaining work

Full SSA, exact closure/upvalue/vararg/return lowering, reliable handling of all
shared-state handlers, and complete reconstruction of compression variants
remain unfinished. `report.json`, `lift_report.json`, and `cfg_pN.json` expose
those limits instead of silently dropping unsupported operations.

## Scratch-handler update (2026-12-01)

The 37 automated regressions pass after the scratch-handler update. Simple
dispatch assignments now materialize table reads in order and use the same
`vm_stack` storage as ordinary register operations. Scratch locals remain
explicit; calls, loops and returns without proven lowering remain unresolved.

Re-lifting the existing `sixzens-samples/Luraph/V14.9/8.lua` VM dump captures
the same 14 protos and 7,010 instructions: 6,519 lowered and 491 unresolved
(previously 6,026 lowered and 984 unresolved). These are analysis listings;
this does not establish full source recovery or additional path coverage.
