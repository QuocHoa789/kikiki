# Maru (Blox Fruits) — Luraph deobfuscation, source-recovery checkpoint

Sample key: `6afdc27a0e0a5c143c48f7fc`
Source: `https://key-system-not7.onrender.com/api/files/raw/6afdc27a0e0a5c143c48f7fc`
Original size: 3,496,260 bytes
Original SHA-256: `5f7c931f7948ecb831aef95d90b5ebabc1e71bf85716e042867f4cdd3ae0b71b`

The script is a Roblox **Blox Fruits** cheat/auto-farm hub ("Maru") protected with
**Luraph** (v14-style deserialization VM). The outer encoding and compression
layers were removed and both embedded payloads were recovered in full; the VM
obfuscation and the high-level program are only **partially** recovered.

> **Status: partial source recovery.** This is the latest packaged checkpoint
> (round 17). Complete high-level source recovery, fresh program
> initialization and runtime equivalence are **not** claimed. See
> `report.json` and `remaining_gaps.json` for the explicit limitations.

## Contents

| File | Description |
|---|---|
| `continued-source-round17.zip` | Verified archive (47 MB, 453 files): combined source, helpers, dispatchers, matching capture, analysis scripts, validation evidence and a SHA-256 manifest |
| `continued-source-round17.zip.sha256` | Archive checksum |
| `recovered_helpers.luau` | 21 readable helper factories (384 fresh differential comparisons matched) |
| `helper_factories.luau` | Helper factory source used by the combined export |
| `report.json` | Round-17 machine-readable report |
| `remaining_gaps.json` | Documented unrecovered constants, paths and initialization gaps |
| `round17-continue.md` | What was completed this round and what remains |
| `recovery-notes.md` | Full technical notes: layers, decode chain, prototype records, VM behaviour |

The combined source is `recovered_source.partial.luau` (123,645,720 bytes) inside
the ZIP. It combines 43 captured dispatchers, 30 structured candidates, 140 exact
plain closure bodies and the 21 readable helpers, and passes Luau syntax
validation.

## Reproduce

```sh
unzip continued-source-round17.zip
sha256sum -c continued-source-round17.zip.sha256
```

Rebuilding the analysis requires the pinned upstream Luraph toolkit and Luau
tools described in `round17-continue.md`; it is not a standalone end-to-end build.
