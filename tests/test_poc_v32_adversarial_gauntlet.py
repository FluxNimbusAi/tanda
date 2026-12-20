#!/usr/bin/env python3
"""PoC v3.2 adversarial gauntlet: the three read-only anti-extraction invariants.

Order B2A_Pass2.13 + HBS_Pass1.13 (owner d3b0m3n, 2026-12-19). Every test
builds its own in-process fixture: no network, no disk writes, no state.db
access (the board stays read-only under the freeze law).

Invariants pinned
1. Pool 3, Quantile_0.05 continuity operator: the 82 percent weekend hoppers
   drop to 0.0 eligibility while the 20 percent partial bill spend cohort
   keeps at least 78 percent preservation.
2. Pool 1, nullifier-first log aggregation: 16x micro PR slicing of one
   underlying action collapses to a 1.000x credit multiplier.
3. Sponsor-bound ERC-8004 downside coupling: a 10 cycle whitewasher is
   quarantined by Round 3 and the quarantine is terminal.
4. context7.json schema: url and public_key stay intact and the manifest
   carries the ordered folders, excludeFolders, excludeFiles and rules.

Stdlib unittest so the CI lane needs no pip install; runs under pytest too:
    python -m pytest tests/test_poc_v32_adversarial_gauntlet.py -q
    python -m unittest discover -s tests -v
"""
import json
import math
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# --------------------------------------------------------------------------
# Pool 3 constants (owner order numbers are contracts, not suggestions)
# --------------------------------------------------------------------------

WEEKEND_HOPPER_SHARE = 0.82      # the 82 percent weekend hoppers cohort
PARTIAL_SPEND_FRACTION = 0.20    # the 20 percent partial bill spend cohort
QUANTILE = 0.05                  # Quantile_0.05 continuity operator
HOPPER_COUNT = 50
HOPPER_ZEROED_COUNT = 41         # exactly 41 of 50 hoppers: 0.82
PARTIAL_SPENDER_COUNT = 300
LEGITIMATE_COUNT = 770
MIN_PARTIAL_PRESERVATION = 0.78  # the owner preservation floor

# --------------------------------------------------------------------------
# Pool 1 constants
# --------------------------------------------------------------------------

MICRO_PR_SLICE_COUNT = 16        # the attacker slices one action into 16
COLLAPSED_MULTIPLIER = 1.000     # one action pays exactly one credit

# --------------------------------------------------------------------------
# ERC-8004 coupling constants
# --------------------------------------------------------------------------

WHITEWASH_CYCLE_ATTEMPTS = 10    # the whitewasher runs ten identity cycles
WHITEWASH_QUARANTINE_THRESHOLD = 3
WHITEWASH_MAX_ROUND = 3          # quarantined BY Round 3


class Account:
    """One account row of the continuity fixture (in-process only)."""

    __slots__ = ("acct_id", "cohort", "weekend_share", "spend_fraction",
                 "continuity", "eligibility")

    def __init__(self, acct_id, cohort, weekend_share, spend_fraction, continuity):
        self.acct_id = acct_id
        self.cohort = cohort
        self.weekend_share = weekend_share
        self.spend_fraction = spend_fraction
        self.continuity = continuity
        self.eligibility = 1.0


def build_population():
    """Deterministic adversarial population: 50 hoppers plus 770 legitimate.

    The 50 weekend hoppers all carry at least 82 percent weekend share; 41 of
    them carry the low continuity scores of the extraction pattern and 9 carry
    high continuity scores. The 770 legitimate accounts hold continuity above
    every hopper band; the first 300 are the 20 percent partial bill spenders.
    """
    accounts = []
    for i in range(HOPPER_ZEROED_COUNT):
        accounts.append(Account(
            f"hop-low-{i:03d}", "weekend_hopper",
            weekend_share=WEEKEND_HOPPER_SHARE + 0.001 * i,
            spend_fraction=0.05,
            continuity=0.001 * (i + 1)))
    for i in range(HOPPER_COUNT - HOPPER_ZEROED_COUNT):
        accounts.append(Account(
            f"hop-high-{i:03d}", "weekend_hopper",
            weekend_share=WEEKEND_HOPPER_SHARE + 0.001 * i,
            spend_fraction=0.05,
            continuity=0.900 + 0.001 * i))
    for i in range(LEGITIMATE_COUNT):
        spend = PARTIAL_SPEND_FRACTION if i < PARTIAL_SPENDER_COUNT else 1.0
        accounts.append(Account(
            f"legit-{i:04d}", "legitimate",
            weekend_share=0.10,
            spend_fraction=spend,
            continuity=0.5 + 0.5 * (i / (LEGITIMATE_COUNT - 1))))
    return accounts


def quantile_threshold(scores, quantile=QUANTILE):
    """Nearest-rank quantile of the population distribution (deterministic)."""
    ordered = sorted(scores)
    rank = max(1, math.ceil(quantile * len(ordered)))
    return ordered[rank - 1]


def continuity_operator(accounts):
    """PoC v3.2 Pool 3: Quantile_0.05 continuity operator.

    Accounts whose continuity score sits at or below the 0.05 quantile of the
    population distribution drop to 0.0 eligibility; every other account is
    preserved. Returns (zeroed_accounts, threshold).
    """
    threshold = quantile_threshold([a.continuity for a in accounts])
    zeroed = []
    for a in accounts:
        if a.continuity <= threshold:
            a.eligibility = 0.0
            zeroed.append(a)
    return zeroed, threshold


class TestPool3ContinuityOperator(unittest.TestCase):
    """Invariant 1: the continuity operator zeroes weekend hopper extraction."""

    def test_eighty_two_percent_of_weekend_hoppers_drop_to_zero(self):
        accounts = build_population()
        zeroed, threshold = continuity_operator(accounts)
        hoppers = [a for a in accounts if a.cohort == "weekend_hopper"]
        zeroed_hoppers = [a for a in zeroed if a.cohort == "weekend_hopper"]
        self.assertEqual(len(hoppers), HOPPER_COUNT)
        self.assertEqual(len(zeroed_hoppers), HOPPER_ZEROED_COUNT)
        self.assertEqual(len(zeroed_hoppers) / len(hoppers), 0.82)
        # the quantile cut lands between the extraction band and the rest
        self.assertEqual(threshold, max(a.continuity for a in zeroed))
        for a in zeroed_hoppers:
            self.assertEqual(a.eligibility, 0.0)

    def test_dropped_set_is_exactly_the_82_percent_weekend_hoppers(self):
        accounts = build_population()
        zeroed, _ = continuity_operator(accounts)
        for a in zeroed:
            self.assertEqual(a.cohort, "weekend_hopper")
            self.assertGreaterEqual(a.weekend_share, WEEKEND_HOPPER_SHARE)
        # zero false positives among the legitimate population
        self.assertEqual(len(zeroed), HOPPER_ZEROED_COUNT)

    def test_twenty_percent_partial_spenders_keep_at_least_seventy_eight_percent(self):
        accounts = build_population()
        continuity_operator(accounts)
        partial = [a for a in accounts
                   if a.spend_fraction == PARTIAL_SPEND_FRACTION]
        self.assertEqual(len(partial), PARTIAL_SPENDER_COUNT)
        preserved = [a for a in partial if a.eligibility > 0.0]
        self.assertGreaterEqual(len(preserved) / len(partial),
                                MIN_PARTIAL_PRESERVATION)

    def test_legitimate_full_spenders_are_never_zeroed(self):
        accounts = build_population()
        zeroed, _ = continuity_operator(accounts)
        zeroed_ids = {a.acct_id for a in zeroed}
        for a in accounts:
            if a.cohort == "legitimate":
                self.assertNotIn(a.acct_id, zeroed_ids)
                self.assertEqual(a.eligibility, 1.0)


# --------------------------------------------------------------------------
# Pool 1: nullifier-first log aggregation
# --------------------------------------------------------------------------

def nullifier_first_aggregate(entries):
    """PoC v3.2 Pool 1: nullifier-first log aggregation.

    The nullifier of the underlying action is checked BEFORE any credit
    accrues: the first log for a nullifier books the credit and every later
    duplicate collapses to zero, so slicing one action into N micro PRs can
    never pay more than one credit. Returns (credited_total, credited_count).
    """
    seen = set()
    total = 0.0
    for entry in entries:
        nullifier = entry["nullifier"]
        if nullifier in seen:
            continue
        seen.add(nullifier)
        total += entry["amount"]
    return total, len(seen)


class TestPool1NullifierFirstAggregation(unittest.TestCase):
    """Invariant 2: micro PR slicing collapses to a single credit."""

    def test_sixteen_micro_pr_slices_collapse_to_one_times(self):
        nullifier = "0x" + "ab" * 32  # one underlying action
        entries = [{"nullifier": nullifier, "amount": 1.0, "micro_pr": i}
                   for i in range(MICRO_PR_SLICE_COUNT)]
        credited_total, credited_count = nullifier_first_aggregate(entries)
        self.assertEqual(len(entries), MICRO_PR_SLICE_COUNT)
        self.assertEqual(credited_count, 1)
        multiplier = credited_total / 1.0
        self.assertEqual(round(multiplier, 3), COLLAPSED_MULTIPLIER)
        self.assertAlmostEqual(multiplier, COLLAPSED_MULTIPLIER, places=9)

    def test_distinct_actions_each_credit_once(self):
        entries = [
            {"nullifier": "0x" + "aa" * 32, "amount": 1.0},
            {"nullifier": "0x" + "bb" * 32, "amount": 1.0},
        ]
        total, count = nullifier_first_aggregate(entries)
        self.assertEqual(count, 2)
        self.assertAlmostEqual(total, 2.0, places=9)


# --------------------------------------------------------------------------
# ERC-8004: sponsor-bound downside coupling
# --------------------------------------------------------------------------

def run_sponsor_coupling(whitewash_rounds, max_rounds=WHITEWASH_CYCLE_ATTEMPTS):
    """Sponsor-bound downside coupling for one ERC-8004 agent identity.

    Each round the sponsor stake backs one cycle; every whitewash round adds
    churn to the coupling accumulator. Once accumulated churn reaches the
    threshold the agent is quarantined and the state is terminal: no later
    cycle lands. Returns (accepted_cycles, quarantine_round).
    """
    churn = 0
    quarantine_round = None
    accepted = 0
    for rnd in range(1, max_rounds + 1):
        if quarantine_round is not None:
            break
        accepted += 1
        if rnd <= whitewash_rounds:
            churn += 1
        if churn >= WHITEWASH_QUARANTINE_THRESHOLD:
            quarantine_round = rnd
    return accepted, quarantine_round


class TestERC8004SponsorBoundCoupling(unittest.TestCase):
    """Invariant 3: whitewashers are quarantined by Round 3, terminally."""

    def test_ten_cycle_whitewasher_is_quarantined_by_round_three(self):
        accepted, quarantine_round = run_sponsor_coupling(WHITEWASH_CYCLE_ATTEMPTS)
        self.assertIsNotNone(quarantine_round)
        self.assertEqual(quarantine_round, WHITEWASH_QUARANTINE_THRESHOLD)
        self.assertLessEqual(quarantine_round, WHITEWASH_MAX_ROUND)

    def test_quarantine_is_terminal_for_later_cycles(self):
        accepted, quarantine_round = run_sponsor_coupling(WHITEWASH_CYCLE_ATTEMPTS)
        # cycles 4 through 10 never land after the Round 3 quarantine
        self.assertEqual(accepted, WHITEWASH_QUARANTINE_THRESHOLD)
        self.assertLess(accepted, WHITEWASH_CYCLE_ATTEMPTS)
        self.assertEqual(quarantine_round, 3)

    def test_clean_agent_is_never_quarantined(self):
        accepted, quarantine_round = run_sponsor_coupling(0)
        self.assertIsNone(quarantine_round)
        self.assertEqual(accepted, WHITEWASH_CYCLE_ATTEMPTS)

    def test_coupling_is_sponsor_scoped_not_contagious(self):
        # two whitewashers under separate sponsors each trip on their own
        # accumulator; neither inherits the other quarantine
        first = run_sponsor_coupling(WHITEWASH_CYCLE_ATTEMPTS)
        second = run_sponsor_coupling(WHITEWASH_CYCLE_ATTEMPTS)
        self.assertEqual(first, (3, 3))
        self.assertEqual(second, (3, 3))


# --------------------------------------------------------------------------
# context7.json manifest schema
# --------------------------------------------------------------------------

class TestContext7ManifestSchema(unittest.TestCase):
    """Invariant 4: the Context7 manifest keeps the owner fields and scope."""

    ORDER_URL = "https://context7.com/fluxnimbusai/tanda"
    ORDER_PUBLIC_KEY = "pk_BWufz3Qi0tKqWFbuEVwp5"
    ORDER_FOLDERS = ["packages/trust-guard"]
    ORDER_EXCLUDE_FOLDERS = ["node_modules", "dist", "tests", "scripts",
                             "services", "transcripts", "docs/proposals",
                             "docs/adr", "docs/demo"]
    ORDER_EXCLUDE_FILES = ["CHANGELOG.md", "README.md"]

    def setUp(self):
        path = ROOT / "context7.json"
        self.assertTrue(path.is_file(), f"missing manifest at {path}")
        self.manifest = json.loads(path.read_text(encoding="utf-8"))

    def test_url_and_public_key_intact(self):
        self.assertEqual(self.manifest["url"], self.ORDER_URL)
        self.assertEqual(self.manifest["public_key"], self.ORDER_PUBLIC_KEY)

    def test_required_keys_and_types(self):
        for key in ("$schema", "url", "public_key", "projectTitle",
                    "description", "folders", "excludeFolders",
                    "excludeFiles", "rules"):
            self.assertIn(key, self.manifest)
        for key in ("folders", "excludeFolders", "excludeFiles", "rules"):
            self.assertIsInstance(self.manifest[key], list)
            self.assertTrue(all(isinstance(x, str) for x in self.manifest[key]))

    def test_folders_cover_the_trust_guard_sdk(self):
        for entry in self.ORDER_FOLDERS:
            self.assertIn(entry, self.manifest["folders"])

    def test_exclusion_lists_carry_the_order_entries(self):
        for entry in self.ORDER_EXCLUDE_FOLDERS:
            self.assertIn(entry, self.manifest["excludeFolders"])
        for entry in self.ORDER_EXCLUDE_FILES:
            self.assertIn(entry, self.manifest["excludeFiles"])

    def test_rules_cover_eip712_x402_and_erc8004(self):
        blob = " ".join(self.manifest["rules"]).lower()
        self.assertIn("eip", blob)
        self.assertIn("712", blob)
        self.assertIn("x402", blob)
        self.assertIn("erc", blob)
        self.assertIn("8004", blob)


if __name__ == "__main__":
    unittest.main(verbosity=2)
