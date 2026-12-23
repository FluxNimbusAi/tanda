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
    TANDA_ATOM_WEI,
    V53_APPRENTICE_SEAT_BPS_MAX,
    V53_APPRENTICE_SEAT_BPS_MIN,
    V53_BACKPRESSURE_Q_TARGET,
    V53_BACKPRESSURE_SLEW_CAP,
    V53_BACKPRESSURE_W0,
    cluster_quorum_k,
    cluster_supermajority_votes,
    compute_pool3_active_contribution_gate,
    pool3_i_active_poc,
    v53_apprentice_seat_bps,
    v53_backpressure_queue_ema,
    v53_cluster_quorum_plan,
    v53_dt_min_seconds,
    v53_epost_available_earned,
    v53_epost_balance_derivative,
    v53_pool1_backpressure_next_weights,
    v53_route_pool1_backpressure_atoms,
    v53_seat_payout_weights,
    v53_sla_rho_ewma,
    v53_stage_atom_budget,
    v53_youden_canary_gate,
    V54_ANCESTOR_1HOP_BPS,
    V54_ANCESTOR_2HOP_BPS,
    V54_DORMANT_H_CLAIM_EPOCHS,
    V54_GENESIS_CAP_WEI,
    V54_HERITAGE_DECAY_DEN,
    V54_HERITAGE_DECAY_NUM,
    V54_HERITAGE_SAT_K_MICROS,
    V54_RECOVERY_HOLD_SECONDS,
    V54_SUBDUST_FLOOR_WEI,
    V54_ZERO_PINNED_ADDRESSES,
    v54_allocate_uint256_largest_remainder,
    v54_ancestor_citation_split_micros,
    v54_anti_hit_and_run_weight_cap_micros,
    v54_dormant_epoch_sweep_wei,
    v54_pool1_comining_epoch_wei,
    v54_quorum_mode,
    v54_requires_4epoch_stream,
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


class TestTandaNomicsV53BackpressureQuorumPool3(unittest.TestCase):
    def test_bitwise_cluster_quorum_mapping(self) -> None:
        self.assertEqual(cluster_quorum_k(0), 0)
        self.assertEqual(cluster_quorum_k(4), 0)
        for m, expected in [
            (5, 3), (11, 3), (12, 5), (23, 5), (24, 7), (47, 7),
            (48, 9), (95, 9), (96, 11), (191, 11), (192, 13),
            (383, 13), (384, 15), (100_000, 15),
        ]:
            self.assertEqual(cluster_quorum_k(m), expected, f"K({m})")
        self.assertEqual(cluster_supermajority_votes(0), 0)
        self.assertEqual(cluster_supermajority_votes(3), 2)
        self.assertEqual(cluster_supermajority_votes(5), 4)
        self.assertEqual(cluster_supermajority_votes(7), 5)
        self.assertEqual(cluster_supermajority_votes(9), 6)
        self.assertEqual(cluster_supermajority_votes(11), 8)
        self.assertEqual(cluster_supermajority_votes(13), 9)
        self.assertEqual(cluster_supermajority_votes(15), 10)
        plan = v53_cluster_quorum_plan(120)
        self.assertEqual(plan["k_quorum"], 11)
        self.assertEqual(plan["standby_seats"], 13)
        self.assertEqual(plan["supermajority_votes"], 8)
        self.assertTrue(plan["apprentice_seat_present"])
        self.assertGreaterEqual(plan["apprentice_seat_bps"], V53_APPRENTICE_SEAT_BPS_MIN)
        self.assertLessEqual(plan["apprentice_seat_bps"], V53_APPRENTICE_SEAT_BPS_MAX)
        self.assertEqual(v53_apprentice_seat_bps(11), 0)
        self.assertEqual(v53_apprentice_seat_bps(24), 4798)
        self.assertEqual(v53_apprentice_seat_bps(384), 5990)
        with self.assertRaises(ValueError):
            cluster_supermajority_votes(-1)

    def test_sla_rho_ewma_and_conserved_seat_payout(self) -> None:
        self.assertEqual(v53_dt_min_seconds("class_a"), 5)
        self.assertEqual(v53_dt_min_seconds("class_b"), 15)
        rho = v53_sla_rho_ewma([5.0, 5.0], "class_a", rho_init=0.0)
        self.assertAlmostEqual(rho, 1.0 - 0.85 ** 2, places=12)
        rho_fail = v53_sla_rho_ewma([6.0], "class_a", rho_init=1.0)
        self.assertAlmostEqual(rho_fail, 0.85, places=12)
        payouts = v53_seat_payout_weights({"a": 0.9, "b": 0.4, "c": 0.0})
        self.assertAlmostEqual(sum(payouts.values()), 1.0, places=12)
        expected_a = (1.0 + 0.35 * 0.9) / ((1.0 + 0.35 * 0.9) + (1.0 + 0.35 * 0.4) + 1.0)
        self.assertAlmostEqual(payouts["a"], expected_a, places=12)
        with self.assertRaises(ValueError):
            v53_seat_payout_weights({"a": float("nan")})
        with self.assertRaises(ValueError):
            v53_dt_min_seconds("class_z")
        with self.assertRaises(ValueError):
            v53_sla_rho_ewma([1.0], "class_a", rho_init=1.5)

    def test_pool3_active_contribution_gate(self) -> None:
        self.assertEqual(pool3_i_active_poc(1000.0, 0), 0.0)
        self.assertEqual(pool3_i_active_poc(1000.0, 7), 1.0)
        idle = [
            {"wallet": f"530000000000000000000000000000{i}", "balance_usdc": 1000.0 + 500.0 * i, "active_poc_count": 0}
            for i in range(4)
        ]
        gate = compute_pool3_active_contribution_gate(idle, require_active_poc=False, budget_tanda=2500.0)
        self.assertEqual(gate["apbr_t_pct"], 100.0)
        for amount in gate["allocations_tanda"].values():
            self.assertEqual(amount, 0.0)
        self.assertEqual(len(gate["gated_wallets"]), 4)
        active = {"wallet": "53beef00000000000000000000000001", "balance_usdc": 2000.0, "active_poc_count": 2}
        strict = compute_pool3_active_contribution_gate(idle + [active], require_active_poc=True, budget_tanda=2500.0)
        self.assertEqual(strict["i_active_by_wallet"][active["wallet"]], 1.0)
        for wallet in strict["gated_wallets"]:
            self.assertEqual(strict["allocations_tanda"][wallet], 0.0)
        self.assertGreater(strict["allocations_tanda"][active["wallet"]], 0.0)
        self.assertEqual(strict["apbr_t_pct"], 100.0)
        self.assertEqual(strict["active_poc_share_t_pct"], 100.0)
        self.assertAlmostEqual(strict["idle_usdc_ratio_pct"], 100.0 * 7000.0 / 9000.0, places=12)
        default_gate = compute_pool3_active_contribution_gate(
            [{"wallet": "53default00000000000000000000001", "balance_usdc": 500.0}],
            budget_tanda=100.0,
        )
        self.assertTrue(default_gate["require_active_poc"])
        self.assertEqual(default_gate["allocations_tanda"]["53default00000000000000000000001"], 0.0)
        self.assertEqual(default_gate["apbr_t_pct"], 100.0)
        canary = compute_pool3_active_contribution_gate(
            [{"wallet": CANARY_HBAS[0], "balance_usdc": 999.0, "active_poc_count": 5}],
            require_active_poc=True,
            budget_tanda=2500.0,
        )
        self.assertEqual(canary["allocations_tanda"][CANARY_HBAS[0]], 0.0)
        self.assertEqual(canary["i_active_by_wallet"][CANARY_HBAS[0]], 0.0)
        legacy = compute_pool3_active_contribution_gate(
            [{"wallet": "53legacy000000000000000000000001", "balance_usdc": 100.0}],
            require_active_poc=False,
            budget_tanda=100.0,
        )
        self.assertGreater(legacy["allocations_tanda"]["53legacy000000000000000000000001"], 0.0)
        self.assertEqual(legacy["apbr_t_pct"], 0.0)
        with self.assertRaises(ValueError):
            compute_pool3_active_contribution_gate(
                [{"wallet": "53neg000000000000000000000000001", "balance_usdc": 100.0, "active_poc_count": -1}],
                budget_tanda=10.0,
            )

    def test_pool1_backpressure_2600_epoch_zero_drift(self) -> None:
        self.assertAlmostEqual(sum(V53_BACKPRESSURE_W0), 1.0, places=12)
        w = list(V53_BACKPRESSURE_W0)
        q_ema = V53_BACKPRESSURE_Q_TARGET
        total_atoms = 800 * TANDA_ATOM_WEI
        state = 987654321
        for _ in range(2600):
            state = (1103515245 * state + 12345) % (2 ** 31)
            q_ema = v53_backpressure_queue_ema(q_ema, float(state % 90))
            w_prev = list(w)
            w = v53_pool1_backpressure_next_weights(w_prev, q_ema)
            self.assertAlmostEqual(sum(w), 1.0, places=12)
            for b in range(6):
                self.assertLessEqual(abs(w[b] - w_prev[b]), V53_BACKPRESSURE_SLEW_CAP + 1e-12)
            stage_atoms = v53_stage_atom_budget(total_atoms, w)
            self.assertEqual(sum(stage_atoms), total_atoms)
            routed = v53_route_pool1_backpressure_atoms(stage_atoms)
            self.assertEqual(routed["total_atoms_routed"], total_atoms)
            self.assertEqual(
                routed["total_immediate_atoms"]
                + routed["total_stage5_vest_atoms"]
                + routed["total_defect_escrow_atoms"],
                total_atoms,
            )
        for _ in range(400):
            q_ema = v53_backpressure_queue_ema(q_ema, 0.0)
            w = v53_pool1_backpressure_next_weights(w, q_ema)
        for b in range(6):
            self.assertAlmostEqual(w[b], V53_BACKPRESSURE_W0[b], places=6)
        w_step = v53_pool1_backpressure_next_weights(list(V53_BACKPRESSURE_W0), 1000.0)
        self.assertAlmostEqual(sum(w_step), 1.0, places=12)
        for b in range(6):
            self.assertLessEqual(abs(w_step[b] - V53_BACKPRESSURE_W0[b]), V53_BACKPRESSURE_SLEW_CAP + 1e-12)
        with self.assertRaises(ValueError):
            v53_pool1_backpressure_next_weights([0.1, 0.2, 0.3], 25.0)
        with self.assertRaises(ValueError):
            v53_route_pool1_backpressure_atoms([1, 2, 3])

    def test_youden_canary_gate_and_nonbuyable_epost(self) -> None:
        good = v53_youden_canary_gate(18, 95, 5, 2)
        self.assertAlmostEqual(good["tpr"], 0.9, places=12)
        self.assertAlmostEqual(good["tnr"], 0.95, places=12)
        self.assertAlmostEqual(good["youden_j"], 0.85, places=12)
        self.assertTrue(good["gate_pass"])
        bad = v53_youden_canary_gate(3, 50, 50, 7)
        self.assertAlmostEqual(bad["youden_j"], -0.2, places=12)
        self.assertFalse(bad["gate_pass"])
        with self.assertRaises(ValueError):
            v53_youden_canary_gate(0, 50, 50, 0)
        self.assertEqual(v53_epost_available_earned(1000.0, 50.0), 2.5)
        self.assertEqual(v53_epost_available_earned(0.0, 50.0), 2.5)
        self.assertEqual(v53_epost_available_earned(1_000_000_000.0, 50.0), 2.5)
        self.assertEqual(v53_epost_balance_derivative(1000.0, 50.0), 0.0)
        self.assertEqual(v53_epost_balance_derivative(5.0, 10.0, step=1.0), 0.0)
        with self.assertRaises(ValueError):
            v53_epost_available_earned(-1.0, 5.0)
        with self.assertRaises(ValueError):
            v53_epost_available_earned(100.0, -5.0)

    def test_v54_uint256_zero_drift_comining_and_zero_pin_burn(self) -> None:
        huge_budget = V54_GENESIS_CAP_WEI + 2
        alloc = v54_allocate_uint256_largest_remainder(
            huge_budget,
            {"z": 1, "a": 1, "m": 1},
        )
        self.assertEqual(sum(alloc.values()), huge_budget)
        self.assertEqual(alloc["a"] - alloc["z"], 1)
        self.assertEqual(alloc["m"] - alloc["z"], 1)

        flux = "0x3339c511143da4c1654d6a5210a1bbacfa10e1f3"
        nimbus = "0x4edc9dd38117702303fb78ab0db8118b28ccfcd1"
        alice = "0xaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        bob = "0xbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        dust = "0xcccccccccccccccccccccccccccccccccccccccc"
        self.assertIn(flux, V54_ZERO_PINNED_ADDRESSES)
        self.assertIn(nimbus, V54_ZERO_PINNED_ADDRESSES)

        res = v54_pool1_comining_epoch_wei(
            1000 * 10**18,
            frontier_weights_micros={flux: 1000, nimbus: 1000, alice: 2000, bob: 2000},
            heritage_weights_micros={flux: 10 * 10**6, alice: 10 * 10**6},
            eta_by_wallet_bps={bob: 7500},
        )
        self.assertEqual(res["drift_wei"], 0)
        self.assertEqual(sum(res["buckets_wei"].values()), V54_GENESIS_CAP_WEI)
        self.assertEqual(res["e_act_wei"], 950 * 10**18)
        self.assertEqual(res["e_leg_wei"], 50 * 10**18)
        self.assertEqual(res["claimable_wei"][flux], 0)
        self.assertEqual(res["claimable_wei"][nimbus], 0)
        self.assertGreater(res["shadow_attributed_wei"][flux], 0)
        self.assertEqual(
            res["burn_counters_wei"]["genesis_zero_pin_burn"],
            res["shadow_attributed_wei"][flux] + res["shadow_attributed_wei"][nimbus],
        )
        self.assertGreater(res["burn_counters_wei"]["hbs_damping_burn"], 0)

        # Verify aging sub-dust (< 1e16 wei and age > 26 epochs) routes to aging_subdust_burn
        res_dust = v54_pool1_comining_epoch_wei(
            10**16,
            frontier_weights_micros={alice: 10, dust: 1},
            heritage_weights_micros={},
            active_gen_age_by_wallet={dust: 27},
        )
        self.assertEqual(res_dust["drift_wei"], 0)
        self.assertEqual(res_dust["claimable_wei"][dust], 0)
        self.assertGreater(res_dust["burn_counters_wei"]["aging_subdust_burn"], 0)
        self.assertLess(res_dust["burn_counters_wei"]["aging_subdust_burn"], V54_SUBDUST_FLOOR_WEI)

        # Verify denominator-retained non-leakage when Flux is pinned
        res_no_pin = v54_pool1_comining_epoch_wei(
            1000 * 10**18,
            frontier_weights_micros={flux: 1000, nimbus: 1000, alice: 2000, bob: 2000},
            heritage_weights_micros={flux: 10 * 10**6, alice: 10 * 10**6},
            eta_by_wallet_bps={bob: 7500},
            zero_pinned_wallets=frozenset(),
        )
        self.assertEqual(res["claimable_wei"][alice], res_no_pin["claimable_wei"][alice])
        self.assertEqual(V54_HERITAGE_DECAY_NUM / V54_HERITAGE_DECAY_DEN, 0.9867)
        self.assertEqual(V54_HERITAGE_SAT_K_MICROS, 150 * 10**6)

    def test_v54_anti_hit_and_run_ast_citation_sweep_and_quorum_ramp(self) -> None:
        fresh_cap = v54_anti_hit_and_run_weight_cap_micros(1_000_000, 6000, 1)
        self.assertLess(fresh_cap, 17_000)
        vet_cap = v54_anti_hit_and_run_weight_cap_micros(1_000_000, 9500, 40)
        self.assertGreater(vet_cap, fresh_cap)
        self.assertTrue(v54_requires_4epoch_stream(250_001, 1_000_000))
        self.assertFalse(v54_requires_4epoch_stream(250_000, 1_000_000))

        self.assertEqual(V54_ANCESTOR_1HOP_BPS, 1500)
        self.assertEqual(V54_ANCESTOR_2HOP_BPS, 300)
        self.assertEqual(
            v54_ancestor_citation_split_micros(10_000, "h1", "h2", "s0", "s1", "s2", 0.5),
            {"author": 8200, "hop1": 1500, "hop2": 300},
        )
        self.assertEqual(
            v54_ancestor_citation_split_micros(10_000, "h1", "h2", "s0", "s0", "s0", 0.5),
            {"author": 10_000, "hop1": 0, "hop2": 0},
        )
        self.assertEqual(
            v54_ancestor_citation_split_micros(10_000, "h1", "h2", "s0", "s1", "s2", 0.0),
            {"author": 10_000, "hop1": 0, "hop2": 0},
        )
        self.assertEqual(
            v54_ancestor_citation_split_micros(10_000, "h1", "h2", "s0", "s1", "s2", 1.0, isomorphic_noop=True),
            {"author": 10_000, "hop1": 0, "hop2": 0},
        )

        self.assertEqual(V54_DORMANT_H_CLAIM_EPOCHS, 26)
        self.assertEqual(V54_RECOVERY_HOLD_SECONDS, 90 * 86400)
        self.assertEqual(v54_dormant_epoch_sweep_wei(500, 100, 30, in_recovery=True)["status"], "HOLD")
        self.assertEqual(v54_dormant_epoch_sweep_wei(500, 100, 26, cumulative_paused_sec=7 * 86400)["status"], "HOLD")
        swept = v54_dormant_epoch_sweep_wei(500, 100, 27, cumulative_paused_sec=7 * 86400)
        self.assertEqual(swept["status"], "SWEPT")
        self.assertEqual(swept["dormant_expiry_burn"], 400)

        self.assertEqual(v54_quorum_mode(0, 2)["mode"], "BOOTSTRAP_DYAD_OPPOSING_BRAIN")
        self.assertEqual(v54_quorum_mode(1, 3)["mode"], "HYBRID_COMPASS_TRIAD")
        self.assertEqual(v54_quorum_mode(2, 4)["k_quorum"], 3)
        q12 = v54_quorum_mode(10, 12)
        self.assertEqual(q12["mode"], "FULL_BITWISE_QUORUM")
        self.assertEqual(q12["k_quorum"], 5)
        self.assertEqual(q12["standby_seats"], 7)

