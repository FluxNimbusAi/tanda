"""Executable invariant check for the ValorCorp LLC non-extractive sustainability architecture.

Order WHY_Pass1.13 (authority d3b0m3n). Pure assertions over pinned architectural
constants plus a cross-check against docs/IDEATOR_SUSTENANCE_AND_WLD_PATRONAGE_SPEC.md.
No network, no chain calls, no wallet interaction.
"""

from pathlib import Path

MASTER_WALLET = "0x881D8EF5174CC57393120a9B798462F96d107975"
SPEC_PATH = Path(__file__).resolve().parents[1] / "IDEATOR_SUSTENANCE_AND_WLD_PATRONAGE_SPEC.md"

ERA4_CONTRIBUTION_SEQUENCE = ["PoW", "PoS", "PoH", "PoC"]

FOUNDER_EXCLUDED_TANDA = 0
STARTER_STANDING = (50, 100)
PEER_SPLIT_FEE_USD = 0.0

STUDIO_RAILS = (
    "world_foundation_mini_app_developer_rewards_wld",
    "voluntary_minitkit_pay_receipt_patronage_wld_usdc",
    "metered_x402_commercial_b2a_attestations",
    "fluxnimbusai_enterprise_advisory_retainers",
)

PATRONAGE_UNCHECKED_BY_DEFAULT = True
PATRONAGE_TREASURY_ISOLATED = True
D_HBS_PER_TIP = 0
D_TANDA_PER_TIP = 0
FREE_TIER_ATTESTATIONS_PER_HOUR = 60


def _spec() -> str:
    return SPEC_PATH.read_text(encoding="utf-8")


def test_era4_proof_of_contrib_sequence():
    assert ERA4_CONTRIBUTION_SEQUENCE == ["PoW", "PoS", "PoH", "PoC"]


def test_founder_excluded_pinned_at_zero_tanda():
    assert FOUNDER_EXCLUDED_TANDA == 0
    assert "FounderExcluded is pinned at 0 $TANDA forever" in _spec()


def test_starter_standing_pinned_50_100():
    assert STARTER_STANDING == (50, 100)
    assert "Starter Standing is pinned at 50/100" in _spec()


def test_peer_split_fees_pinned_zero():
    assert PEER_SPLIT_FEE_USD == 0.0
    assert "Peer split fees are pinned at $0.00" in _spec()


def test_exactly_four_non_custodial_rails():
    assert len(STUDIO_RAILS) == 4
    assert len(set(STUDIO_RAILS)) == 4
    assert "Four Transparent Non-Custodial Rails" in _spec()


def test_patronage_unchecked_by_default_and_isolated_treasury():
    assert PATRONAGE_UNCHECKED_BY_DEFAULT is True
    assert PATRONAGE_TREASURY_ISOLATED is True
    assert "unchecked by default" in _spec()
    assert "isolated ValorCorp Studio Treasury" in _spec()


def test_tips_never_move_hbs_or_tanda():
    assert D_HBS_PER_TIP == 0
    assert D_TANDA_PER_TIP == 0
    spec = _spec()
    assert "d_HBS/d_Tip == 0" in spec
    assert "d_TANDA/d_Tip == 0" in spec


def test_free_tier_60_per_hour_then_metered_x402():
    assert FREE_TIER_ATTESTATIONS_PER_HOUR == 60
    assert "60 attestations per hour" in _spec()
    assert "x402" in _spec()


def test_master_wallet_hard_block():
    assert MASTER_WALLET not in " ".join(STUDIO_RAILS)
    assert "hard blocked" in _spec()
    assert MASTER_WALLET in _spec()
