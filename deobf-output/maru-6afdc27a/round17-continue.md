# Round 17 continuation

The user's goal remains full source deobfuscation. Full recovery is incomplete.
Preserve verified earlier archives and do not label the partial module as full.

## Completed this round

- Finished the saved round-16 validations and built its verified archive.
- Repaired residual iterator state in the structured backend. The old constructor
  11 candidate compiled but read undefined global U_1 because loop recognition
  dropped its iterator assignment. `structured_state_fixes.py` preserves read
  pseudo state and converts leftovers to ordinary registers before simplification.
- Generated selected corrected candidates in `continuation-structured-round17`.
  Constructors 18 and 27 remain unsuccessful structured exports; their reports
  preserve the time limit and nested-closure failure instead of inventing bodies.
- Expanded readable factories from 11 to 21. `build_readable_round17.py` combines
  the previous subset with additions and existing exact hash/UI reconstructions.
- `validate_readable_round17.py` checks the 10 added readable helpers, structured
  8/11/34 and dispatcher 11 against original protected closures: 402/402 match.
- The base 11 readable helpers were freshly revalidated using the new module:
  158/158 match. Total: 384 readable-helper cases plus 176 generated-export cases.
- `package_round17.py` verifies old input/output hashes, new analysis hashes,
  residual-global audit, combined Luau syntax, ZIP CRC and every archive hash.

## Matching generation

Capture: `continuation-probe-round15/capture.json`.
Pool: `constant-pool-round14/records.json`, as recorded in run_config files.
Exact plain closures: `plain-closure-round15` (140 bodies).
Main and dispatcher registry: verified round-16 files, not rerun in round 17.
Do not combine snapshot identities with other capture generations.

## Next useful work

The main still needs missing constants and computed successor facts; see
`continued-source-round17/remaining_gaps.json` and the main IR/report. It has
147,192 instruction contexts at 5,191 distinct sites, including 5,345 budget
frontier contexts and 69 non-budget unresolved contexts. These are not recovery
percentages. The analysis capture suppresses constructor 6 and stops at 42;
snapshot values are not fresh-execution initializers.

Constructor 17 and further complete dispatchers may allow additional readable
reconstructions with callback mutation and boundary tests. Structured constructor
18 needs a bounded structurer; 27 needs preservation of nested closures, not a
placeholder implementation. Several other helper exports have explicit errors.
Fresh program initialization and full runtime equivalence remain unproved.

## Rebuild commands

Run from this directory, with the workspace's upstream toolkit and Luau tools:

```sh
python build_readable_round17.py
python validate_readable_round17.py
python validate_bound_helpers.py --clean-source clean_helpers_round17.luau \
  --additional-clean --extended --out continuation-validated-readable-base-round17
python package_round17.py
```

`recover_structured_round17.py` writes analysis outputs only to its new output
directory. Do not rerun it into a completed directory; preserve completed reports.
The package deliberately retains unvalidated helper/dispatcher limitations.
