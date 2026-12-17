import pathlib
import sys
import unittest

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from tandanomics_v3_reconciliation_sim import (  # noqa: E402
    CANARY_HBAS,
    DEFAULT_E_FLOOR_TANDA,
    DEFAULT_F_FLOOR_TANDA_EQ,
    FOUNDER_EXCLUDED,
    POL_VAULT_CAP_TANDA,
    RIVER_VAULT_CEILING_TANDA,
    TOTAL_GENESIS_TANDA,
    TRAIN2_SOLIDITY_DEPLOY_STATUS,
    UX_TRUST_BAND_LADDER,
    adjudicate_pull_claim,
    allocate_epoch_poc_pools,
    compute_diverse_escrow_pool,
    compute_kaizen_shapley_pool,
    compute_tandasave_stewardship_pool,
    convert_commercial_fees_to_tanda_eq,
    fp_insurance_reserve_target,
    is_hard_excluded_address,
    realized_buy_and_burn_by_epoch,
    reconcile_emission_across_scales,
    run_selftest,
    simulate_tandanomics_50yr,
    step_adaptive_burn_controller,
    step_fp_insurance_fifo,
    step_oracle_free_burn_controller,
)


class TestTandaNomicsV3Reconciliation(unittest.TestCase):
    def test_supply_cap_and_hard_exclusions(self) -> None:
        self.assertEqual(TOTAL_GENESIS_TANDA, 33_000_000.0)
        self.assertEqual(RIVER_VAULT_CEILING_TANDA, 32_340_000.0)
        self.assertEqual(POL_VAULT_CAP_TANDA, 660_000.0)
        self.assertEqual(TRAIN2_SOLIDITY_DEPLOY_STATUS, "PAUSED_NO_GO")
        self.assertTrue(is_hard_excluded_address(FOUNDER_EXCLUDED))
        for hba in CANARY_HBAS:
            self.assertTrue(is_hard_excluded_address(hba.lower()))

    def test_utilization_gate_eliminates_day5_whale_capture_and_conserves_ceiling(self) -> None:
        rec = reconcile_emission_across_scales()
        self.assertGreater(rec["legacy_175bps_yr1_n5_capture_49wk_pct"], 57.5)
        self.assertLess(rec["v31_yr1_n5_vault_pct"], 0.05)
        self.assertAlmostEqual(rec["infinite_horizon_envelope_tanda"], RIVER_VAULT_CEILING_TANDA, places=6)
        for row in rec["scales"]:
            self.assertLessEqual(row["yr50_emitted_tanda"], RIVER_VAULT_CEILING_TANDA)
            self.assertGreater(row["vault_locked_remaining_tanda"], 0.0)

    def test_kaizen_shapley_rejects_unmerged_slop_and_reciprocal_trading(self) -> None:
        res = compute_kaizen_shapley_pool(
            800.0,
            [
                {"builder": "alice", "reviewers": ["carol"], "merged": True, "artifact_class": "protocol_security", "effort_units": 2.0},
                {"builder": "slop", "reviewers": ["carol"], "merged": False, "artifact_class": "docs_i18n", "effort_units": 5.0},
                {"builder": "ring_a", "reviewers": ["ring_b"], "merged": True, "artifact_class": "ux_accessibility", "effort_units": 4.0},
                {"builder": "ring_b", "reviewers": ["ring_a"], "merged": True, "artifact_class": "ux_accessibility", "effort_units": 4.0},
                {"builder": CANARY_HBAS[0], "reviewers": ["carol"], "merged": True, "artifact_class": "protocol_security", "effort_units": 2.0},
            ],
        )
        alloc = res["allocations_tanda"]
        self.assertEqual(alloc["slop"], 0.0)
        self.assertEqual(alloc["ring_a"], 0.0)
        self.assertEqual(alloc["ring_b"], 0.0)
        self.assertEqual(alloc[CANARY_HBAS[0]], 0.0)
        self.assertGreater(alloc["alice"], 0.0)
        self.assertGreater(alloc["carol"], 0.0)
        self.assertAlmostEqual(sum(alloc.values()), 800.0, places=9)

    def test_diverse_escrow_s2_component_cap_and_t5_dust_and_tandasave_flash_defense(self) -> None:
        comp_map = {f"bot_{i}": "star_cluster" for i in range(5)}
        comp_map["alice"] = "alice"
        comp_map["bob"] = "bob"
        txs = [
            {"sender": "wash1", "receiver": "wash2", "amount_usdc": 500.0, "rcr": 0.0},
            {"sender": "micro1", "receiver": "micro2", "amount_usdc": 1.0, "rcr": 1.0},
            {"sender": "alice", "receiver": "bob", "amount_usdc": 100.0, "rcr": 1.0},
        ] + [{"sender": f"bot_{i}", "receiver": "sink", "amount_usdc": 100.0, "rcr": 1.0} for i in range(5)]
        esc = compute_diverse_escrow_pool(700.0, txs, component_by_wallet=comp_map, component_cap_weight=1.0)
        self.assertEqual(esc["allocations_tanda"]["wash1"], 0.0)
        self.assertEqual(esc["allocations_tanda"]["micro1"], 0.0)
        self.assertLessEqual(
            sum(esc["allocations_tanda"][f"bot_{i}"] for i in range(5)),
            esc["allocations_tanda"]["alice"] + esc["allocations_tanda"]["bob"],
        )

        flash = [500_000.0] + [0.0] * 10_079
        steady = [100.0] * 10_080
        sav = compute_tandasave_stewardship_pool(
            500.0,
            [
                {"wallet": "flash", "balance_samples_usdc": flash, "is_poh_verified": True},
                {"wallet": "saver", "balance_samples_usdc": steady, "is_poh_verified": True},
            ],
        )
        self.assertEqual(sav["allocations_tanda"]["flash"], 0.0)
        self.assertAlmostEqual(sav["allocations_tanda"]["saver"], 500.0, places=9)

    def test_beta_dimensional_regularization_and_zero_consumer_fee(self) -> None:
        with self.assertRaises(ValueError):
            convert_commercial_fees_to_tanda_eq({"consumer_p2p": (1.0, 1.0)}, 0.10)
        conv = convert_commercial_fees_to_tanda_eq(
            {"erc8183_agent_batch": (250.0, 0.8), "b2b_mcp_api": (100.0, 1.0), "protocol_reserve_surplus": (200.0, 1.0)},
            0.10,
        )
        self.assertEqual(conv["consumer_p2p_fee_bps"], 0)
        self.assertAlmostEqual(conv["f_verified_tanda_eq"], 5000.0, places=9)

        step_zero = step_adaptive_burn_controller(0.50, net_t_tanda=20_000.0, target_t_tanda=0.0, f_verified_tanda_eq=0.0)
        self.assertEqual(step_zero["regularized_denom_tanda_eq"], DEFAULT_F_FLOOR_TANDA_EQ)
        self.assertAlmostEqual(step_zero["beta_next"], 0.55, places=12)

    def test_oracle_free_dimensionless_burn_controller_and_realized_events(self) -> None:
        zero = step_oracle_free_burn_controller(0.25, e_t=0.0, b_realized_t=0.0)
        self.assertTrue(zero["oracle_free"])
        self.assertEqual(zero["regularized_denom_tanda"], DEFAULT_E_FLOOR_TANDA)
        self.assertAlmostEqual(zero["beta_next"], 0.25, places=12)

        case = step_oracle_free_burn_controller(0.25, e_t=1_000.0, b_realized_t=400.0)
        self.assertAlmostEqual(case["raw_delta"], 0.18, places=12)
        self.assertAlmostEqual(case["beta_next"], 0.30, places=12)

        over = step_oracle_free_burn_controller(0.12, e_t=100.0, b_realized_t=900.0)
        self.assertAlmostEqual(over["capped_delta"], -0.05, places=12)
        self.assertEqual(over["beta_next"], 0.10)

        with self.assertRaises(ValueError):
            step_oracle_free_burn_controller(0.25, e_t=1.0, b_realized_t=0.0, e_floor_tanda=0.0)

        bb = realized_buy_and_burn_by_epoch([
            {"epoch_t": 3, "amount_tanda": 120.0, "burner": "0xaaa"},
            {"epoch_t": 3, "amount_tanda": 80.0, "burner": FOUNDER_EXCLUDED},
            {"epoch_t": 3, "amount_tanda": -5.0, "burner": "0xbbb"},
            {"epoch_t": 7, "amount_tanda": 40.0, "burner": "0xccc"},
        ])
        self.assertEqual(bb, {3: 120.0, 7: 40.0})
        with self.assertRaises(ValueError):
            realized_buy_and_burn_by_epoch([{"amount_tanda": 10.0}])

        sim = simulate_tandanomics_50yr(
            buy_and_burn_events=[{"epoch_t": t, "amount_tanda": 50.0, "burner": "0xdd"} for t in range(0, 2_600, 4)]
        )
        self.assertTrue(sim["monotonic_supply_ok"])
        self.assertLess(sim["max_conservation_err_tanda"], 1e-6)
        self.assertGreaterEqual(sim["anchors"][50]["beta"], 0.10)
        self.assertLessEqual(sim["anchors"][50]["beta"], 1.50)

    def test_chain480_pull_claim_and_fp_reserve_and_50yr_solvency(self) -> None:
        with self.assertRaises(ValueError):
            adjudicate_pull_claim(
                wallet="0x1111111111111111111111111111111111111111",
                chain_id=8453,
                epoch_id=1,
                world_id_nullifier="0xabc",
                claimed_epoch_nullifiers=set(),
                live_hbs_attestation="clean_verified",
                amount_tanda=50.0,
            )
        gaming = adjudicate_pull_claim(
            wallet="0x1111111111111111111111111111111111111111",
            chain_id=480,
            epoch_id=1,
            world_id_nullifier="0xabc",
            claimed_epoch_nullifiers=set(),
            live_hbs_attestation="gaming_flagged",
            amount_tanda=50.0,
        )
        self.assertEqual(gaming["burned_tanda"], 50.0)
        exp = adjudicate_pull_claim(
            wallet="0x1111111111111111111111111111111111111111",
            chain_id=480,
            epoch_id=1,
            world_id_nullifier="0xabc",
            claimed_epoch_nullifiers=set(),
            live_hbs_attestation="clean_verified",
            amount_tanda=50.0,
            is_expired=True,
        )
        self.assertEqual((exp["burned_tanda"], exp["fp_reserve_added_tanda"]), (25.0, 25.0))
        self.assertAlmostEqual(fp_insurance_reserve_target(5000.0, 0.002, 10.0), 2000.0, places=9)
        fifo = step_fp_insurance_fifo(1000.0, [{"wallet": "0xa", "owed_tanda": 60.0}])
        self.assertEqual(fifo["paid_tanda"], 0.0)
        self.assertEqual(len(fifo["carried_queue"]), 1)

        sim = simulate_tandanomics_50yr()
        self.assertTrue(sim["monotonic_supply_ok"])
        self.assertLess(sim["max_conservation_err_tanda"], 1e-6)
        self.assertEqual([(b["band"], b["min_settled"]) for b in UX_TRUST_BAND_LADDER], [("B1", 0), ("B2", 3), ("B3", 10), ("B4", 25), ("B5", 60)])
        self.assertEqual(run_selftest(), 0)


if __name__ == "__main__":
    unittest.main()


class TandaNomicsV1PinnacleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        import math
        import pathlib
        import sys

        scripts_dir = str(pathlib.Path(__file__).resolve().parents[1] / "scripts")
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        import tandanomics_v3_reconciliation_sim as v1_sim

        cls.math = math
        cls.v1_sim = v1_sim

    def test_80_digit_geometric_constants(self) -> None:
        e_base = self.v1_sim.derive_vault_consistent_e_base()
        r = 2.0 ** (-1.0 / self.v1_sim.DEFAULT_TAU_WEEKS)
        self.assertAlmostEqual(e_base, 107591.68592404426, places=6)
        self.assertAlmostEqual(r, 0.996673108042, places=9)
        self.assertAlmostEqual(1.0 - r, 0.003326891958, places=9)
        self.assertAlmostEqual(e_base / (1.0 - r), 32_340_000.0, places=4)

    def test_downward_only_sybil_damping(self) -> None:
        self.assertEqual(self.v1_sim.sybil_damping_eta(None), 1.0)
        self.assertEqual(self.v1_sim.sybil_damping_eta(0.0), 0.0)
        self.assertAlmostEqual(self.v1_sim.sybil_damping_eta(0.35), 0.35, places=9)
        self.assertEqual(self.v1_sim.sybil_damping_eta(1.4), 1.0)

    def test_ccqc_cluster_compression_and_pool2_sink_parity(self) -> None:
        sybil_wallets = [f"0xs{i:02d}" for i in range(50)]
        comp_map = {w: "sybil_ring" for w in sybil_wallets}
        settlements = [
            {"sender": "0xsingle", "receiver": "0xext1", "amount_usdc": 500.0, "rcr": 1.0},
        ] + [
            {"sender": w, "receiver": "0xext2", "amount_usdc": 10.0, "rcr": 1.0}
            for w in sybil_wallets
        ]
        p2 = self.v1_sim.compute_diverse_escrow_pool(
            1000.0,
            settlements,
            component_by_wallet=comp_map,
        )
        alloc2 = p2["allocations_tanda"]
        single_amt = alloc2["0xsingle"]
        sybil_sum = sum(alloc2.get(w, 0.0) for w in sybil_wallets)
        self.assertGreater(single_amt, 0.0)
        self.assertLessEqual(sybil_sum / single_amt, 1.01)
        self.assertLessEqual(alloc2["0xext2"], alloc2["0xext1"] * 1.01)

        save_positions = [
            {"wallet": "0xsolo", "is_poh_verified": True, "is_hba": False, "balance_samples_usdc": [100.0] * 7},
        ] + [
            {"wallet": w, "is_poh_verified": True, "is_hba": False, "balance_samples_usdc": [2.0] * 7}
            for w in sybil_wallets
        ]
        p3 = self.v1_sim.compute_tandasave_stewardship_pool(
            1000.0,
            save_positions,
            component_by_wallet=comp_map,
        )
        alloc3 = p3["allocations_tanda"]
        self.assertLessEqual(sum(alloc3.get(w, 0.0) for w in sybil_wallets) / alloc3["0xsolo"], 1.01)

    def test_pool3_q20_blocks_half_week_step_wave(self) -> None:
        res = self.v1_sim.compute_tandasave_stewardship_pool(
            1000.0,
            [
                {"wallet": "0xsteady", "is_poh_verified": True, "is_hba": False, "balance_samples_usdc": [100.0] * 7},
                {
                    "wallet": "0xstepwave",
                    "is_poh_verified": True,
                    "is_hba": False,
                    "balance_samples_usdc": [1000.0, 1000.0, 1000.0, 1000.0, 0.0, 0.0, 0.0],
                },
            ],
        )
        self.assertEqual(res["quantile_threshold"], 0.20)
        self.assertEqual(res["allocations_tanda"].get("0xstepwave", 0.0), 0.0)
        self.assertAlmostEqual(res["allocations_tanda"]["0xsteady"], 1000.0, places=6)

    def test_pool1_kaizen_anti_slop_and_quorum_cap(self) -> None:
        res = self.v1_sim.compute_kaizen_shapley_pool(
            1000.0,
            [
                {
                    "builder": "0xunmerged",
                    "reviewers": ["0xr1"],
                    "artifact_class": "docs_i18n",
                    "effort_units": 5.0,
                    "merged": False,
                },
                {
                    "builder": "0xpairA",
                    "reviewers": ["0xpairB"],
                    "artifact_class": "docs_i18n",
                    "effort_units": 3.0,
                    "merged": True,
                },
                {
                    "builder": "0xpairB",
                    "reviewers": ["0xpairA"],
                    "artifact_class": "docs_i18n",
                    "effort_units": 3.0,
                    "merged": True,
                },
                {
                    "builder": "0xhonest",
                    "reviewers": ["0xr1", "0xr2", "0xr3", "0xr4", "0xr5"],
                    "artifact_class": "protocol_security",
                    "effort_units": 4.0,
                    "merged": True,
                    "is_poh_verified": True,
                },
            ],
        )
        alloc = res["allocations_tanda"]
        self.assertEqual(res["kaizen_max_reviewers_m"], 4)
        self.assertEqual(res["kaizen_maturation_epochs_h"], 4)
        self.assertEqual(alloc.get("0xunmerged", 0.0), 0.0)
        self.assertEqual(alloc.get("0xpairA", 0.0), 0.0)
        self.assertEqual(alloc.get("0xpairB", 0.0), 0.0)
        self.assertEqual(alloc.get("0xr5", 0.0), 0.0)
        self.assertGreater(alloc["0xhonest"], alloc["0xr1"])

    def test_closed_loop_burn_and_stress_regimes(self) -> None:
        self.assertIs(
            self.v1_sim.fp_appeal_remediation_buffer_target,
            self.v1_sim.fp_insurance_reserve_target,
        )
        regimes = self.v1_sim.run_stress_regimes()
        for name, res in regimes.items():
            self.assertTrue(res["monotonic_supply_ok"], name)
            self.assertLess(res["max_conservation_err_tanda"], 1e-6, name)
            self.assertIn("fp_appeal_remediation_buffer_tanda", res["anchors"][0])
            self.assertIn("fp_appeal_remediation_buffer_tanda", res["anchors"][50])
        self.assertLess(
            regimes["baseline_organic_50yr"]["anchors"][50]["beta"],
            self.v1_sim.BETA_MAX,
        )
        self.assertLess(
            regimes["heavy_commercial_buy_and_burn_50yr"]["anchors"][10]["beta"],
            regimes["baseline_organic_50yr"]["anchors"][10]["beta"],
        )
        self.assertGreater(
            regimes["heavy_commercial_buy_and_burn_50yr"]["anchors"][50]["cumulative_burned_tanda"],
            regimes["baseline_organic_50yr"]["anchors"][50]["cumulative_burned_tanda"],
        )
