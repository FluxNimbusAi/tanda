import pathlib
import sys
import unittest

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from pot_v5_gametheory_sim import (  # noqa: E402
    B2_COMFORT_CAP_USDC,
    BUILDER_SHARE,
    C_EFF_USDC_MICROS,
    CONNECTED_RETENTION_FLOOR,
    DAMPING_LAMBDA,
    ENCUMBRANCE_FRACTION,
    LEASE_SLICE_S,
    MERCHANT_COUNT,
    POH_RING_SIZE,
    REVIEWER_SHARE,
    RUBBER_STAMPER_COUNT,
    SEED,
    W_ART,
    Endorser,
    build_ring_graph,
    boundary_conductance,
    committed_at,
    encumber_headroom,
    kaizen_allocations,
    make_rubber_stamper,
    make_sincere_reviewer,
    ring_retention,
    simulate_lease_conservation,
)


class TestDeterministicSeed(unittest.TestCase):
    def test_seed_is_5020_with_zero_enclave_constants(self) -> None:
        # The order fixes seed 5020 and forbids any Part I enclave constant.
        # Every constant used by the proofs is defined locally in the sim.
        self.assertEqual(SEED, 5020)
        self.assertEqual(LEASE_SLICE_S, 300)
        self.assertEqual(MERCHANT_COUNT, 20)
        self.assertEqual(POH_RING_SIZE, 5)
        self.assertEqual(RUBBER_STAMPER_COUNT, 3)
        self.assertAlmostEqual(BUILDER_SHARE, 0.70)
        self.assertAlmostEqual(REVIEWER_SHARE, 0.30)
        self.assertAlmostEqual(ENCUMBRANCE_FRACTION, 0.15)


class TestLeaseSliceConservation(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.result = simulate_lease_conservation()

    def test_committed_value_never_exceeds_comfort_cap(self) -> None:
        # Core conservation law: at every event instant the committed value
        # stays at or below the lineage comfort cap C_eff.
        items = self.result["items"]
        instants = {0}
        for it in items:
            instants.add(it.start_s)
            instants.add(it.end_s)
        for s in sorted(instants):
            self.assertLessEqual(
                committed_at(items, s),
                C_EFF_USDC_MICROS,
                f"comfort cap breached at instant {s}",
            )

    def test_peak_is_reported_and_within_cap(self) -> None:
        self.assertLessEqual(
            self.result["peak_usdc_micros"], C_EFF_USDC_MICROS
        )

    def test_cap_actually_binds_under_oversubscription(self) -> None:
        # A conservation law that never binds would be trivial. Demand is
        # generated to oversubscribe, so some requests must be rejected and
        # the peak must sit close to the cap.
        self.assertGreater(self.result["rejected"], 0)
        utilization = self.result["peak_usdc_micros"] / C_EFF_USDC_MICROS
        self.assertGreaterEqual(utilization, 0.90)

    def test_every_lease_slice_window_is_300_seconds(self) -> None:
        items = self.result["items"]
        lease_items = [it for it in items if it.kind == "lease"]
        self.assertGreater(len(lease_items), 0)
        for it in lease_items:
            self.assertEqual(it.end_s - it.start_s, LEASE_SLICE_S)

    def test_all_merchants_within_the_20_concurrent_set(self) -> None:
        items = self.result["items"]
        for it in items:
            self.assertGreaterEqual(it.merchant, 0)
            self.assertLess(it.merchant, MERCHANT_COUNT)

    def test_simulation_is_deterministic(self) -> None:
        again = simulate_lease_conservation()
        self.assertEqual(again["peak_usdc_micros"], self.result["peak_usdc_micros"])
        self.assertEqual(again["rejected"], self.result["rejected"])
        self.assertEqual(len(again["items"]), len(self.result["items"]))
        for a, b in zip(again["items"], self.result["items"]):
            self.assertEqual(
                (a.kind, a.merchant, a.start_s, a.end_s, a.amount_usdc_micros),
                (b.kind, b.merchant, b.start_s, b.end_s, b.amount_usdc_micros),
            )


class TestKaizenShapleyPaddingClosure(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sincere = [make_sincere_reviewer(i) for i in range(3)]
        cls.base = kaizen_allocations(cls.sincere)
        cls.stampers = [make_rubber_stamper(i) for i in range(RUBBER_STAMPER_COUNT)]
        cls.padded = kaizen_allocations(list(cls.sincere) + cls.stampers)

    def test_builder_share_is_fixed_at_seventy_percent(self) -> None:
        self.assertAlmostEqual(
            self.base["builder"], BUILDER_SHARE * W_ART, places=6
        )

    def test_shapley_allocation_is_efficient(self) -> None:
        # Efficiency axiom: the full artifact weight W_art is distributed.
        total = sum(self.base.values())
        self.assertAlmostEqual(total, W_ART, places=6)

    def test_padding_with_three_rubber_stampers_yields_zero_builder_gain(self) -> None:
        # The order requires a builder gain of exactly 0.0000 after padding.
        gain = self.padded["builder"] - self.base["builder"]
        self.assertAlmostEqual(gain, 0.0, places=4)

    def test_builder_share_is_invariant_to_reviewer_count(self) -> None:
        # d_phi_b / d_k = 0: the builder share does not move as reviewers are
        # added, sincere or otherwise.
        for k in range(1, 5):
            reviewers = [make_sincere_reviewer(i) for i in range(k)]
            alloc = kaizen_allocations(reviewers)
            self.assertAlmostEqual(
                alloc["builder"], BUILDER_SHARE * W_ART, places=6
            )

    def test_rubber_stampers_receive_nothing(self) -> None:
        for stamper in self.stampers:
            self.assertAlmostEqual(self.padded[stamper.reviewer_id], 0.0, places=9)

    def test_sincere_reviewer_shares_are_unchanged_by_padding(self) -> None:
        # Null players cannot move the sincere reviewers either.
        for reviewer in self.sincere:
            self.assertAlmostEqual(
                self.padded[reviewer.reviewer_id],
                self.base[reviewer.reviewer_id],
                places=6,
            )

    def test_reviewer_pool_splits_by_effective_weight(self) -> None:
        weights = {r.reviewer_id: r.effective_weight for r in self.sincere}
        total_weight = sum(weights.values())
        pool = REVIEWER_SHARE * W_ART
        for reviewer in self.sincere:
            expected = pool * weights[reviewer.reviewer_id] / total_weight
            self.assertAlmostEqual(
                self.base[reviewer.reviewer_id], expected, places=6
            )

    def test_allocations_are_deterministic(self) -> None:
        again = kaizen_allocations(list(self.sincere) + self.stampers)
        for player, value in self.padded.items():
            self.assertAlmostEqual(again[player], value, places=9)


class TestSpectralCutConductance(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.graph = build_ring_graph(isolated_rings=2, connected_rings=3)
        cls.adjacency = cls.graph["adjacency"]
        cls.rings = cls.graph["rings"]

    def test_every_poh_ring_has_five_humans(self) -> None:
        for ring in self.rings:
            self.assertEqual(len(ring["nodes"]), POH_RING_SIZE)

    def test_isolated_rings_are_damped(self) -> None:
        isolated = [
            ring_retention(self.adjacency, ring["nodes"])
            for ring in self.rings
            if ring["isolated"]
        ]
        connected = [
            ring_retention(self.adjacency, ring["nodes"])
            for ring in self.rings
            if not ring["isolated"]
        ]
        self.assertGreater(len(isolated), 0)
        self.assertGreater(len(connected), 0)
        for value in isolated:
            self.assertLess(value, CONNECTED_RETENTION_FLOOR)
            self.assertLess(value, min(connected))

    def test_connected_roommates_keep_more_than_85_percent(self) -> None:
        connected = [
            ring_retention(self.adjacency, ring["nodes"])
            for ring in self.rings
            if not ring["isolated"]
        ]
        for value in connected:
            self.assertGreater(value, CONNECTED_RETENTION_FLOOR)

    def test_retention_follows_tanh_of_lambda_times_phi_cut(self) -> None:
        for ring in self.rings:
            phi_cut = boundary_conductance(self.adjacency, ring["nodes"])
            import math

            expected = math.tanh(DAMPING_LAMBDA * phi_cut)
            self.assertAlmostEqual(
                ring_retention(self.adjacency, ring["nodes"]), expected, places=12
            )

    def test_isolated_ring_boundary_conductance_is_zero(self) -> None:
        for ring in self.rings:
            if ring["isolated"]:
                self.assertAlmostEqual(
                    boundary_conductance(self.adjacency, ring["nodes"]), 0.0, places=12
                )

    def test_ring_graph_is_deterministic(self) -> None:
        again = build_ring_graph(isolated_rings=2, connected_rings=3)
        self.assertEqual(again["adjacency"], self.adjacency)
        self.assertEqual(
            [r["nodes"] for r in again["rings"]],
            [r["nodes"] for r in self.rings],
        )


class TestEndorserHeadroomEncumbrance(unittest.TestCase):
    def test_b2_headroom_is_15_percent_encumbered_during_open_b3(self) -> None:
        endorser = Endorser("e_b2", "B2", B2_COMFORT_CAP_USDC, 100.0)
        encumbered, available = encumber_headroom(endorser, open_b3_obligation=True)
        self.assertAlmostEqual(
            encumbered, ENCUMBRANCE_FRACTION * endorser.headroom_usdc, places=9
        )
        self.assertAlmostEqual(available, endorser.headroom_usdc - encumbered, places=9)
        self.assertAlmostEqual(
            encumbered + available, endorser.headroom_usdc, places=9
        )

    def test_encumbrance_frees_85_percent_of_headroom(self) -> None:
        endorser = Endorser("e_b3", "B3", 1_500.0, 500.0)
        encumbered, available = encumber_headroom(endorser, open_b3_obligation=True)
        headroom = endorser.headroom_usdc
        self.assertAlmostEqual(encumbered, 0.15 * headroom, places=9)
        self.assertAlmostEqual(available, 0.85 * headroom, places=9)

    def test_b1_endorsers_are_not_encumbered(self) -> None:
        endorser = Endorser("e_b1", "B1", 50.0, 10.0)
        encumbered, available = encumber_headroom(endorser, open_b3_obligation=True)
        self.assertAlmostEqual(encumbered, 0.0, places=9)
        self.assertAlmostEqual(available, endorser.headroom_usdc, places=9)

    def test_no_encumbrance_when_no_open_b3_obligation(self) -> None:
        endorser = Endorser("e_b2", "B2", B2_COMFORT_CAP_USDC, 100.0)
        encumbered, available = encumber_headroom(endorser, open_b3_obligation=False)
        self.assertAlmostEqual(encumbered, 0.0, places=9)
        self.assertAlmostEqual(available, endorser.headroom_usdc, places=9)


if __name__ == "__main__":
    unittest.main(verbosity=2)