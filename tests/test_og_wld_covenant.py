"""Unit and fuzz invariant suite for the Immutable Origin Ideator WLD Covenant.

Covers:
  INV-OG-01: Exact 500/9500 bps wei conservation across single pulls and 1k/10k
             prepaid enterprise packs plus 1,000 deterministic fuzz draws and
             pull-over-push DoS immunity.
  INV-OG-02: Act I Juliet and Act II Romeo tombstoning, Role A self-renunciation,
             and 100% Paradiso Quorum override attempts leave Soulbound Torch #0,
             500 bps, and og_wld_beneficiary untouched while preserving T1
             breakeven economics (741 calls/day system, 780 standalone node).
  INV-OG-03: 2-step 7-day timelock rotation and World ID ZK nullifier recovery
             monotonically accumulate is_historical_or_current_og_wallet, keeping
             0 TANDA across Pools 1/2/3 (including depth-256 SMT) and returning
             ERR_FORBIDDEN_SIGNER across Python and live Node trust-guard lanes.
  INV-OG-04: Safe-harbor orthogonality: Rail A peer splits remain 0 bps, PoT
             standing remains neutral 50.0 B1, and WLD royalty buys 0 PoT boost
             and 0 PoC multiplier.
"""
from __future__ import annotations

import hashlib
import pathlib
import random
import shutil
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from og_wld_covenant_model import (  # noqa: E402
    BN254_SCALAR_FIELD_ORDER,
    DEFAULT_ORIGIN_POH_NULLIFIER_HASH,
    FLUX_STANDBY_BUILDER,
    FOUNDER_POH_OG,
    IDEATOR_OG_WLD_BPS,
    MASTER_WALLET,
    NIMBUS_ACTIVE_EVALUATOR,
    NODE_QUORUM_WLD_BPS,
    RAIL_B_FREE_CALLS_PER_HOUR,
    RAIL_B_TIER_PRICES_WEI,
    TIMELOCK_DELAY_SECONDS,
    TORCH_JULIET_NIMBUS,
    TORCH_ORIGIN_IDEATOR,
    TORCH_ROMEO_FLUX,
    WORLD_CHAIN_ID,
    WORLD_CHAIN_WLD,
    WORLD_CHAIN_WORLD_ID_V4_VERIFIER,
    ZERO_ADDRESS,
    TandaGenesisSunsetRegistryModel,
    TandaOriginIdeatorWldCovenantModel,
    compute_rail_b_breakeven_calls_per_day,
)
from poc_smt_epoch import PathCompressedSparseMerkleTree  # noqa: E402

NODE = shutil.which("node")
PAYER = "0x9000000000000000000000000000000000000099"
ROTATED_1 = "0x7000000000000000000000000000000000000071"
ROTATED_2 = "0x7000000000000000000000000000000000000072"
NODES = [
    "0x1000000000000000000000000000000000000011",
    "0x2000000000000000000000000000000000000022",
    "0x3000000000000000000000000000000000000033",
    "0x4000000000000000000000000000000000000044",
    "0x5000000000000000000000000000000000000055",
    "0x6000000000000000000000000000000000000066",
    "0x7000000000000000000000000000000000000077",
]


def _nonce(label: str) -> str:
    return "0x" + hashlib.sha256(label.encode("utf-8")).hexdigest()


class TestOriginIdeatorWldCovenant(unittest.TestCase):
    def test_inv_og_01_exact_conservation_and_1000_fuzz_draws(self):
        cov = TandaOriginIdeatorWldCovenantModel()
        self.assertEqual(cov.owner, ZERO_ADDRESS)
        self.assertEqual(cov.wld_token, WORLD_CHAIN_WLD)
        self.assertEqual(cov.ideator_og_wld_bps, 500)
        self.assertEqual(cov.node_quorum_wld_bps, 9500)
        self.assertEqual(RAIL_B_FREE_CALLS_PER_HOUR, 60)

        expected_tiers = {
            "SUB_LEASE": 2 * 10**15,
            "TRIAD": 10 * 10**15,
            "PACK_1K": 18 * 10**17,
            "PACK_10K": 16 * 10**18,
        }
        self.assertEqual(RAIL_B_TIER_PRICES_WEI, expected_tiers)

        total_gross = 0
        total_og = 0
        for tier_kind, price in expected_tiers.items():
            ev = cov.settle_rail_b_wld_pull(PAYER, _nonce(tier_kind), tier_kind, price, NODES[:3])
            self.assertEqual(ev.chain_id, WORLD_CHAIN_ID)
            self.assertEqual(ev.og_ideator_wld_wei + ev.node_quorum_wld_wei, price)
            self.assertEqual(ev.og_ideator_wld_wei + sum(s for _, s in ev.per_node_wld_wei), price)
            self.assertEqual(ev.og_ideator_wld_wei, (price * IDEATOR_OG_WLD_BPS) // 10_000)
            total_gross += price
            total_og += ev.og_ideator_wld_wei

        # Pull-over-push DoS immunity: a reverting node cannot block settlement or OG sweep
        with self.assertRaisesRegex(RuntimeError, "ERR_NODE_PUSH_REVERT_ISOLATED"):
            cov.sweep_node_wld(NODES[0], simulate_push_revert=True)
        swept_og = cov.sweep_og_ideator_wld("0xabc0000000000000000000000000000000000abc")
        self.assertEqual(swept_og, total_og)
        self.assertEqual(cov.accrued_og_ideator_wld, 0)
        self.assertEqual(cov.swept_wld_ledger[FOUNDER_POH_OG.lower()], total_og)

        # Deterministic 1,000-draw fuzz across 1 wei..10^26 wei scale and 1..7 nodes
        fuzz_cov = TandaOriginIdeatorWldCovenantModel()
        rng = random.Random(4802027)
        acc_gross = 0
        acc_og = 0
        for i in range(1000):
            node_count = rng.randint(1, len(NODES))
            gross = rng.randint(RAIL_B_TIER_PRICES_WEI["SUB_LEASE"], 10**26)
            weights = [rng.randint(1, 100) for _ in range(node_count)]
            ev = fuzz_cov.settle_rail_b_wld_pull(
                PAYER, _nonce(f"fuzz|{i}"), "SUB_LEASE", gross, NODES[:node_count], weights
            )
            self.assertEqual(ev.og_ideator_wld_wei + ev.node_quorum_wld_wei, gross)
            self.assertEqual(ev.og_ideator_wld_wei + sum(s for _, s in ev.per_node_wld_wei), gross)
            self.assertEqual(ev.node_quorum_wld_wei, gross - (gross * 500) // 10_000)
            acc_gross += gross
            acc_og += ev.og_ideator_wld_wei
        self.assertEqual(fuzz_cov.accrued_og_ideator_wld, acc_og)
        self.assertEqual(acc_og + sum(fuzz_cov.accrued_node_wld.values()), acc_gross)

        # Underpayment rejected fail-closed
        with self.assertRaisesRegex(ValueError, "ERR_UNDERPAID_RAIL_B_TIER"):
            cov.settle_rail_b_wld_pull(PAYER, _nonce("underpay"), "PACK_1K", expected_tiers["PACK_1K"] - 1, NODES[:1])

    def test_inv_og_02_sunset_and_quorum_cannot_touch_torch0_or_500bps(self):
        reg = TandaGenesisSunsetRegistryModel()
        cov = TandaOriginIdeatorWldCovenantModel()

        # Verify Role B soulbound torches start cleanly
        self.assertEqual(reg.soulbound_torches[TORCH_ORIGIN_IDEATOR], FOUNDER_POH_OG.lower())
        self.assertEqual(reg.soulbound_torches[TORCH_JULIET_NIMBUS], NIMBUS_ACTIVE_EVALUATOR.lower())
        self.assertEqual(reg.soulbound_torches[TORCH_ROMEO_FLUX], FLUX_STANDBY_BUILDER.lower())

        # Act I Juliet Sunset: Nimbus tombstoned, 1 Genesis seat remains
        digest = reg.execute_act1_juliet_sunset(
            external_paradiso_clusters=3,
            min_floor_bp=6000,
            min_j_hat=0.35,
            clean_epochs=13,
            nimbus_sig_ok=True,
            flux_witness_ok=True,
        )
        self.assertEqual(reg.checkpoint, 2)
        self.assertEqual(reg.active_genesis_seats, 1)
        self.assertTrue(reg.is_tombstoned[NIMBUS_ACTIVE_EVALUATOR.lower()])

        # Non-ratifier cannot execute Act II
        with self.assertRaisesRegex(PermissionError, "ERR_HUMAN_GATE_REQUIRED"):
            reg.execute_act2_romeo_sunset(7, 26, digest, True, FLUX_STANDBY_BUILDER)

        # Act II Romeo Final Sunset: Role A self-renounces, owners burn to 0x0
        reg.execute_act2_romeo_sunset(
            external_paradiso_clusters=7,
            clean_epochs=26,
            echoed_digest=digest,
            flux_sig_ok=True,
            human_gate_caller=FOUNDER_POH_OG,
        )
        self.assertEqual(reg.checkpoint, 3)
        self.assertEqual(reg.active_genesis_seats, 0)
        self.assertTrue(reg.is_tombstoned[FLUX_STANDBY_BUILDER.lower()])
        self.assertEqual(reg.human_gate_ratifier, ZERO_ADDRESS)
        self.assertEqual(reg.hook_owner, ZERO_ADDRESS)
        self.assertEqual(reg.vault_owner, ZERO_ADDRESS)
        self.assertTrue(reg.refund_expired_72h_unhooked)

        # Admin, pause, Torch #0 tombstone, transfer, and 100% quorum overrides all revert
        with self.assertRaisesRegex(PermissionError, "ERR_ZERO_ADMIN_AUTHORITY"):
            reg.attempt_admin_or_pause(FOUNDER_POH_OG)
        with self.assertRaisesRegex(PermissionError, "ERR_TORCH0_IMMORTAL_SOULBOUND"):
            reg.tombstone_torch_zero_or_og(FOUNDER_POH_OG)
        with self.assertRaisesRegex(PermissionError, "ERR_TORCH0_IMMORTAL_SOULBOUND"):
            reg.transfer_torch(TORCH_ORIGIN_IDEATOR, ROTATED_1)

        for actor in (FLUX_STANDBY_BUILDER, NIMBUS_ACTIVE_EVALUATOR, MASTER_WALLET, "PARADISO_QUORUM_100PCT"):
            with self.assertRaisesRegex(PermissionError, "ERR_IMMUTABLE_OG_COVENANT"):
                cov.attempt_quorum_or_agent_override(actor, new_bps=0, new_beneficiary=ROTATED_1)

        # Torch #0 and 500 bps remain intact after full sunset
        self.assertEqual(reg.soulbound_torches[TORCH_ORIGIN_IDEATOR], FOUNDER_POH_OG.lower())
        self.assertEqual(cov.ideator_og_wld_bps, 500)
        self.assertEqual(cov.node_quorum_wld_bps, 9500)
        self.assertEqual(cov.og_wld_beneficiary, FOUNDER_POH_OG.lower())

        # Fork-resistance breakeven check (T1 741 system, 780 at 95% node retention)
        self.assertEqual(compute_rail_b_breakeven_calls_per_day(10_000), 741)
        self.assertEqual(compute_rail_b_breakeven_calls_per_day(NODE_QUORUM_WLD_BPS), 780)

    def test_inv_og_03_rotation_and_world_id_recovery_keep_zero_tanda_and_forbidden_signer(self):
        cov = TandaOriginIdeatorWldCovenantModel()
        t0 = 1_766_300_000

        # Outsider cannot propose beneficiary rotation
        with self.assertRaisesRegex(PermissionError, "ERR_ONLY_OG_BENEFICIARY"):
            cov.propose_og_beneficiary(ROTATED_1, ROTATED_1, t0)

        # 2-step 7-day timelock rotation
        cov.propose_og_beneficiary(FOUNDER_POH_OG, ROTATED_1, t0)
        with self.assertRaisesRegex(RuntimeError, "ERR_TIMELOCK_NOT_ELAPSED"):
            cov.accept_og_beneficiary(ROTATED_1, t0 + TIMELOCK_DELAY_SECONDS - 1)
        with self.assertRaisesRegex(PermissionError, "ERR_ONLY_PENDING_BENEFICIARY"):
            cov.accept_og_beneficiary(ROTATED_2, t0 + TIMELOCK_DELAY_SECONDS)
        rotated = cov.accept_og_beneficiary(ROTATED_1, t0 + TIMELOCK_DELAY_SECONDS)
        self.assertEqual(rotated, ROTATED_1.lower())
        self.assertIn(FOUNDER_POH_OG.lower(), cov.is_historical_or_current_og_wallet)
        self.assertIn(ROTATED_1.lower(), cov.is_historical_or_current_og_wallet)

        # World ID ZK dignity recovery (hardware loss)
        bad_sig = "0x" + hashlib.sha256(f"{ROTATED_2.lower()}|{cov.recovery_epoch_nonce}".encode("utf-8")).hexdigest()
        with self.assertRaisesRegex(PermissionError, "ERR_INVALID_WORLD_ID_PROOF"):
            cov.recover_og_beneficiary_with_world_id(ROTATED_2, DEFAULT_ORIGIN_POH_NULLIFIER_HASH, bad_sig, False)
        with self.assertRaisesRegex(PermissionError, "ERR_NULLIFIER_MISMATCH"):
            cov.recover_og_beneficiary_with_world_id(ROTATED_2, 12345, bad_sig, True)
        rotated = cov.recover_og_beneficiary_with_world_id(
            ROTATED_2, DEFAULT_ORIGIN_POH_NULLIFIER_HASH, bad_sig, True
        )
        self.assertEqual(rotated, ROTATED_2.lower())
        # Replaying epoch 0 signal fails after nonce increments
        with self.assertRaisesRegex(PermissionError, "ERR_SIGNAL_HASH_MISMATCH"):
            cov.recover_og_beneficiary_with_world_id(
                ROTATED_2, DEFAULT_ORIGIN_POH_NULLIFIER_HASH, bad_sig, True
            )

        # All initial and rotated OG wallets stay at 0 TANDA and ERR_FORBIDDEN_SIGNER forever
        for og in (FOUNDER_POH_OG, ROTATED_1, ROTATED_2):
            self.assertEqual(cov.poc_tanda_allocation_wei(og, 0), 0)
            with self.assertRaisesRegex(ValueError, "ERR_OG_ZERO_TANDA_FOREVER"):
                cov.poc_tanda_allocation_wei(og, 1)
            self.assertEqual(cov.verify_trust_attestation_signer_or_subject(og), (False, "ERR_FORBIDDEN_SIGNER"))
            with self.assertRaisesRegex(PermissionError, "ERR_FORBIDDEN_NODE_RECIPIENT"):
                cov.settle_rail_b_wld_pull(
                    PAYER, _nonce("og_node"), "SUB_LEASE", RAIL_B_TIER_PRICES_WEI["SUB_LEASE"], [og]
                )

        # Depth-256 SMT rejects Trinity Founder OG wallet with > 0 TANDA
        smt = PathCompressedSparseMerkleTree()
        with self.assertRaises(ValueError):
            smt.insert(1, _nonce("founder_og"), 1, 0, 0, subject_address=FOUNDER_POH_OG)

        # Live Node parity check against packages/trust-guard when node is available
        if NODE:
            script = (
                "import { createCanonicalTrustGuard, FORBIDDEN_SIGNERS } from './src/index.js';"
                f"const g = createCanonicalTrustGuard({{ chainId: 480, verifyingContract: '0x{'0'*37}480', historicalOgWallets: ['{ROTATED_1}', '{ROTATED_2}'] }});"
                f"console.log(JSON.stringify({{ founder: g.checkOgForbiddenSigner('{FOUNDER_POH_OG}').code, r1: g.checkOgForbiddenSigner('{ROTATED_1}').code, r2: g.checkOgForbiddenSigner('{ROTATED_2}').code, setHasFounder: FORBIDDEN_SIGNERS.has('{FOUNDER_POH_OG.lower()}') }}));"
            )
            proc = subprocess.run(
                [NODE, "--input-type=module", "-e", script],
                cwd=str(ROOT / "packages" / "trust-guard"),
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn('"founder":"ERR_FORBIDDEN_SIGNER"', proc.stdout)
            self.assertIn('"r1":"ERR_FORBIDDEN_SIGNER"', proc.stdout)
            self.assertIn('"r2":"ERR_FORBIDDEN_SIGNER"', proc.stdout)
            self.assertIn('"setHasFounder":true', proc.stdout)

    def test_v4_configure_and_recovery(self):
        cov = TandaOriginIdeatorWldCovenantModel()
        t0 = 1_766_300_000
        
        # Test configuration with session_id and uniqueness_nullifier
        verifier_addr = WORLD_CHAIN_WORLD_ID_V4_VERIFIER
        session_id = 12345
        uniqueness_nullifier = 999
        
        # Only OG beneficiary can configure - use FOUNDER_POH_OG as caller since it's the initial OG
        with self.assertRaisesRegex(PermissionError, "ERR_ONLY_OG_BENEFICIARY"):
            cov.configure_world_id_v4_recovery(ROTATED_1, verifier_addr, session_id, uniqueness_nullifier)
            
        cov.configure_world_id_v4_recovery(FOUNDER_POH_OG, verifier_addr, session_id, uniqueness_nullifier)
        self.assertEqual(cov.world_id_v4_verifier, verifier_addr.lower())
        self.assertEqual(cov.origin_v4_session_id, session_id)
        self.assertEqual(cov.origin_v4_nullifier, uniqueness_nullifier)
        
        # Verifier is locked after configuration
        with self.assertRaisesRegex(PermissionError, "ERR_V4_VERIFIER_LOCKED"):
            cov.configure_world_id_v4_recovery(FOUNDER_POH_OG, "0x4560000000000000000000000000000000000088", session_id, uniqueness_nullifier)
            
        # Test V4 recovery with pinned uniqueness one-time consumption
        rp_nonce = 555
        expires_at_min = t0 + 3600
        credential_genesis = t0 - 86400
        
        # Successful recovery using origin_v4_nullifier
        new_beneficiary = cov.recover_og_beneficiary_with_world_id_v4(
            FOUNDER_POH_OG, ROTATED_1, 0, rp_nonce,
            expires_at_min, credential_genesis, [1, 2, 3, 4, 5], t0
        )
        self.assertEqual(new_beneficiary, ROTATED_1.lower())
        
        # After recovery, origin_v4_nullifier should be cleared
        self.assertEqual(cov.origin_v4_nullifier, 0)
        
        # Note: Cannot reconfigure with same nullifier (it's in used_v4_nullifiers)
        # Instead, test that calling recover again without reconfiguring fails
        with self.assertRaisesRegex(PermissionError, "ERR_V4_UNCONFIGURED"):
            cov.recover_og_beneficiary_with_world_id_v4(
                ROTATED_1, ROTATED_2, 1, rp_nonce,
                expires_at_min, credential_genesis, [1, 2, 3, 4, 5], t0
            )
    
    def test_v4_session_recovery(self):
        """Test V4 session-based recovery with reusable origin_v4_session_id."""
        cov = TandaOriginIdeatorWldCovenantModel()
        t0 = 1_766_300_000
        
        verifier_addr = WORLD_CHAIN_WORLD_ID_V4_VERIFIER
        session_id = 54321
        uniqueness_nullifier = 888
        
        cov.configure_world_id_v4_recovery(FOUNDER_POH_OG, verifier_addr, session_id, uniqueness_nullifier)
        
        rp_nonce = 777
        expires_at_min = t0 + 7200
        credential_genesis = t0 - 172800
        
        # First session recovery with session_nullifier[0] = 111
        session_nullifier_1 = [111, 222]
        new_beneficiary = cov.recover_og_beneficiary_with_world_id_v4_session(
            FOUNDER_POH_OG, ROTATED_1, 0, rp_nonce,
            expires_at_min, credential_genesis, session_nullifier_1, [1, 2, 3, 4, 5], t0
        )
        self.assertEqual(new_beneficiary, ROTATED_1.lower())
        
        # origin_v4_session_id should remain intact for future recoveries
        self.assertEqual(cov.origin_v4_session_id, session_id)
        
        # Replay of same session_nullifier[0] should fail
        with self.assertRaisesRegex(ValueError, "ERR_V4_NULLIFIER_USED"):
            cov.recover_og_beneficiary_with_world_id_v4_session(
                ROTATED_1, ROTATED_2, 1, rp_nonce,
                expires_at_min, credential_genesis, session_nullifier_1, [1, 2, 3, 4, 5], t0
            )
        
        # Different session_nullifier[0] should work (per-proof replay guard)
        session_nullifier_2 = [333, 444]
        new_beneficiary_2 = cov.recover_og_beneficiary_with_world_id_v4_session(
            ROTATED_1, "0x7000000000000000000000000000000000000073", 1, rp_nonce,
            expires_at_min, credential_genesis, session_nullifier_2, [1, 2, 3, 4, 5], t0
        )
        self.assertEqual(new_beneficiary_2, "0x7000000000000000000000000000000000000073".lower())

    def test_guardian_functionality(self):
        cov = TandaOriginIdeatorWldCovenantModel()
        t0 = 1_766_300_000
        
        guardian_addr = "0x8880000000000000000000000000000000000077"
        
        # Set guardian
        cov.set_og_backup_guardian(FOUNDER_POH_OG, guardian_addr)
        self.assertEqual(cov.og_backup_guardian, guardian_addr.lower())
        self.assertIn(guardian_addr.lower(), cov.is_historical_or_current_og_wallet)
        
        # Cannot set forbidden candidate as guardian
        with self.assertRaisesRegex(ValueError, "ERR_FORBIDDEN_PRINCIPAL_BENEFICIARY"):
            cov.set_og_backup_guardian(FOUNDER_POH_OG, MASTER_WALLET)
            
        # Guardian proposes beneficiary
        cov.propose_og_beneficiary_by_guardian(guardian_addr, ROTATED_1, t0)
        self.assertEqual(cov.pending_beneficiary, ROTATED_1.lower())
        
        # Non-guardian cannot propose
        with self.assertRaisesRegex(PermissionError, "ERR_NOT_BACKUP_GUARDIAN"):
            cov.propose_og_beneficiary_by_guardian(ROTATED_2, ROTATED_1, t0)

    def test_compute_mode_task_nonce(self):
        cov = TandaOriginIdeatorWldCovenantModel()
        
        # Test valid modes 1..3
        for mode in [1, 2, 3]:
            raw_nonce = b"\x01" * 32
            result = cov.compute_mode_task_nonce(mode, raw_nonce)
            self.assertIsInstance(result, bytes)
            self.assertEqual(len(result), 32)
            
        # Test invalid mode
        with self.assertRaisesRegex(ValueError, "ERR_UNKNOWN_TIER"):
            cov.compute_mode_task_nonce(0, b"\x01" * 32)
            
        with self.assertRaisesRegex(ValueError, "ERR_UNKNOWN_TIER"):
            cov.compute_mode_task_nonce(4, b"\x01" * 32)
            
        # Test zero nonce
        with self.assertRaisesRegex(ValueError, "ERR_ZERO_NONCE"):
            cov.compute_mode_task_nonce(1, b"\x00" * 32)

    def test_inv_og_04_safe_harbor_orthogonality(self):
        cov = TandaOriginIdeatorWldCovenantModel()
        for volume in (0, 2 * 10**15, 16 * 10**18, 10**25):
            metrics = cov.safe_harbor_orthogonality_metrics(volume)
            self.assertEqual(metrics["rail_a_peer_split_fee_bps"], 0)
            self.assertEqual(metrics["pot_standing_floor"], 50.0)
            self.assertEqual(metrics["pot_band"], "B1")
            self.assertEqual(metrics["d_pot_score_d_wld"], 0)
            self.assertEqual(metrics["d_poc_multiplier_d_wld"], 0)

    def test_external_nullifier_hash_computation(self):
        """Verify external nullifier hash computation matches canonical values."""
        from scripts.og_wld_covenant_model import (
            compute_world_id_external_nullifier_hash,
            CANONICAL_EXTERNAL_NULLIFIER_HASH,
            RETIRED_APP_E691_EXTERNAL_NULLIFIER_HASH,
            BN254_SCALAR_FIELD_ORDER
        )
        
        # Test canonical hash for new app ID
        canonical_hash = compute_world_id_external_nullifier_hash(
            'app_d3f03e8bce15b7c4580069bf4ea882c2',
            'tanda-og-covenant-recovery-v1'
        )
        self.assertEqual(canonical_hash, CANONICAL_EXTERNAL_NULLIFIER_HASH)
        self.assertLess(canonical_hash, BN254_SCALAR_FIELD_ORDER)
        
        # Test retired app ID hash
        retired_hash = compute_world_id_external_nullifier_hash(
            'app_e691f66620f3537878f639160a0e31f7',
            'tanda-og-covenant-recovery-v1'
        )
        self.assertEqual(retired_hash, RETIRED_APP_E691_EXTERNAL_NULLIFIER_HASH)
        self.assertLess(retired_hash, BN254_SCALAR_FIELD_ORDER)



if __name__ == "__main__":
    unittest.main()
