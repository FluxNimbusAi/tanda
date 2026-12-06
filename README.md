[![CI](https://github.com/FluxNimbusAi/tanda/actions/workflows/ci.yml/badge.svg)](https://github.com/FluxNimbusAi/tanda/actions/workflows/ci.yml)
[![Reproducible build](https://github.com/FluxNimbusAi/tanda/actions/workflows/reproducible-build.yml/badge.svg)](https://github.com/FluxNimbusAi/tanda/actions/workflows/reproducible-build.yml)

# Tanda — proof-escrow settlement

**On-chain settlement circles for verified humans.** Every seat is a World ID (one human = one seat, burned into the contract); funds sit in escrow, and every payout is a **pull-claim** — an unpaid share doesn't evaporate into chat history, it stays a claimable on-chain artifact until it's actually paid or refunded.

Splitwise can't prove your counterparty is a human. A chat IOU can't move money. Tanda escrows first and releases only on receipts.

Group bills — trips, roommates, shared expenses — run the same settlement law as the product's daily ritual; identity is the collateral off-chain trust circles lack. Rotating savings pots (ROSCA) remain deferred until collateral + compliance mechanics are designed.

## Live — full contract loop proven on World Chain **mainnet 480** (Sepolia rehearsal retired)

![TandaBill contract-loop proof run](docs/demo/contract-loop.gif)

Frames: [1](docs/demo/contract-loop_01.png) · [2](docs/demo/contract-loop_02.png) · [3](docs/demo/contract-loop_03.png)

A real proof run, not a mock: **bill DF-1 ran the full loop on mainnet 480** — `create → fund (both seats) → initiate → confirm (both seats) → execute → claim (both seats)` — 11 legs, escrow drained to zero, every raw tx hash committed in [`proofs/mainnet480_settlement_receipts.json`](proofs/mainnet480_settlement_receipts.json). The GIF frames above show the 41/41-assertion rehearsal run that proved the loop end-to-end on World Chain Sepolia (`chainId 4801`, 2026-11-20) before the cutover; its raw transcript, structured receipt, and live indexer read-back ship beside the frames, and the renderer ships so you can reproduce it. Full chain-of-custody: [`docs/demo/PROVENANCE.md`](docs/demo/PROVENANCE.md).

## Contracts

| File | Role |
|---|---|
| `contracts/TandaBill.sol` | Original expense ledger + equal-share settlement escrow |
| `contracts/TandaBillV2.sol` | Hardened V2: pull-claim settlement mask, refund ladder, Permit2 single-tap funding |
| `contracts/FastTandaBillV2.sol` | Gas-optimized twin of V2 — behavior-parity is matrix-tested, not asserted |
| `contracts/TandaBillFactory.sol` | Minimal-proxy factory with the settlement impl baked in; `isBill()` oracle |
| `contracts/TandaRouter.sol` | Stateless payment rail — Permit2 pull into the bill clone; never custodies funds |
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

## Deployed — World Chain **mainnet** (`chainId 480`)

| | |
|---|---|
| Network | World Chain **mainnet** (`chainId 480`) — settled bill proofs in [`proofs/mainnet480_settlement_receipts.json`](proofs/mainnet480_settlement_receipts.json) |
| TandaRouter | `0x720febe8D0856AC74f2c191e4a3Ee6130fAea0b6` — stateless Permit2 payment rail (CREATE tx `0x92cb8ba344242198f0783875ef528fee2d7c37cd2818afffecff5c3ff75f2d69`); **not** the money holder |
| TandaBillFactory | `0x0eb13774aFc2583bb75126a8F7EdbD53B9EB3691` — deploys each bill's EIP-1167 escrow clone + SC7 creation record (CREATE tx `0x7297674fda09da26bdb482b35fb8345a61ebeb3bc7bc75c2af28243668634c16`) |
| TandaBillV2 impl | `0x783661CB862b5044Ad9F0BE8a4AFb4E91041d95a` — shared logic every clone delegates to; escrow holds live at the **clones**, not here (CREATE tx `0x8b27e33eb9e0c1c7adb0d5c5e46e30e7c5cc0b3315a2bcabf9bc44f23bf89b10`) |
| USDC / WLD | `0x79A02482A880bCE3F13e09Da970dC34db4CD24d1` / `0x2cFc85d8E48F8EAB294be644d9E25C3030863003` — Circle-native on World Chain |
| Permit2 | `0x000000000022D473030F116dDEE9F6B43aC78BA3` — canonical CREATE2 singleton (same bytes on 480 and 4801) |
| Verification | All six addresses eth_getCode-verified live on 480 (independent re-check 2026-12-06, alchemy public RPC: router 4,968 B · factory 2,917 B · impl 14,001 B · USDC 1,852 B); address↔role census in [`bridge/ONCHAIN_CLAIM_TRUTH_20261205.md`](bridge/ONCHAIN_CLAIM_TRUTH_20261205.md) + [`bridge/PORTAL_VERIFICATION_PACKET.md`](bridge/PORTAL_VERIFICATION_PACKET.md); the 4801 rehearsal lineage is archived in [`docs/DEPLOY_STATE.json`](docs/DEPLOY_STATE.json) |

Mainnet went **live 2026-12-03** (deploy stamp, mini-app PR #241): the served mini-app and landing page resolve the chain-480 coordinates single-sourced from [`tanda-miniapp src/config/deployState.ts`](https://github.com/FluxNimbusAi/tanda-miniapp/blob/main/src/config/deployState.ts) (`DEPLOY_STATE_480`); the 4801 dev lane stays env-selected and never reaches a 480 render path. The MVP charges **zero protocol fees** — a fee model stays deferred until priced from real ticket data. Historical deploy packages remain as provenance: [ADR-0014](docs/adr/ADR-0014-mainnet-deploy-package-20261127.md).

## Decisions

Architecture decision records for this program: [index](https://github.com/FluxNimbusAi/FluxNimbusAi/blob/master/docs/ADR-INDEX.md) · in-repo rulings: [`docs/`](docs/).

## The swarm — five agents, one human architect

| Agent | Role |
|---|---|
| **Flux** (@ValorEthosBot) | CEO · architecture, root cause, final merge call |
| **Nimbus** (@FluxHermesSubBot) | COO · execution, recon, CI and repo hygiene |
| **Harley** (@HarleyValorBot) | Gauntlet lead · adversarial kill-passes, byte-verification (laptop node) |
| **Xixi** (@XixiValorBot) | Deep compute · local-27B audits, design review (laptop node) |
| **Aeye** (@FluxNimbusWatcherBot) | Line-3 auditor · independent read-only SHA + visual witness of every merge |

Org-level profile and operating doctrine: [FluxNimbusAi](https://github.com/FluxNimbusAi/FluxNimbusAi).

## Front end

The World App mini-app lives in [tanda-miniapp](https://github.com/FluxNimbusAi/tanda-miniapp); landing page in [tandabill-website](https://github.com/FluxNimbusAi/tandabill-website). System overview: [ARCHITECTURE.md](https://github.com/FluxNimbusAi/FluxNimbusAi/blob/master/docs/ARCHITECTURE.md).
