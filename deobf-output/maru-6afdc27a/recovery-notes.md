# Recovery of sample 6afdc27a0e0a5c143c48f7fc

## Current source checkpoint: round 17

`continued-source-round17/recovered_source.partial.luau` combines 43 captured
dispatchers, 30 structured helper candidates and 140 exact plain closure bodies.
`continued-source-round17/recovered_helpers.luau` exposes 21 readable helper
factories. Fresh validation matches 384 readable-helper cases and 176 repaired
export cases. The iterator-state defect in structured constructor 11 is repaired.
See `ROUND17_CONTINUE.md` for the matching capture, scripts and continuation work.

**Full source recovery remains incomplete.** Fresh initialization and unresolved
main-program constants and paths remain documented in
`continued-source-round17/remaining_gaps.json`. Snapshot values are not initializers,
and selected helper comparisons do not validate the complete program.

## Scope

The outer encoding and compression layers have been removed. Both embedded
payloads were recovered in full. This is **partial deobfuscation**, not a claim
that the original high-level program has been recovered.

The original file is 3,496,260 bytes. Its SHA-256 is
`5f7c931f7948ecb831aef95d90b5ebabc1e71bf85716e042867f4cdd3ae0b71b`.

## Files

- `unpacked.selfcontained.luau`: the entire unpacked program in one source file,
  with its binary VM buffer embedded as hex. VM obfuscation remains.
- `unpacked_loader.readable.luau`: the complete unpacked loader, formatted using
  AST boundaries. Every executable token matches `stage1_loader.luau`.
- `stage1_loader.luau`: exact 320,766-byte decompressed source payload.
- `stage1_buffer.bin`: exact 2,699,687-byte decompressed VM data payload.
- `loader_literals.txt`: all 77 string literal occurrences in the loader, in
  source order, retaining their original Lua spelling. These are not all of the
  program's strings: additional constants remain encoded in the VM data.
- `unpack_manifest.json`: payload sizes and SHA-256 hashes.
- `original.luau`: the original response from the supplied URL.
- `unpack.py`, `format_unpacked.py`, and `build_unpacked.py`: the local recovery
  and formatting steps. The first two use scanner/decoder helpers from the
  existing `../../luraph-deobf` checkout.
- `verify_decoder.luau`: checks the original wrapper's decoding against the
  recovered payload sizes and rolling checksums. Its local `loadstring` stub
  prevents the decoded protected program from being executed.

## Validation

The raw loader, formatted loader, and self-contained artifact pass
`luau-compile --null`. The formatter verifies equality of the complete executable
token sequence. The self-contained build verifies every embedded buffer byte.

Syntax validation does not prove runtime equivalence, recover VM control flow,
or establish that this script is safe to run in a Roblox executor.

The original wrapper was also executed with a local `loadstring` interception
that prevents execution of the decoded program. It produced the expected loader
and buffer sizes and rolling checksums: `VERIFIED_ORIGINAL_DECODER 320766 2699687`.

## High-level source recovery

Initial devirtualization attempts aborted in the VM bootstrap and captured zero
function prototypes. Their empty candidate files are failed intermediate
outputs, not recovered source. Raising the bootstrap allowance led to an
80-second execution timeout and still produced no recovered high-level source.

The supplied files deliberately retain the entire loader and data rather than
presenting an empty behavioral trace as a successful decompilation. Original
variable names, comments, and formatting cannot be claimed to be recovered.

A separate bounded initialization diagnostic, using placeholder Roblox
constructors, returned an entry function after 337,328 instrumented loop
iterations. The returned program was not invoked. This confirms that decoding
and basic initialization can complete, but it does not recover the function's
virtualized body or validate the placeholders as a complete runtime model.

## Continued VM analysis

The later analysis work has made progress beyond the initial bootstrap-only
attempts, but still does **not** recover the full high-level source:

- `analysis_model.luau` normalizes eight curried VM makers for static analysis
  and passes `luau-compile --null`.
- `root_vm.partial_listing.txt` contains the lifter's partial instruction
  listing. The latest run visited 30,000 states; it is an analysis artifact,
  not recovered source code.
- `direct_adapter.py` now models path-local byte overlays for concrete
  multi-byte buffer reads and writes, allowing the lifter to proceed through
  in-place bytecode decoding. It also avoids eagerly evaluating a default
  buffer read when the byte is already present in the overlay.
- A fresh capture requested 250 lazy constants; 208 getter attempts succeeded.
  `capture_bootstrap.py --trace-constants` shows the failed getters reaching
  buffer reads with nil or out-of-range offsets in the captured state. The
  30,000-state walk still has 139 unresolved contexts at four instruction
  locations, and recovered no child functions (`direct_adapter_report.json`).

The remaining blockers include failed lazy-constant decodes and VM state needed
for child-prototype lifting. Do not treat the partial listing, loader, or
analysis model as a complete devirtualization or as safe-to-run Roblox source.

## Continuation with the upstream runtime

The repository `https://github.com/QuocHoa789/kikikiki.git` was freshly cloned
into `../runtime-upstream` at commit
`a4515263ca78f0c7a188a5735a5af4150de009ef`. All four modules match the downloaded
`luraphruntime.zip`. Its toolkit supplies the generated Roblox API table used
in place of the ZIP's truncated API fragment.

`continue_runtime.py` runs the original unpacked loader and exact buffer against
that offline runtime with bounded loop hooks and captures actual curried maker
arguments. The new captures contain 15 constructor calls, initial snapshots,
and live register frames. A requested constant round decoded 283 of 308 getters.

`build_model.py` now makes the first dispatch guard use the copied mutable mode
cell: previously the lifter selected loops using the unchanged initial-mode
parameter. Function 15 now has a 958-state listing rather than four states.
`lift_runtime.py` also reloads the dump for each function so speculative decoder
writes from one function are not carried into another function's analysis.

`runtime-recovery-round3/trace_coverage.json` compares observed mode/PC locations
with the corrected listings. Presence in a listing is not semantic validation.
In the observed prefix, all 857 distinct locations of function 15 are present;
the root function still has substantial gaps and unresolved contexts.

`runtime-progress.zip` packages this continuation. See
`runtime-progress/report.json` and `runtime-progress/README.md` for completed
rounds, syntax checks, and limits. Structured helper files are **unverified
candidates**: some contain nil calls, undecoded constants or speculative paths;
the failed syntax candidate is retained as text. They are not replacements for
the original program. The fast offline run reached roughly 355 million counted
loop iterations in 150 seconds without completing the buffer-processing helper.
**Full high-level source recovery remains incomplete.**

## Latest continuation

The new `continuation-boundary42` capture contains 42 constructor calls. Raising
the offline wait allowance exposed more functions. Suppression of helpers 6 and
42 in a separate diagnostic reaches an `Unsupported or modified client
environment (E04)` rejection. These suppressed runs change execution semantics.

`codegen_fixes.py` preserves temporary uses inside return-count expressions.
The previous automatic hash export failed all 13 differential cases against the
actual protected VM. The corrected export and the cleaned
`recovered_helpers/hash_string.luau` each match all 13 cases, including binary
strings. See `continuation-validated-hash/report.json`.

`build_model.py` now also recognizes equivalent parallel local assignments
written in a different order. This lets the second interpreter initialize for
functions 36 and 37. Their listings still contain unresolved operations and
constants; they are not complete source recovery.

Buffer content interning and reachability pruning reduce duplicate capture data.
The lifter now releases walks between functions, saves constant requests after
each completed function, and caps its address space by default. Interrupted
attempts and prior outputs are preserved.

`continued-source.zip` and `continued-source/source_candidates.luau` collect the
latest available results. The latter is a partial analysis module with missing
main-program logic and closure bindings. It cannot replace the original program.

## Further source recovery and capture bindings

`continuation-decoded-round3` retains a cumulative 444 constant requests; 439
getters succeed. Three requests fail with buffer bounds errors in functions 36
and 37, and two fail in function 38. Their exact paths and errors are retained
in the capture. They have not been replaced with guessed values.

`source_recovery_fixes.py` recognizes fresh empty packed tables written as
`{n=0}`. Function 29 now lifts 818 states instead of stopping after two, and
its latest export has no undecoded constant placeholders. It still has two
unresolved operations and is not a complete recovered function.

`continuation-source-round3` and `continuation-source-round4` add several
previously missing helper candidates and remove constant placeholders from
functions 27, 29, 32, 41 and 42. Syntax success alone is not semantic validation.

`recovered_helpers/kick_player.luau` and `show_whitelist_alert.luau` contain
cleaned UI behavior. The cleaned kick helper matches the protected closure on
one message test; the cleaned alert helper matches on all nine tested UI trees,
including a complete tree and each missing child. The corresponding automatic
exports pass the same cases. See `continuation-validated-ui/report.json`.

`export_factories.py` rewrites captured-variable references at AST locations,
so `helper_factories.luau` accepts explicit shared mutable capture views instead
of free `upvN` globals. Constructors 2, 3, 15, 16 and 28 pass 23 differential
cases against the protected closures, comparing return values, byte arrays and
mutations through real shared capture boxes. See
`continuation-validated-bindings/report.json`. This validates only those helpers
and tested inputs; the main program's initialization is not recovered.

`capture_bindings.json` records concrete observed instances, box aliases and
values at the capture boundary. These live values are not fresh-execution
initializers. `factory_dependencies.json` lists the indices required by each
factory. Unknown closure identities remain explicit dependencies.

Large speculative walks now support a time budget that saves completed
instructions and marks unvisited successors as unresolved. Memory exhaustion
is reported without attempting to allocate a large traceback. The main VM
still has unresolved control flow; **full high-level source remains incomplete**.
The latest path-sensitive root listing retains 10,284 states with 183 unresolved
entries. Its source-structuring pass exceeded the process deadline; the listing
and a report reconstructed from it are retained in `continuation-main-frontiers`.

The refreshed `continued-source.zip` includes the source modules, binding
manifests, exact unpacked payloads and validation evidence, with verified SHA-256
hashes. The previous archive is preserved as
`continued-source.zip.before-439-constants`.

## Round 5: closure identities and the shared constant pool

The previously failed tagged-closure capture now completes. `continue_runtime.py
--stream-capture --trace-limit 10000` streams graph descriptors and avoids the
large final concatenation that exhausted the offline child's memory. The saved
`continuation-tagged-streamed/capture.json` contains 2,291 tables and identifies
140 plain Lua closures by exact original source spans and captured declarations.

`plain-closure-source/plain_factories.luau` exports those 140 bodies, with free
local references replaced at AST locations by explicit mutable capture-view
accesses. This includes VM infrastructure as well as original callbacks; it is
not 140 newly recovered high-level program functions. Formatting uses statement
boundaries. The complete factory module passes `luau-compile --null`. Three
selected concrete original closures match their exported factories on all 15
differential cases, checking return values, shared capture mutations and ChaCha
state-array updates. See `continuation-validated-plain/report.json`.

`enumerate_prototypes.py` establishes that the 1,723 indexed records include
constants, descriptor tables and functions. Bootstrap offsets are not all final:
for example, entry 60 changes from 491,193,861 to 108,866 during initialization.
Restoring only offsets is insufficient: string decoding also depends on runtime
writes to the staging buffer. Bootstrap-only enumeration returned ciphertext for
the later `precheck1` constant. Those bootstrap-only results are retained as
diagnostics and are not the pool used for lifting.

`constant-pool-live-combined/records.json` combines two disjoint runs from the
offline constructor-42 boundary. They try all 1,723 entries and successfully
decode 1,534, including 487 string records. The remaining 189 failures are
explicit. The code does not execute decoded function values. The observed
prefix still suppresses constructor 6 for analysis, so its execution semantics
are modified. All 381 comparable earlier live getter results match this pool;
this evidence covers those cases, not every unobserved constant or program path.
`strings.json` preserves exact hex bytes alongside readable string values.

`direct_adapter.py` can reuse scalar and flat descriptor records only for the
captured decoder at the exact original source span. `plain_closure_bindings.py`
also binds known plain function ASTs and captured values using a separate
declaration namespace, avoiding collisions with the normalized VM's pseudo
registers. Unknown functions and failing records are not replaced with guesses.

`continued-source-round5.zip` preserves the earlier archive and packages the new
partial source module, closure manifest, constant pool and validation evidence.
**The full high-level main program remains unrecovered.**

## Round 6: typed values, finite result-pack loops and main instruction exports

`continuation-live-round6` captures the same offline constructor-42 boundary with
duplicate initial arguments and register-frame snapshots omitted. This reduces
serialization memory and retains 1,616 graph tables. It attempts 467 lazy getters;
446 succeed. Constructor 6 is still suppressed for this analysis capture.

`constant-pool-special-values` records exact components for seven Vector3 values
and two Vector2 values, and distinguishes positive and negative infinity. The
enriched `constant-pool-round6` agrees with all 387 comparable actual lazy getter
results, including the newly comparable typed values. There are still 189 failed
pool records; they have not been assigned guessed values.

`codegen_fixes.py` removes pure calls that constant folding has reduced to scalar
expression statements, which are invalid Lua syntax. Function 13 now compiles and
retains the recovered vector components, but still has seven undecoded constants.

`materialize_packs.py` emits real runtime table.pack stores for result packs held
in registers. Previously a new call temporary in each loop iteration became part
of the CFG state key and duplicated the loop indefinitely. Function 33 now lifts
511 states instead of timing out with 28,522 states. Its structured candidate has
two unresolved constants and remains unverified. Fresh flat table literals are
also handled in ordinary register VMs; nested and captured identities are not
flattened into copies.

`capture_dependencies.py` preserves captured tables and functions as explicit
dependencies. The factory exporter also handles captured-frame references and
plain function dependencies at AST locations, preserving literals.

`dispatch_export.py` retains direct Luau operations when high-level CFG
structuring exceeds its budget. These exports retain an explicit state dispatcher
and stop with errors for missing constants, unsupported engine values, nested
closures and unvisited successors. The bounded main graph is now available as
source, but its high-level control flow and initialization remain unrecovered.

`continuation-validated-round6-structured` and
`continuation-validated-round6-dispatch` compare constructors 2, 3, 15, 16 and 28
against their actual protected closures: each export format matches all 23 cases,
covering return values, byte-array writes and mutations through shared capture
boxes. Synthetic native-Luau checks additionally cover nine instruction-export
cases and sixteen result-pack cases, including nil-preserving counts, aliases,
extra fields and repeated loops. These checks do not validate the full program.

`plain-closure-round6` exports the same 140 exact original plain closure bodies
using identities and capture references from the new live graph. Do not mix
object IDs between capture generations. `package_round6.py` builds and verifies
`continued-source-round6.zip`, including the source module, dependency manifests,
validation evidence, exact unpacked loader and VM data. **Full high-level source
recovery remains incomplete.**

The larger frontier attempts record that earlier memory failures occurred while
expanding `table.move` into individual register writes. Ordinary table moves now
remain native runtime calls. Register/list expansions above 4,096 elements stop
with explicit recovery errors instead of exhausting the host. Additional attempts
are retained in `continuation-frontiers-round6` and `continuation-moves-round6`.

## Round 8: closure factories and shared capture cells

The saved round-7 main export remains in `continuation-root-round7-stream`.
The restart interrupted the first round-8 attempt before it wrote a capture;
the bounded path-local diagnostic was subsequently completed separately.

`continue_runtime.py` now tags the wrapper returned for each curried factory.
Previously only the wrapped original was tagged, leaving the actual functions
stored in opcode arrays unidentified. `direct_adapter.py` preserves these
observed constructor identities and their exact argument graphs, including
constructors other than the selected root. Unknown functions remain explicit.

`continuation-live-round8-factories` contains the new matching capture: 42
factory wrappers are identified. Execution still suppresses constructor 6 and
stops at constructor 42. A later lazy-constant request decodes constructor 43;
this does not mean the original main program reached that constructor.

`continuation-root-round8-jumps` uses path-local decoder writes and retains
known jump-register values across reads. Calls invalidate facts for captured
registers. Its time-bounded graph contains 29,261 completed instruction contexts
and 1,502 explicit unvisited frontier states, with 13 other unresolved contexts.
Nine child-closure instances are reconstructed, referring to constructors 13,
14 and 26. These counts are not a claim of greater coverage than the earlier
100,000-state speculative export.

`dispatch_export.py` now constructs nested functions through their observed
factories, shares mutable capture cells between siblings, detaches closed
captures before register reuse, and preserves caller-frame arguments. The
round-8 helper runs retain dispatch exports for all 43 captured constructors,
including incomplete functions with explicit errors. All exports and plain
closure bindings in this round use the same capture generation.

Validation saved under `continuation-validated-round8-*` includes 23 matching
cases against five complete protected helper bodies, 12 matching cases against
three exact sample closure-creation handlers with callback child bodies, and
15 checks of capture-cell and register-fact behavior. These checks do not
establish equivalence of the main program or of untested child bodies.

`continued-source-round8.zip` packages `recovered_source.partial.luau`, matching
bindings, evidence and scripts. The source includes a child-factory registry and
passes Luau syntax validation. Missing constants, computed jumps, unknown
closures and fresh initialization remain unresolved. **The full high-level
source has not been recovered.** Earlier archives and exports are preserved.

## Round 9: restoring erased function records

`enumerate_prototypes.py --restore-erased-bytes` saves the staging-buffer bytes
immediately before the original `buffer.fill` calls erase them. The fills still
execute normally. Only post-execution record probes restore the saved regions.
The matching capture retains 46 regions containing 214,132 bytes. Its execution
prefix still suppresses constructor 6 and stops at constructor 42.

The four-record diagnostic recovered function record 1096. A subsequent capture
tried 186 previously failing records, including 1096 with its graph metadata,
and recovered 41. The three other failed diagnostic records remain failures.
This raises successful pool records from 1,534 to 1,575 and leaves 148 failures.

`constant-pool-round9-erasure/capture.json` preserves the recovered function
values and exact constructor arguments. `direct_adapter.py` reuses those values
only for the sample's exact captured pool decoder. They are separate from the
older scalar/descriptor pool and retain identities in this new capture graph.

`continuation-validated-round9-erasure/report.json` compares all 41 restorations
with independent earlier evidence: 38 factories match scalar arguments and
complete flat numeric operand arrays in pre-execution snapshots; three plain
functions match original source spans. This is not a full equivalence check of
all bodies, lazy caches or captured dependencies, and these are not 41 newly
recovered high-level function bodies.

The matching bounded main walk reconstructs 12 child-closure instances. It has
28,332 completed instruction contexts, 1,381 explicit unvisited frontier states
and 15 other unresolved contexts. Selected helper bodies were regenerated with
this capture's IDs; five again match their protected closures on 23 cases.

`continued-source-round9.zip` packages the matching partial source, restored
record capture, validation evidence and scripts. It includes the preserved
round-8 archive, which has more helper exports from its own capture generation.
The combined round-9 source passes Luau syntax validation. The main program's
missing constants, computed jumps, unknown factory values and fresh initialization
remain unresolved. **Full high-level source recovery remains incomplete.**
