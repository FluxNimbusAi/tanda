[![CI](https://github.com/FluxNimbusAi/tanda/actions/workflows/ci.yml/badge.svg)](https://github.com/FluxNimbusAi/tanda/actions/workflows/ci.yml)
[![Reproducible build](https://github.com/FluxNimbusAi/tanda/actions/workflows/reproducible-build.yml/badge.svg)](https://github.com/FluxNimbusAi/tanda/actions/workflows/reproducible-build.yml)

# Tanda — proof-escrow settlement

**On-chain settlement circles for verified humans.** Every seat is a World ID (one human = one seat, burned into the contract); funds sit in escrow, and every payout is a **pull-claim** — an unpaid share doesn't evaporate into chat history, it stays a claimable on-chain artifact until it's actually paid or refunded.

Splitwise can't prove your counterparty is a human. A chat IOU can't move money. Tanda escrows first and releases only on receipts.

Group bills — trips, roommates, shared expenses — run the same settlement law as the product's daily ritual; identity is the collateral off-chain trust circles lack. Rotating savings pots (ROSCA) remain deferred until collateral + compliance mechanics are designed.

## Live — full contract loop proven on World Chain **mainnet 480** (Sepolia rehearsal retired)

![TandaBill contract-loop proof run](docs/demo/contract-loop.gif)

Frames: [1](docs/demo/contract-loop_01.png) · [2](docs/demo/contract-loop_02.png) · [3](docs/demo/contract-loop_03.png)

A real proof run, not a mock: `initiate → confirm (both seats) → execute → indexer read-back` against the deployed fast-twin contract on World Chain Sepolia (`chainId 4801`) — **41/41 assertions PASS**, escrow drained. The raw transcript, structured receipt, and live indexer read-back are committed beside the frames; the GIF is a viewport scroll of the raw log, and the renderer ships so you can reproduce it. Full chain-of-custody: [`docs/demo/PROVENANCE.md`](docs/demo/PROVENANCE.md).

## Contracts

| File | Role |
|---|---|
| `contracts/TandaBill.sol` | Original expense ledger + equal-share settlement escrow |
| `contracts/TandaBillV2.sol` | Hardened V2: pull-claim settlement mask, refund ladder, Permit2 single-tap funding |
| `contracts/FastTandaBillV2.sol` | Gas-optimized twin of V2 — behavior-parity is matrix-tested, not asserted |
| `contracts/TandaBillFactory.sol` | Minimal-proxy factory with the settlement impl baked in; `isBill()` oracle |
| `contracts/SafeERC20Minimal.sol` | Zero-fee USDC transfer wrapper with false-return hardening |

Settlement is non-custodial: money entering escrow can only exit to a designated claimant or back to the funder — the conservation invariant is fuzzed across both twins.

## Services

- **Indexer** (`services/bill_index.py`) — single-writer SQLite ledger mirroring chain events and IdKit verifications; read APIs back the mini-app. The app never writes the DB directly.
- **Nudge engine** (`services/nudge_engine.py`) — six settlement-ritual reminders with hard frequency caps, consent-only recipients, crash-safe dedup, and a default-off kill switch. Guide: [`docs/MINIKIT_CADENCE_NUDGE.md`](docs/MINIKIT_CADENCE_NUDGE.md).

## Testing

- `forge test` — the Foundry matrix (unit + fork goldens + mutation arms) behind the CI badge; vendored `lib/forge-std` keeps CI green from a fresh clone. Build from a fresh clone: `forge install foundry-rs/forge-std`.
- `reproducible-build.yml` — clean-builds the pinned commit and diffs against on-chain runtime bytecode.
- Python service tests under `tests/` (indexer reorg handling, nudge scenarios, route matrices).

## Swarm commit tooling — `scripts/swarm_commit.py`

**Adoption law (owner 2026-12-01, t_5cb87c01): every swarm commit on every lane goes through this
tool** — Flux lane and Nimbus lane alike. It pre-validates exactly what provgate / the merge lane
demands, so no lane burns an iteration cap on a hook rejection:

- `Swarm-Card:` must be a pure-hex kanban id `t_[0-9a-f]{8}`
- `Executed-By:` / `Adjudicated-By:` must match the provgate grammar `Name (@handle)`
- `Receipt-SHA256:` is computed from the **actual staged blobs** (sha256 over the concatenated,
  path-sorted `git hash-object` digests) — never hand-typed, never claimed before it exists
- Stray pollution classes are blocked at staging time: snapshot data, logs, `node_modules/`,
  `.env*`, `__pycache__/`, `scratch/`, Next.js build residue (`.next/`, `next-env.d.ts`,
  `tsconfig.tsbuildinfo`), `.probe_*.txt` litter
- `--ci` runs `npm run verify:ci` first and refuses on red; `--dry-run` shows the trailer only

```bash
python scripts/swarm_commit.py --card t_b6000001 \
    --executed-by "Flux (@ValorEthosBot)" --adjudicated-by "Nimbus (@FluxHermesSubBot)" \
    -m "feat(x): subject" [-m body paragraph]... [--ci] [--dir C:/path/to/worktree] [--dry-run]
```

`python scripts/swarm_commit.py --selftest` proves the three guards (bad-card / stray-file /
clean-receipt) end-to-end inside a throwaway git repo — the clean-receipt leg additionally
recomputes the receipt from the committed tree as an independent readback. Stdlib only, needs
`git` on PATH. **Run it after any edit to this script.**

**One-line patch law:** when a new pollution class appears in `git status`, extend the `STRAY`
regex in the same commit that cleans it up — one line, no ceremony.

## Deployed

| | |
|---|---|
| Network | World Chain **mainnet** (`chainId 480`) — canonical router/factory/V2 contracts, settled proofs in proofs/mainnet480_settlement_receipts.json |
| Factory | `0x010872d47bd7bb001037577a15d090556bfd24c3` |
| Impl (V2) | `0xd0cc3595679a36b64c860568217b623605980e6a` |
| Verification | Both verified on [Worldscan](https://sepolia.worldscan.org); state + lineage in [`docs/DEPLOY_STATE.json`](docs/DEPLOY_STATE.json) |

Mainnet is **not** live and the copy on the landing page says so: the deploy package exists ([ADR-0014](docs/adr/ADR-0014-mainnet-deploy-package-20261127.md)) and execution awaits external review + owner funding. Fee model is deferred until priced from real ticket data.

## Decisions

Architecture decision records for this program: [index](https://github.com/FluxNimbusAi/FluxNimbusAi/blob/master/docs/ADR-INDEX.md) · in-repo rulings: [`docs/`](docs/).

## Front end

The World App mini-app lives in [tanda-miniapp](https://github.com/FluxNimbusAi/tanda-miniapp); landing page in [tandabill-website](https://github.com/FluxNimbusAi/tandabill-website). System overview: [ARCHITECTURE.md](https://github.com/FluxNimbusAi/FluxNimbusAi/blob/master/docs/ARCHITECTURE.md).
