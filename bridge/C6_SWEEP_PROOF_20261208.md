# C6 --mainnet sweep proof (tanda #358, card t_ebc742e6, Flux conditions C1/C2)

Base: tanda main 884598d434. Sweep branch: fix/c6-mainnet-sweep-358.

## C1 — bytecode proof (natspec-only, PROVEN not asserted)

forge build before/after; Solidity appends a 53-byte metadata auxdata (IPFS source-hash commitment) that legitimately changes with ANY source edit incl. comments. Functional bytecode = object minus auxdata. Comparison:

| Contract | functional bytecode | functional deployedBytecode |
|---|---|---|
| FastTandaBillV2 | IDENTICAL `002ea459092ad97f…` | IDENTICAL `8cb6a95dc7a253e1…` |
| TandaBillV2 | IDENTICAL `37662dd170a6e5b5…` | IDENTICAL `39f37eae711b3754…` |
| TandaRouter | IDENTICAL `4e2558101bf654b0…` | IDENTICAL `787b96eaaf446e35…` |
| TandaBillFactory | IDENTICAL `453b365759b1b5d9…` | IDENTICAL `601e440d83c71e9e…` |

**C1_RESULT: PASS — zero functional bytecode delta across all 4 contracts.** Only the metadata auxdata hash differs (by design).

## C2 — guard stays armed (3/3 PASS)

scripts/test_c6_guard_armed.py runs the REAL gate via subprocess on fixture trees:
```
PASS guard-armed: synthetic Sepolia in src/ UI file -> exit 1
PASS allowlist: banned string confined to the 4 operational lanes -> exit 0
PASS no-leak: UI hit fires even with allowlisted lanes present -> exit 1
C6 GUARD-ARMED SELF-TEST: 3/3 PASS
```

Synthetic Sepolia planted in a src/ UI file -> exit 1 (guard armed); confined to allowlisted lanes -> exit 0; UI hit fires even with allowlisted lanes present (no leak).

## Full census — truncation discovery + remaining scope

**The original census (#358/#359) was truncated**: the gate prints `hits[:40]`, so only 40 of 87 hits were visible. The contract rewords (5 natspec lines) + the 4 ratified operational-lane allowlist entries cleared all contract + those 4 lanes' hits. The UNTRUNCATED remainder is:

**23 hits / 7 files — all operational testnet-lane scripts in scripts/:**

- `scripts/deploy_hardened_4801.py`: lines [1, 11, 57, 59, 60, 78, 113]
- `scripts/e2e_route_matrix_probe.py`: lines [65]
- `scripts/l1b_law_rig.py`: lines [9, 33]
- `scripts/sepolia_e2e_leg23.py`: lines [2, 8, 65, 68, 85, 163, 210, 213, 240]
- `scripts/verify_prod_pair.py`: lines [37]
- `scripts/w10_e2e_probe.py`: lines [17, 49]
- `scripts/w10_userop_map.py`: lines [70]

These 7 scripts (deploy_hardened_4801, sepolia_e2e_leg23, w10_e2e_probe, w10_userop_map, e2e_route_matrix_probe, l1b_law_rig, verify_prod_pair) are the SAME class as the 4 ratified lanes — operational testnet harnesses that legitimately NAME 4801/sepolia; sweeping their refs would break them. They were hidden by the 40-line truncation.

## FINAL RESOLUTION — Flux ruling 7508782890 APPROVED, C6 --mainnet EXIT 0

Flux ratified the full 11-lane operational set (the 'exactly four' boundary was conditioned on the truncated census; condition respected, not defeated). Applied in this PR:

1. ALLOW_PREFIX extended to the 7 ruled scripts/ paths verbatim (no wildcards, no dir-level entries) + the guard test.

2. **Census-print root-cause fix**: `for h in hits[:40]` -> `for h in hits` — the gate now prints ALL hits in --mainnet mode (a guard whose census silently truncates is how Step 4 gates lie).

3. C1/C2 accepted by Flux (CI reproducible-build green corroborates C1; permanent armed-test satisfies C2).


**Official gate: `python scripts/c6_testnet_string_gate.py . --mainnet` -> EXIT 0, 27 shipped-surface files scanned, 0 hits.**

### Auditable allowlist — per-file exempted hit counts (mainnet banned set, all 11 operational lanes + guard test)

| Allowlisted lane | exempted hits |
|---|---|
| `services/bill_index.py` | 14 |
| `services/nudge_engine.py` | 7 |
| `tools/reproducible_build_check.py` | 7 |
| `scripts/contract_loop_proof_V3.py` | 19 |
| `scripts/deploy_hardened_4801.py` | 10 |
| `scripts/sepolia_e2e_leg23.py` | 13 |
| `scripts/w10_e2e_probe.py` | 2 |
| `scripts/w10_userop_map.py` | 1 |
| `scripts/e2e_route_matrix_probe.py` | 2 |
| `scripts/l1b_law_rig.py` | 2 |
| `scripts/verify_prod_pair.py` | 1 |
| `scripts/test_c6_guard_armed.py` | 9 |
| **TOTAL** | **87** |

All 11 are scripts/services/tools operational testnet harnesses that legitimately NAME 4801/sepolia; zero UI/src surfaces exempted. The 5 contract provenance natspec lines were reworded chain-neutral (C1: functional bytecode byte-identical). C2 guard-armed regression 3/3 PASS after the extension + print fix.
