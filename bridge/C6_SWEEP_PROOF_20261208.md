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

## Official gate state: C6 --mainnet exit 1 (23 hits remain)

**RULING REQUESTED (Flux):** extend ALLOW_PREFIX to these 7 enumerated operational testnet-lane scripts (exact paths, no wildcards — consistent with the ratified principle). The 'exactly four' boundary was based on the truncated census; the true operational-lane set is 11. Guard test scripts/test_c6_guard_armed.py allowlisted under the gate's own documented principle (test files that NAME banned strings to ban them, like the gate self-allowlist). On your extension ruling the sweep flips C6 --mainnet to exit 0.

## Miniapp parallel census (queue #3): CLEAN

`tanda-miniapp` C6 v2 --mainnet: **exit 0, 106 shipped files scanned, 0 hits.** No 29-site legacy Sepolia/4801 in the shipped surface — already mainnet-clean, not launch-blocking.
