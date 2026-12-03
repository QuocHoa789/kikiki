# Validation: 14.9-v17

## v17 corpus, pipeline and export

The pinned upstream corpus has 54 distinct SHA-256 contents: 51 files from
SixZensED, 3 from Zain20m, and no 14.9 files from Xyraniz. The collector also
recognizes the embedded header of Zain20m sample 2. Repository commits and file
paths are in `samples-14.9/manifest.json` and `UPSTREAM.json`. The runtime ZIP
at kikikiki commit `a4515263ca78f0c7a188a5735a5af4150de009ef` has SHA-256
`e44f9c3a0f1e24fc127525ab28136bbae5dc90808de0d6675a172f8295edd877`;
its four files and the separately supplied Roblox API data match the bundled
modules byte for byte.

`--clean` runs runtime analysis without a separate `--runtime` flag, records all
six requested stages, and exports parser-checked `clean.luau` plus a provenance
report. Marker removal now preserves marker-like lines inside long/escaped
strings. Failed reruns remove the previous clean artifact. Syntax validity and
runtime completion are separate from full source recovery, which remains false.

New inline sample `47.lua` ran for about 22 seconds before the simulated runtime
aborted an endless loop. Its clean artifact passed the Luau parser and contains
30 recorded operations. Lifting retained 36 protos and 10,142 instructions,
with 0 unresolved and 1,357 opaque handlers; SSA representation checks passed.
The opaque handlers and the runtime abort mean this is a partial observation,
not complete original-source recovery. Evidence:
`validation-v17/real-clean/47/runtime/report.json`, `clean_report.json`,
`clean.luau`, and `lifted/lift_report.json`.

A server restart interrupted the first corpus validation after 15 static
reports and 14 native reports, as well as the first new compression runtime
attempt. No completion is claimed for those interrupted attempts. The corpus
validator can reuse matching extraction/export artifacts with `--resume`,
recheck native compilation, and atomically checkpoint progress after each file.

The resumed compression run used the already extracted Zain20m sample-3 loader
and its 152,853-byte buffer, without repeating decompression. After about 100
seconds it returned exit code 3 for an endless-loop abort and the capture budget
warning. It retained 128 protos and 6,663 instructions: 0 unresolved, 4,659 opaque,
and verified SSA. Its 160 recorded operations produced a parser-checked clean
artifact; execution completion and full source recovery remain false. Evidence:
`validation-v17/compression-clean/Luraphv14.9 sample 3/runtime-resumed/`.

All **221 regressions pass** from a clean extraction of the second release
candidate (`validation-v17/release-tests-final.log`). The first candidate exposed
an import-name collision between the static pipeline and the legacy VM driver;
the validator now loads the static pipeline by its exact filename. Regression
coverage includes CLI `--clean`, persistent live decoding, literal preservation,
failed-rerun artifacts, sample provenance, hash mismatch rejection and interrupted
corpus export recovery. Both real clean artifacts also pass `luau-compile --null`
(`validation-v17/clean-compile.json`). Corpus extraction/compile results are
recorded separately in `validation-v17/corpus/summary.json`; those checks do not
execute any protected script.

## v16 handler and opaque-analysis results

All 210 regressions pass in the workspace. The lift path now peels the shared
compression guard, preserves complete but unspecialized handlers as
`GUARDED_RAW` or `CONTEXT_OPAQUE`, and reports them separately as `opaque`.
Opaque handlers are not counted as complete handler lowering or complete
control flow, and `complete_source_recovery` remains false. Context bodies keep
keyword/local boundaries, while table and function constants retain their
identity through `vm_arrays` instead of becoming invented literals. Captured
opaque handlers are still analysed for CFG successors, so their dispatch edges
are not dropped.

On the real compression sample (`validation-v10/runtime-compression`), the
report has **0 unresolved** instructions (previously 1,866), **4,722 opaque**
handlers out of 6,663, 128 protos, verified SSA, and `complete=false`. On the
inline sample (`sixzens-samples/Luraph/V14.9/8.lua` with
`validation-v9/runtime-main/8/runtime`), it has **0 unresolved** (previously 8),
**8 opaque** out of 8,569, 24 protos, verified SSA, and `complete=false`.

These numbers describe analysis coverage only. The 4,722 opaque handlers are
preserved with live-VM context but their inner operations are not specialized,
so this is **not** complete source recovery or a claim of equivalence to the
original script.

The tested v16 package and clean-extraction results are recorded in
`validation-v16/release-final.json`, `validation-v16/tests-final.log`, and
`validation-v16/release-tests.log`.

## v15 publisher safety results

All 207 regressions pass in the workspace and from the packaged source. The
publisher dry-run now needs no token; API errors other than 404 are surfaced
instead of being treated as missing releases. A pre-existing asset with a
different digest is preserved and causes a safe failure unless
`--replace-existing` is explicitly set. Matching GitHub digest metadata makes
retries idempotent. Repository slugs and checksum filenames are validated, and
asset names are URL-encoded. Ten additional publisher regressions cover these
cases. No upload to a remote repository is claimed by these local tests.

The tested v15 package and clean-extraction results are recorded in
`validation-v15/release-final.json`, `validation-v15/tests-final.log`, and
`validation-v15/release-tests.log`.

## v14 release-publisher results

All 197 regressions pass in the workspace. The new `tools/publish_release.py`
reads its token only from an environment variable, verifies the archive against
its `.sha256` file before any network call, creates or reuses a release, and
replaces an existing same-named asset. Eight regressions cover mismatched and
missing checksums, dry runs, release creation, asset replacement, and HTTP error
reporting. The publisher uploads a verified artifact only; it does not change
source-recovery coverage.

The tested v14 source archive and clean-extraction results are recorded in
`validation-v14/release-final.json`, `validation-v14/tests-final.log`, and
`validation-v14/release-tests.log`.

## v13 completeness-reporting results

All 189 regressions pass in the workspace. Lift reports now separate complete
handler lowering from complete control flow, at both proto and aggregate levels.
The `complete` flag requires both, while `complete_source_recovery` remains
false. Tests cover a fully lowered instruction in a truncated snapshot and an
empty proto report set. This prevents a missing CFG edge from being reported as
a complete analysis; it does not increase source-recovery coverage.

The tested v13 source archive and clean-extraction results are recorded in
`validation-v13/release-final.json`, `validation-v13/tests-final.log`, and
`validation-v13/release-tests.log`.

## v12 automated and release results

All 187 regressions pass in the workspace and from a clean extraction of the
v12 source archive. The current package includes the CFG/lifter changes that
preserve recognized ordinary and iterator jump semantics when a target is
outside a partial snapshot. The CFG records missing edges and remains
incomplete; it does not synthesize target instructions or claim source recovery.

The archive, checksum, embedded source manifest, and CRC are verified against
the tested candidate (`validation-v12/release-final.json`,
`validation-v12/tests-final.log`, and `validation-v12/release-tests.log`). These
changes do not increase source-recovery coverage. See the v11 section below for
the original behavior and limitations.

## v11 automated results (2026-12-02)

All 184 regressions pass in the workspace. New regression checks confirm that
ordinary and iterator jumps whose targets are outside a captured snapshot retain
their proven handler semantics and explicit successor edge. The CFG records the
absent target in `missing_edges` and remains incomplete; no target instruction
or source recovery is inferred. This separates unsupported instruction
semantics from a truncated control-flow snapshot.

All 184 regressions also pass from a clean extraction of the release archive.
The final archive is checked against that tested candidate, its embedded file
manifest, CRC, and checksum (`validation-v11/tests-final.log`,
`validation-v11/release-final.json`).

The change does not increase source-recovery coverage. The analysis listing may
reference a label absent from the partial snapshot; it remains explicitly
non-executable. Strict lifting still rejects unsupported handler semantics.

Tested locally in Termux with the installed native Luau CLI and AST parser.
These results describe observed behavior; they do not establish complete
devirtualization or equivalence to the original source.

## v10 automated results (2026-12-01)

All 182 regressions pass in the workspace (`validation-v10/tests-final.log`).
New tests cover guarded branch alternatives, returns and loop control, sequential
and simultaneous PC assignments, opcode reassignment, repeat conditions,
unknown loop-carried PCs, nested/sibling closures that write the same PC cell,
shadowed bindings, missing snapshot slots and arrays that are modified,
reassigned, aliased or passed to helpers. AST dispatch selection keeps bootstrap
loops separate and no longer truncates a handler at an internal PC increment.

The contextual module executes live guards and original shared state through
the existing native handler renderer. A real Luau fixture verifies state writes,
the PC update/read order, nil/false varargs and trailing-nil returns. Scope
checks reject dispatch-local bindings that escape into repeat loop control.
The runtime reports module generation and guarded-flow recovery separately from
semantic handler lowering. Strict lifting still fails on unresolved semantics.
The CLI matrix also verifies normal export, strict exit code 2 with preserved
unresolved counts, disabled contextual mode, and a missing AST executable that
records its reason and falls back to legacy lifting. All four cases retain
verified SSA (`validation-v10/cli-check.json`).

## v10 captured-snapshot analysis

| Earlier capture | Protos | Captured instructions | Unresolved semantics | Instructions in modeled reachable SSA | Guarded flows with known successor sets |
|---|---:|---:|---:|---:|---:|
| Inline `8.lua`, v5 dump | 14 | 7,010 | 9 | 6,946 | 2 |
| Compression `zain_sample3.lua`, v8 fallback dump | 80 | 5,483 | 4,445 | 2,751 | 3,077 |

All emitted SSA documents pass their representation checks. The inline capture
has 41,541 phis; the compression capture has 308. Dynamic guards retain both
paths, so graph reachability can include infeasible paths. These counts measure
neither observed executions nor source-recovery percentages. Register effects
of contextual instructions remain opaque, even when PC flow is modeled.

An initial compression analysis reached 5,469 instructions, but that estimate
used snapshot arrays which could escape through aliases. The final conservative
analysis disables those reads and reaches 2,751 instructions. Compression arrays
`f`, `s`, `x` and `z` are marked mutable/escaped. Captured operands are not a
general solution to self-modifying bytecode, lazy arrays or reflective state.

Evidence: `validation-v10/inline-summary.json`,
`validation-v10/compression-summary.json`, `validation-v10/inline/`, and
`validation-v10/compression-final/`. Each capture has a parser-checked
`contextual_handlers.luau` module. This requires actual live VM cells and helpers;
it is not a standalone source reconstruction.

A diagnostic compares 3,789 modeled transitions with the earlier concatenated
compression traces, finding no successor mismatches. It skips 1,672 dynamic
transitions and explicitly records 58 ambiguous transitions to PC 1 after a
possible exit. The old per-proto traces omit invocation boundaries, so these
58 transitions cannot be certified as intraprocedural edges. The diagnostic
does not certify the full trace (`validation-v10/compression-trace-check.json`).

## v10 executable-loader differential check

A fresh compression native export using the shared renderer was compared with
the original extracted loader and its 152,853-byte buffer. Both executions
captured 80 protos. All 5,599 ordered events, 23,880 scalar array values,
comparable output and normalized error results matched, with no scalar mismatch.
Both ended with `attempt to compare number < nil` in the fake environment.
Validation passed for the observed partial executions; execution did not finish.

Evidence: `validation-v10/native-compression/native_validation.json` and the two
runner/log directories. This does not establish equivalence on unexecuted paths
or complete devirtualization. Full source recovery remains false.

Earlier validation records follow.

## v10 resumed integrated compression runtime

The server restart interrupted an initial main-CLI run after static extraction
and runtime build, before a report existed. No result is claimed for that run.
The runtime was resumed using the already extracted loader and external buffer,
with a 100-second wall-clock allowance and one constant-decoding round.

The resumed run took about 74 seconds and retained 128 selected proto records,
reaching its prototype/closure capture budget. It generated verified SSA for
2,914 modeled reachable instructions, 180 phis and a parser-checked contextual
module. It recovered known guarded successor sets for 4,202 instructions; 2,575
SSA instructions remained opaque. Runtime stopped with an endless-loop abort
and correctly returned exit code 3, with a partial-capture warning. Control-flow,
register-effect and original-source completeness remain false. This capture
differs from the old 80-proto snapshot; their counts must not be combined.

Evidence: `validation-v10/runtime-compression-resumed/report.json`, its
`lifted/` directory, and `validation-v10/runtime-compression-resumed.log`.

## v10 source-release checks

All 182 regressions also pass after extracting a fresh candidate source archive
into a separate temporary directory. The final release's Python/Lua/Luau file
hashes are compared against this tested candidate. The source release contains
the guarded-flow implementation and fixtures, excluding samples and captures.
Both real-sample contextual modules and the compression native loader pass
`luau-compile --null`.

Evidence: `validation-v10/release-tests.log`,
`validation-v10/release-candidate-check.json`,
`validation-v10/release-code-manifest.json`,
`validation-v10/release-final.json`, and `validation-v10/compile-check.json`.

## v9 automated results (2026-12-01)

All 156 regressions pass in the workspace (`validation-v9/tests-final.log`).
Register SSA tests evaluate both sides of a diamond and repeated loop iterations,
including a backedge into the first instruction. They cover irreducible loops,
pruned dead phis, unknown-control-flow barriers, and a 1,500-block CFG without
recursive traversal. Mutation checks reject missing phi inputs, non-dominating
uses and expression values absent from the recorded uses.

Calls and metamethod-capable operations conservatively invalidate every tracked
escaped stack cell; a returned value is stored after those effects. Shared-state
handlers with no specialized register model remain opaque and define fresh
unknown versions. A memory token represents heap/scratch/escaped-state effects.
Initial register versions are unknown cells, not inferred function parameters.
Compound comparison conditions remain opaque: an early metamethod can mutate
registers that the rest of the condition reads later, so those reads cannot all
be assigned their initial versions by a single before/after effect boundary.
The existing native-Luau runtime tests also verify SSA generation and reporting.

CFG output now records absent successors, including conditional fallthrough and
the end of a truncated dump. These are not treated as proven returns. Literal
propagation in the listing also stops across missing PC ranges. SSA analyzes
only blocks reachable through proved edges; excluded blocks are recorded.

## v9 re-analysis of existing captures

These are re-lifts of earlier captured snapshots, not fresh executions or new
path coverage. Each emitted SSA document passes definition/dominance/phi checks.
That verification concerns the SSA representation, not semantic equivalence of
the input program or full source recovery.

| Capture | Protos | Captured instructions | Lowered | Unresolved | Instructions in reachable SSA | Phis |
|---|---:|---:|---:|---:|---:|---:|
| `8.lua`, v5 VM dump | 14 | 7,010 | 7,001 | 9 | 6,934 | 41,508 |
| `zain_sample3.lua`, v8 fallback dump | 80 | 5,483 | 1,038 | 4,445 | 80 | 0 |

For the inline snapshot, SSA contains 1,133 opaque instructions and 2,290 stack
barriers. The 76 omitted instructions are in blocks not proved reachable by the
known CFG. In the compression capture every proto's first reachable handler is
opaque with unresolved control flow, so SSA stops there. The 80 verified SSA
prefixes are not evidence that compression devirtualization is complete.

Evidence: `validation-v9/snapshot-summary.json`, `validation-v9/inline/`,
`validation-v9/compression-fallback/`, and their logs. SSA output models captured
instruction arrays; self-modifying bytecode and unknown incoming paths remain
outside this model. Closure/upvalue/scratch operations are still opaque unless
their register effects have a dedicated model. Listings remain analysis output;
`complete_source_recovery` and `executable` remain false for SSA.

The sections below preserve earlier validation results and limits.

## v9 fresh integrated runtime

The main CLI was run again on `sixzens-samples/Luraph/V14.9/8.lua` with a
90-second wall-clock allowance and one live constant-decoding round. It produced
24 selected proto listings and verified register SSA for 8,445 reachable
instructions, with 43,638 phis, 1,682 opaque instructions and 2,557 stack barriers.
The run took about 41 seconds including static extraction, simulation and lifting.
Simulation stopped with `aborted: time budget exhausted`; CLI exit code was 3.
The SSA stage was generated and verified, with both control-flow and register
effect completeness false. This is a fresh partial run, not complete execution.

Evidence: `validation-v9/runtime-main/8/runtime/report.json`, its `lifted/`
directory, and `validation-v9/runtime-main.log`.

## v8 automated results (2026-12-01)

All 138 regressions pass in the workspace (`validation-v8/tests.log`). The 29
new checks cover maker-level capture before dispatch, multiple closures sharing
one proto with distinct key-zero upvalue cells, an unexecuted fixture closure,
mixed bootstrap/primary VM capture, required/automatic/disabled capture modes,
and instrumented loadstring chunks. They also cover visible lexical bindings,
shadowed/reassigned prototype and opcode-array variables, ambiguous upvalue
arguments, function/proto identity conflicts, and truncated trace metadata.

Native Luau fixtures compare the original and instrumented output and retain
nil/false vararg behavior. The external-buffer fixture checks all 256 byte values
and verifies that the loader's returned entrypoint actually runs. Runtime source
with non-UTF-8 string bytes and lossless carriage-return embedding is covered.

Source/dump SHA-256 selection prevents applying one maker's handlers to bootstrap
or foreign-source captures. Legacy dumps remain supported without pretending to
have this newer identity evidence. A required capture with no proved maker fails
instead of silently downgrading; automatic capture records its fallback reason.

`closure_graph.json` references tables in `vm_dump.json`; it does not synthesize
replacement proto/upvalue objects or executable functions. A false
`execution_observed` flag means absent from the retained trace, not proof that a
function never ran. Unknown upvalue arguments remain explicitly unidentified.
The captured scope is a first-per-proto observation, with per-closure upvalue
references; it is not a replacement for live VM scalar cells or complete SSA.

The sections below preserve the v7 evidence and limits.

## v7 automated results (2026-12-01)

All 109 regressions pass in the workspace. The new native-export checks run the
original and transformed fixtures with the installed Luau CLI. They cover live
globals and shared cells, dynamic opcodes/fallbacks, opcode mutation, nil/false
varargs and trailing-nil returns, nested function scopes, loop control, compact
statement delimiters, dynamic elseif chains, repeat conditions, all 256 string
byte values, and bound external buffers. Unsafe extraction of repeat-local
bindings is explicitly rejected before a success report is written.

For files with multiple candidate interpreters, the exporter specializes the
unique largest opcode-comparison tree and preserves all other loops verbatim.
It rejects tied candidates instead of selecting arbitrarily. The report lists
candidate locations/counts, and validation explicitly targets the selected
dispatch rather than the first bootstrap loop. A regression runs a bootstrap
before the main VM and verifies that the five main-VM events are compared.
Handler-local arrays are excluded from the outer-loop capture context.

CLI regressions cover native export plus validation, failure statuses and exit
codes, invalid limits, equal file stems/extensions in different subdirectories,
and rerunning with the output directory inside the input tree.

The differential validator now checks the complete observed interleaving of
`proto:pc:opcode` events, scalar instruction-array values in both directions,
scalar return/error values including their count, and scalar print arguments.
Mutation tests change only a return value, a printed value or an error message
while preserving the PC trace, and verify that validation fails. Non-scalar
results/output, missing capture sections and timeouts are not certified.

`passed` means these observations match. `execution_completed` separately says
whether both VM runs succeeded. A matching error prefix is still a partial
execution; no result establishes equivalence on unexecuted paths or reflective
debug/stack-inspection behavior. Native export retains the VM's original helpers,
bytecode and live binding context; `complete_source_recovery` remains false.

Evidence: `validation-v7/tests.log` and per-run native reports/logs.

## v7 corpus and source-release checks

All 49 corpus inputs completed static extraction and native loader export.
All 49 generated loaders passed `luau-compile --null`. Ten inputs contain
multiple candidate interpreters; their uniquely largest opcode-comparison
dispatch was specialized while the remaining bootstrap loops were preserved.
Embedded-loader inputs retain their explicitly limited extraction scope.
These checks establish extraction/export/compiler acceptance, not execution
coverage or original-source recovery.

All 109 regressions also passed after extracting a fresh source archive into
a separate temporary directory. The packaged main CLI repeated both the
compression sample and the seven-interpreter sample differential runs below,
with the same proto/event/scalar counts and matching partial-error outcomes.
The final archive's code/runtime/test hashes are checked against this tested
candidate, in addition to archive CRC, per-file manifest and SHA-256 checks.
Samples and generated analysis captures are excluded from the source release.

Evidence: `validation-v7/corpus-native/summary.json`,
`validation-v7/release-tests.log`, `validation-v7/release-check.json`,
`validation-v7/release-code-manifest.json`, and `validation-v7/release-final.json`.

## v7 real-sample differential runs

| Input | Protos, original/native | Ordered events | Scalar array values | Match | VM completed |
|---|---:|---:|---:|---|---|
| `sixzens-samples/Luraph/V14.9/8.lua` | 14 / 14 | 1,441 | 30,759 | yes | no |
| `samples/zain_sample3.lua` (compression) | 80 / 80 | 5,599 | 23,880 | yes | no |
| `sixzens-samples/Luraph/V14.9/36.lua` (7 candidate interpreters) | 13 / 13 | 2,786 | 31,203 | yes | no |

All three pairs have identical observed event order, comparable print output and
normalized error results, with no scalar array mismatches. All six executions
ended with `attempt to compare number < nil` in the fake environment, without a
timeout. These are matching partial runs, not successful complete executions.
The compression loader embeds its original 152,853-byte buffer; the standalone
output requires no adjacent bytecode file.

Evidence: `validation-v7/inline/8/native/native_validation.json` and
`validation-v7/compression/zain_sample3/native/native_validation.json`, together
with `validation-v7/multiple/36/native/native_validation.json` and the two
`validation/` runner/log directories under each native export.

## v6 results (2026-12-01)

All 83 automated regressions pass. The suite includes differential native-Luau execution for both
closure factories, repeated/open upvalue cells, empty capture lists, nil/false
varargs, iterator exhaustion, helper identity, and the compression entrypoint.
It also checks guarded dispatch specialization, local scopes, scientific
numbers, varargs tokens, reproducible packaging and manifest integrity.

The source scanner also has regressions for quoted/commented fake payloads,
Lua's initial long-string newline rule, embedded loader offsets, stable payload
indices after a decode failure and explicit errors for incomplete literals.

The final static corpus run unpacked all 49 inputs into stage-2 source plus
buffer/decompressed data, with no reported payload failures. Two inputs are
explicitly scoped to embedded loaders. This measures extraction only, not full
devirtualization. Evidence: `validation-v6/static-final/summary.json`.

The source archive was extracted into a clean temporary directory. All 83
regressions also passed there, and the packaged compression runtime captured
the same 80 protos through its fallback. That runtime correctly returned 3
for a partial/aborted simulation, despite the successful VM capture. Archive
CRC, per-file manifest hashes and the archive SHA-256 were verified.

Re-lifting the existing `validation-v5/vm-dump-final` capture of
`sixzens-samples/Luraph/V14.9/8.lua` produced:

- 14 protos and 7,010 instructions: 7,001 lowered; 9 unresolved.
- The unresolved instructions consist of 2 self-modifying/flattened handlers
  and 7 branch destinations absent from that dump.
- 44 explicit references to original VM arrays/proto objects across the listings.
- 621 observed branch transitions checked, with zero successor mismatches.

A fresh integrated runtime run on the same input produced a different partial
capture: 15 proto listings and 7,307 instructions, with 14 unresolved after
re-lifting. Checking 11,116 observed branch transitions found zero successor
mismatches. The simulation stopped on its time budget. These captures exercise
different paths and must not be combined as a source-recovery percentage.

The compression fallback now calls the entrypoint returned by `F(buffer)`.
The earlier fallback merely loaded the chunk and returned successfully without
executing that function. The corrected native run on `samples/zain_sample3.lua`
captured 80 protos and 5,483 instructions. Its guards and anti-tamper state still
prevent most conservative handler lowerings: 1,038 instructions lowered and
4,445 remain unresolved. Captured protos are not recovered standalone functions.

The Zain20m sample #2 is a concatenated collection with an inline VM loader
between other scripts/comments, rather than a pure compression wrapper. The
corrected scanner extracts that loader separately and recovers a 1,230,688-byte
buffer. Its static report explicitly records `scope: embedded-loader`; this is
not a claim that all the concatenated script sections can run as one program.

`context_dependencies` records retained VM array references. Original table
identity, shared open cells and real helper calls are retained rather than
inventing equivalents from truncated table strings. `complete_source_recovery`
remains false; labels/gotos and scratch/context references remain analysis
notation. Full SSA, self-modifying handlers, unresolved branch targets and
general compression-variant devirtualization remain unfinished.

Machine-readable local evidence: `validation-v6/lift_summary.json`,
`validation-v6/lifted/lift_report.json`, and the per-run runtime reports. Sample
captures are excluded from the source release; the release includes the tests.

The following sections preserve the historical v5 results.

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
