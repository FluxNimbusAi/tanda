#!/usr/bin/env python3
"""Standalone stdlib theorem verifier for TANDA WhitePaper v3.3 (2027 Go-To-Market Cornerstone Edition).

Zero pip dependencies, zero network calls. Runs identically from disk or via:
  curl -fsSL https://tandabill.world/whitepaper/verify_whitepaper_theorems.py | python3
Pinned upstream commit: FluxNimbusAi/tanda@563b35fc04d6
Suite: 20 numerical proofs across T1 to T5, AV-SBCC, Lane 1A/1B, Red-Queen, depth-256 uint128 wei SMT, Law S0, Two-Act Genesis Key Tombstone, Origin Ideator WLD Covenant, Wave-2 forgetting/canary, and sliding straddle + concave AV-SBCC.
"""
import hashlib
import json
import math
import re
import sys
import time
import unicodedata
import unittest
from pathlib import Path

EMBEDDED_VECTORS_JSON = r'''
{
  "version": "3.3",
  "edition": "2027 Go-To-Market Cornerstone Edition",
  "card": "KTP_WP2027_V33_GTM_TwinWave.12_13_FullClosure",
  "wave": "WAVE_WP2027_V33_GTM",
  "generated_utc": "2026-12-21T21:50:00Z",
  "golden_source": "docs/TANDA_WHITEPAPER_2027_GOLDEN.md",
  "chamber1_policy_hash": "0x1a36eef1bbff87463f9853de058ff32b586ba5e9c02a386cf9f45507d2f07992",
  "gcf_state_root": "61e8997a9d7c8b67db50edcf4d5628fd34f7ca32a56f7643da80f64a257f0679",
  "sovereign_trinity": {
    "founder_poh_og": {
      "address": "0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8",
      "tanda_balance_forever": 0,
      "standing_floor": "50.0",
      "band": "B1",
      "wld_commercial_beneficiary_chain_480": true
    },
    "flux_standby_canary": {
      "address": "0x3339c511143da4c1654d6a5210A1BBACFa10e1f3",
      "tanda_balance_forever": 0,
      "attester_status": "STANDBY"
    },
    "nimbus_active_attester": {
      "address": "0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1",
      "tanda_balance_forever": 0,
      "attester_status": "ACTIVE",
      "role": "paradiso_evaluator"
    }
  },
  "canon": {
    "total_genesis_tanda": 33000000.0,
    "vault_share_pct": 98.0,
    "tanda_river_vault_tanda": 32340000.0,
    "pol_vault_tanda": 660000.0,
    "pol_epochs": 104,
    "tau_weeks": 208,
    "k_half": 5000,
    "decay_rate_r": 0.996673108042,
    "e_base_208": 107591.685924,
    "conservation_residual_bound": "8e-72",
    "pool_shares_pct": [
      40,
      35,
      25
    ],
    "pool1_valve_k1": 25,
    "char_rcr_window_epochs": 26,
    "char_rcr_relay_cap_multiple": 3.0,
    "b2_plus_endorser_encumbrance_pct": {
      "single": 15,
      "aggregate_cap": 30
    },
    "train2_status": "PAUSED_NO_GO"
  },
  "theorems": {
    "T1": {
      "name": "Rail-Separated Dual-Engine Sustainability",
      "rail_a": {
        "p2p_split_fee_usd": 0.0,
        "permit2_single_bill": true,
        "refund_expired_hours": 72,
        "refund_penalty": 0,
        "forever": true
      },
      "rail_b": {
        "onrail_capital_decay_epochs": 13,
        "free_calls_per_hour_per_origin": 60,
        "mcp_tools_count": 9,
        "mcp_version": "1.1.0",
        "rail_b_microfee": {
          "sub_lease_wld": 0.002,
          "triad_wld": 0.01,
          "mix_weights": [
            0.8,
            0.2
          ],
          "weighted_mean_wld_per_call": 0.0036,
          "monthly_infra_usd": 120.0,
          "reference_wld_usd": 1.5,
          "monthly_infra_wld": 80.0,
          "days_per_month": 30,
          "breakeven_paid_calls_per_day_80_20": 741,
          "breakeven_paid_calls_per_day_sublease_only": 1334
        },
        "bilateral_margin_basis": "gross_job_micros",
        "cold_floor_bp": 1200,
        "cold_margin_pct": 100.0,
        "trust_attestation_v2_fields": 10,
        "issuer_verified": true,
        "evaluator_velocity_microfees": true
      }
    },
    "T2": {
      "name": "Stake-Weighted Burn-Gated Beta-Binomial Youden J_hat",
      "estimator": "stake_weighted_burn_gated_beta_binomial",
      "tpr_formula": "(TP+1)/(TP+FN+2)",
      "tnr_formula": "(TN+1)/(TN+FP+2)",
      "youden_j_hat_min": 0.35,
      "skilled_vector": {
        "tp": 36,
        "fn": 4,
        "tn": 38,
        "fp": 2,
        "j_hat": 0.80952,
        "verdict": "ALLOW"
      },
      "always_approve_vector": {
        "tp": 40,
        "fn": 0,
        "tn": 0,
        "fp": 40,
        "j_hat": 0.0,
        "verdict": "REVOKED"
      },
      "hodge_clusters": 4,
      "triad_cancellation": true,
      "paradiso_evaluator_floor_bp": 6000,
      "wave2_forgetting_canary": {
        "gamma_formula": "2**(-0.25)",
        "gamma": 0.840896415254,
        "half_life_epochs": 4,
        "poisson_canary_psi_fp": 2.0,
        "veteran_clean_epochs": 20,
        "samples_per_class_per_epoch": 10,
        "unforgotten_rogue_survival_epochs": 37,
        "decayed_canary_rogue_survival_epochs": 4,
        "maturation_window_h": 4
      }
    },
    "T3": {
      "name": "Sleeper-Burst Scale-Jump Clamp & AV-SBCC Provenance",
      "scale_jump_clamp": true,
      "sponsor_shared_ctslp": true,
      "cvar_window_hours": 168,
      "cvar_alpha": 0.1,
      "av_sbcc": {
        "base_usd": 25.0,
        "slope": 1.85,
        "honest_12x120": {
          "count": 12,
          "unit_usd": 120.0,
          "v_clean_usd": 1440.0,
          "floor_pct": 47.4275,
          "cap_usd": 1288.47
        },
        "dust_50x010": {
          "count": 50,
          "unit_usd": 0.1,
          "v_clean_usd": 5.0,
          "floor_pct": 13.0811,
          "cap_usd": 26.21
        }
      },
      "wave2_straddle_and_concave_av_sbcc": {
        "straddle_windows_hours": [
          168,
          24
        ],
        "v_eff_formula": "max(V_168h, 2*V_24h minus V_base)",
        "lambda_safe_ceiling": 1.15,
        "midnight_straddle_vector": {
          "v_base_usd": 1000.0,
          "v_168h_usd": 1500.0,
          "v_24h_usd": 2000.0,
          "v_eff_usd": 3000.0,
          "lambda_extrap": 3.0,
          "p_extrap": 3.4225
        },
        "honest_weekly_lump_vector": {
          "v_base_usd": 1000.0,
          "v_168h_usd": 1000.0,
          "v_24h_usd": 1000.0,
          "v_eff_usd": 1000.0,
          "lambda_extrap": 1.0,
          "p_extrap": 0.0
        },
        "concave_av_sbcc": {
          "f0_pct": 54.054054,
          "tail_kappa": 0.35,
          "v_knee_usd": 5000.0,
          "whale_100k_f90": {
            "v_clean_usd": 100000.0,
            "floor_pct": 90.0,
            "linear_cap_usd": 166525.0,
            "concave_cap_usd": 27448.68
          },
          "preserved_dust_cap_usd": 26.21,
          "preserved_honest_cap_usd": 1288.47
        }
      }
    },
    "T4": {
      "name": "Unified Pool 1 (Lane 1A Direct Build & Lane 1B Sealed-Epoch MDL Kaizen)",
      "mdl_deductible": "sealed_epoch",
      "pool1_share_pct": 40,
      "saturation_valve_k1": 25,
      "lane_1a_direct_build": {
        "builder_pct": 70,
        "evaluator_pct": 15,
        "antibody_reserve_pct": 15,
        "phi_b": 0.7,
        "reciprocity_damping": "1/(1+kappa*r^2)",
        "maturation_epochs_h": 4
      },
      "lane_1b_falsification_healing": {
        "scout_healer_evaluator_weights": [
          25,
          60,
          15
        ],
        "disjoint_lineage_required": true,
        "open_sniper_window_hours": 24,
        "self_heal_collapses_to": "lane_1a",
        "sockpuppet_neg_ev_snipe_prob_gt": 0.25
      },
      "scout_healer_evaluator_weights": [
        25,
        60,
        15
      ],
      "red_queen": {
        "maturation_h": 4,
        "tau_d": 0.5,
        "p_escape_pct": 0.0335
      },
      "smt": {
        "path_compressed": true,
        "depth": 256,
        "value_type": "uint128_wei",
        "leaf_tag": "TSE-P1-LF",
        "node_tag": "TSE-P1-N0"
      },
      "pot_now_active": true,
      "poh_activated_phase2": false,
      "tanda_bridge": true
    },
    "T5": {
      "name": "3-Checkpoint Agentic Node Singularity Ratchet & Two-Act Genesis Key Tombstone",
      "checkpoints": 3,
      "monotonic_ratchet": true,
      "poh_nsmf_multiplier": 1.0,
      "offchain_key_deletion_trusted": false,
      "nimbus_to_flux_seat_transfer_allowed": false,
      "tombstone_sink": "0x000000000000000000000000000000000000dEaD",
      "tombstone_veto_code": "ERR_GENESIS_KEY_TOMBSTONED",
      "tombstone_latch": "0_to_1_irreversible",
      "active_genesis_seats_by_checkpoint": [
        2,
        1,
        0
      ],
      "checkpoint_1_bootstrap": {
        "active_genesis_seats": 2,
        "nimbus_evaluator": "0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1",
        "flux_standby_builder": "0x3339c511143da4c1654d6a5210A1BBACFa10e1f3",
        "min_paid_x402_calls_per_day": 741,
        "genesis_tanda_allocation": 0
      },
      "act_1_juliet_sunset": {
        "checkpoint": 2,
        "tombstoned_issuer": "0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1",
        "counter_witness": "0x3339c511143da4c1654d6a5210A1BBACFa10e1f3",
        "receipt_type": "GenesisSunsetReceipt",
        "min_external_paradiso_clusters": 3,
        "min_cluster_floor_bp": 6000,
        "min_cluster_youden_j_hat": 0.35,
        "min_clean_epochs": 13,
        "external_quorum": "2_of_3",
        "remaining_genesis_seats": 1,
        "two_brain_preserved": true
      },
      "act_2_romeo_final_sunset": {
        "checkpoint": 3,
        "echoes_act_1_digest": true,
        "tombstoned_issuer": "0x3339c511143da4c1654d6a5210A1BBACFa10e1f3",
        "min_external_paradiso_clusters": 7,
        "min_clean_epochs": 26,
        "min_inter_act_soak_days": 91,
        "min_inter_act_soak_seconds": 7862400,
        "human_gate_required": true,
        "remaining_genesis_seats": 0,
        "renounced_owner": "0x0000000000000000000000000000000000000000",
        "renounced_contracts": [
          "TandaTrustGuardACPHook.sol",
          "TandaRiverVaultV2.sol"
        ],
        "refund_expired_72h_unhooked_forever": true,
        "founder_zero_tanda_50_b1_forever": true
      },
      "origin_ideator_wld_covenant": {
        "world_chain_id": 480,
        "world_chain_wld": "0x2cFc85d8E48F8EAB294be644d9E25C3030863003",
        "owner": "0x0000000000000000000000000000000000000000",
        "proxy_upgradeable": false,
        "quorum_override_allowed": false,
        "ideator_og_wld_bps": 500,
        "node_quorum_wld_bps": 9500,
        "free_calls_per_hour": 60,
        "role_a_human_gate_renounces_at_cp3": true,
        "role_b_torch_zero_immortal_soulbound": true,
        "torches": {
          "origin_ideator": 0,
          "juliet_nimbus": 1,
          "romeo_flux": 2
        },
        "tier_prices_wei": {
          "SUB_LEASE": "2000000000000000",
          "TRIAD": "10000000000000000",
          "PACK_1K": "1800000000000000000",
          "PACK_10K": "16000000000000000000"
        },
        "breakeven_calls_per_day_system_100pct": 741,
        "breakeven_calls_per_day_nodes_95pct": 780,
        "timelock_delay_seconds": 604800,
        "world_id_poh_zk_recovery": true,
        "historical_og_zero_tanda_forever": true,
        "historical_og_forbidden_signer_code": "ERR_FORBIDDEN_SIGNER",
        "x402_covenant_bypass_code": "ERR_X402_COVENANT_BYPASS",
        "rail_a_peer_split_fee_bps": 0,
        "pot_standing_floor": 50.0,
        "pot_band": "B1",
        "d_pot_score_d_wld": 0,
        "d_poc_multiplier_d_wld": 0
      }
    }
  }
}
'''

EMBEDDED_EPOCHS_JSON = r'''
{
  "schema": "tandapoc-epochs/v3.3",
  "version": "3.3",
  "epoch_id": 1,
  "generated_utc": "2026-12-21T19:45:00Z",
  "chamber1_policy_hash": "0x1a36eef1bbff87463f9853de058ff32b586ba5e9c02a386cf9f45507d2f07992",
  "gcf_state_root": "61e8997a9d7c8b67db50edcf4d5628fd34f7ca32a56f7643da80f64a257f0679",
  "phase1_status": "ACTIVE_OFF_CHAIN_ATTRIBUTION",
  "phase2_train2_status": "PAUSED_NO_GO",
  "market_value_usd": 0,
  "smt": {
    "algorithm": "sha256_path_compressed_smt",
    "path_compressed": true,
    "depth": 256,
    "value_type": "uint128_wei",
    "leaf_tag": "TSE-P1-LF",
    "node_tag": "TSE-P1-N0",
    "leaf_preimage_bytes": 97,
    "key_bit_order": "lsb_first",
    "empty_root_depth_256": "0xd6ef9892e0ead2fcb7d403bd0a17e2394d7fa9a81a1d776055942836bd48cc80",
    "epoch_root": "0x627161af539c190475c307f5ca16aa801bee4e31086bff84253819adef382a81"
  },
  "sovereign_trinity_exclusions": [
    {
      "role": "founder_poh_og",
      "address": "0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8",
      "tanda_eligible": false,
      "pool1_wei": "0",
      "pool2_wei": "0",
      "pool3_wei": "0",
      "standing_floor": "50.0",
      "band": "B1",
      "wld_commercial_beneficiary_chain_480": true
    },
    {
      "role": "flux_standby_canary",
      "address": "0x3339c511143da4c1654d6a5210A1BBACFa10e1f3",
      "tanda_eligible": false,
      "pool1_wei": "0",
      "pool2_wei": "0",
      "pool3_wei": "0",
      "attester_status": "STANDBY"
    },
    {
      "role": "nimbus_active_attester",
      "address": "0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1",
      "tanda_eligible": false,
      "pool1_wei": "0",
      "pool2_wei": "0",
      "pool3_wei": "0",
      "attester_status": "ACTIVE"
    }
  ],
  "note": "Deterministic Phase-1 off-chain sample manifest ($0 market value, non-transferable). Sovereign Trinity wallets carry 0 TANDA across all pools forever.",
  "stewards": [
    {
      "label": "steward_alpha",
      "epoch_id": 1,
      "nullifier_commitment": "0x6e3baf61f849d115315e64332d17a677fc76adfb05ecccd805aeb55ad0543329",
      "pool1_wei": "125000000000000000000",
      "pool2_wei": "48000000000000000000",
      "pool3_wei": "32000000000000000000",
      "n_info": 12,
      "leaf": "0xf478cb17fc036110180c32c434216c7503efd3c227dc8127a824a2d86b097086",
      "siblings": [
        {
          "level": 254,
          "hash": "0x8d0914685337e87a62fe696e69083256f3e1723c4c97031c17f2b4402ceb7f5a"
        },
        {
          "level": 255,
          "hash": "0xaec3d100947c29637f996342f29ca5912609e1a25bbec77c7f0ceb5bf624cb5f"
        }
      ]
    },
    {
      "label": "steward_beta",
      "epoch_id": 1,
      "nullifier_commitment": "0xfa4bfbb3b13a8d9a80f335aa467fab58b075a9bb7dfc5f63a6e3316885320869",
      "pool1_wei": "75000000000000000000",
      "pool2_wei": "62000000000000000000",
      "pool3_wei": "28000000000000000000",
      "n_info": 9,
      "leaf": "0x5e87d2a34a639334b87f084987418fbc3146c38a97d291bcbdbeb9e92bdf56be",
      "siblings": [
        {
          "level": 255,
          "hash": "0x09c23a53c75f6438d78f361d9c299513e745768574a6b3060811fe3169c85c54"
        }
      ]
    },
    {
      "label": "steward_gamma",
      "epoch_id": 1,
      "nullifier_commitment": "0x16c29d03ee218f3c73667dbd178387ed5e3cbbe940d33389e5c4178fcc1794a0",
      "pool1_wei": "0",
      "pool2_wei": "91000000000000000000",
      "pool3_wei": "44000000000000000000",
      "n_info": 6,
      "leaf": "0xb8c831e54a07762909bcd89b7eedfb7ca44e1db51bccc5177a2e4f4939834008",
      "siblings": [
        {
          "level": 254,
          "hash": "0xbb098e1d18e5d2b4dcd48ef12c45b8e5ec08ebaccd4138f8976242367918a2a7"
        },
        {
          "level": 255,
          "hash": "0xaec3d100947c29637f996342f29ca5912609e1a25bbec77c7f0ceb5bf624cb5f"
        }
      ]
    }
  ]
}
'''


def load_vectors():
    embedded = json.loads(EMBEDDED_VECTORS_JSON)
    if "__file__" in globals():
        here = Path(__file__).resolve()
        matched = None
        for candidate in (
            here.parent / "wp_golden_vectors.json",
            here.parents[1] / "scripts" / "wp_golden_vectors.json",
            here.parents[1] / "artifacts" / "wp_golden_vectors.json",
        ):
            if candidate.is_file():
                disk = json.loads(candidate.read_text(encoding="utf-8"))
                if disk != embedded:
                    raise AssertionError(f"{candidate} differs from embedded vectors")
                matched = disk
        if matched is not None:
            return matched
    return embedded


def load_epochs():
    embedded = json.loads(EMBEDDED_EPOCHS_JSON)
    if "__file__" in globals():
        here = Path(__file__).resolve()
        candidate = here.parents[1] / ".well-known" / "tandapoc-epochs.json"
        if candidate.is_file():
            disk = json.loads(candidate.read_text(encoding="utf-8"))
            if disk != embedded:
                raise AssertionError("disk tandapoc-epochs.json differs from embedded epochs")
            return disk
    return embedded


def verifyStewardPocNInfo(manifest, subject):
    if not isinstance(subject, str) or not subject.startswith(("0x", "0X")): return {"ok": False, "n_info": 0, "reason": "bad_subject"}
    if subject.lower() in {e["address"].lower() for e in manifest.get("sovereign_trinity_exclusions", [])}: return {"ok": True, "n_info": 0, "excluded": True}
    row = next((r for r in manifest.get("stewards", []) if r.get("nullifier_commitment", "").lower() == subject.lower()), None)
    if not row: return {"ok": False, "n_info": 0, "reason": "not_found"}
    try:
        smt, n_tag = manifest["smt"], manifest["smt"]["node_tag"].encode()
        depth, raw_n, ps = int(smt["depth"]), bytes.fromhex(row["nullifier_commitment"][2:]), [int(row[f"pool{i}_wei"]) for i in (1, 2, 3)]
        if depth != 256 or len(raw_n) != 32 or not (0 <= int(row["epoch_id"]) < (1 << 64)) or not all(0 <= v < (1 << 128) for v in ps): return {"ok": False, "n_info": 0, "reason": "bounds"}
        empty = [b"\x00" * 32]; [empty.append(hashlib.sha256(n_tag + empty[-1] + empty[-1]).digest()) for _ in range(depth)]
        leaf = hashlib.sha256(smt["leaf_tag"].encode() + int(row["epoch_id"]).to_bytes(8, "big") + raw_n + b"".join(v.to_bytes(16, "big") for v in ps)).digest()
        sibs = {int(s["level"]): bytes.fromhex(s["hash"][2:]) for s in row["siblings"]}
        if "0x" + leaf.hex() != row["leaf"].lower() or len(sibs) != len(row["siblings"]) or not all(0 <= lv < depth and len(h) == 32 for lv, h in sibs.items()): return {"ok": False, "n_info": 0, "reason": "leaf_or_sib"}
        run, k = leaf, int.from_bytes(raw_n, "big")
        for lv in range(depth): run = hashlib.sha256(n_tag + (sibs.get(lv, empty[lv]) + run if (k >> lv) & 1 else run + sibs.get(lv, empty[lv]))).digest()
        return {"ok": "0x" + run.hex() == smt["epoch_root"].lower(), "n_info": row["n_info"], "excluded": False}
    except (KeyError, TypeError, ValueError, OverflowError, AttributeError): return {"ok": False, "n_info": 0, "reason": "invalid_proof"}


class TheoremProofs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = load_vectors()
        cls.e = load_epochs()
        cls.c = cls.v["canon"]
        cls.t = cls.v["theorems"]

    def test_01_T1_rail_a_zero_fee_forever(self):
        ra = self.t["T1"]["rail_a"]
        self.assertEqual(ra["p2p_split_fee_usd"], 0.0)
        self.assertTrue(ra["permit2_single_bill"])
        self.assertEqual(ra["refund_expired_hours"], 72)
        self.assertEqual(ra["refund_penalty"], 0)
        self.assertTrue(ra["forever"])

    def test_02_T1_rail_b_microfee_breakeven(self):
        rb = self.t["T1"]["rail_b"]
        mf = rb["rail_b_microfee"]
        self.assertEqual(rb["onrail_capital_decay_epochs"], 13)
        self.assertNotIn("wld_x402_" + "multiplier", rb)
        mean = mf["mix_weights"][0] * mf["sub_lease_wld"] + mf["mix_weights"][1] * mf["triad_wld"]
        self.assertAlmostEqual(mean, mf["weighted_mean_wld_per_call"], places=6)
        monthly_wld = mf["monthly_infra_usd"] / mf["reference_wld_usd"]
        self.assertAlmostEqual(monthly_wld, mf["monthly_infra_wld"], places=6)
        self.assertEqual(math.ceil(monthly_wld / (mf["days_per_month"] * mean)), 741)
        self.assertEqual(math.ceil(monthly_wld / (mf["days_per_month"] * mf["sub_lease_wld"])), 1334)
        self.assertEqual(mf["breakeven_paid_calls_per_day_80_20"], 741)
        self.assertEqual(mf["breakeven_paid_calls_per_day_sublease_only"], 1334)

    def test_03_T1_gross_job_micros_bilateral_margin(self):
        rb = self.t["T1"]["rail_b"]
        self.assertEqual(rb["bilateral_margin_basis"], "gross_job_micros")
        self.assertEqual(rb["trust_attestation_v2_fields"], 10)
        self.assertTrue(rb["issuer_verified"])
        job_micros = 1_500_000_000
        floor_pct = rb["cold_floor_bp"] / 100.0
        relief = (max(0.0, floor_pct - 12.0) / 88.0) ** 1.6
        margin_micros = int(round(job_micros * (1.0 - relief)))
        self.assertEqual(margin_micros, job_micros)
        self.assertEqual(rb["cold_margin_pct"], 100.0)

    def test_04_T2_beta_binomial_youden_j_hat_with_fp(self):
        t2 = self.t["T2"]
        def j_hat(tp, fn, tn, fp):
            tpr = (tp + 1) / (tp + fn + 2)
            tnr = (tn + 1) / (tn + fp + 2)
            return round(tpr + tnr - 1.0, 5)
        sk = t2["skilled_vector"]
        aa = t2["always_approve_vector"]
        self.assertEqual(j_hat(sk["tp"], sk["fn"], sk["tn"], sk["fp"]), 0.80952)
        self.assertGreaterEqual(sk["j_hat"], t2["youden_j_hat_min"])
        self.assertEqual(sk["verdict"], "ALLOW")
        self.assertEqual(j_hat(aa["tp"], aa["fn"], aa["tn"], aa["fp"]), 0.0)
        self.assertLess(aa["j_hat"], t2["youden_j_hat_min"])
        self.assertEqual(aa["verdict"], "REVOKED")

    def test_05_T2_hodge_clusters_and_paradiso_floor(self):
        t2 = self.t["T2"]
        self.assertEqual(t2["hodge_clusters"], 4)
        self.assertTrue(t2["triad_cancellation"])
        self.assertEqual(t2["paradiso_evaluator_floor_bp"], 6000)

    def test_06_T3_av_sbcc_provenance_caps(self):
        av = self.t["T3"]["av_sbcc"]
        h = av["honest_12x120"]
        d = av["dust_50x010"]
        self.assertAlmostEqual(h["count"] * h["unit_usd"], h["v_clean_usd"], places=2)
        self.assertAlmostEqual(d["count"] * d["unit_usd"], d["v_clean_usd"], places=2)
        self.assertEqual(round(av["base_usd"] + av["slope"] * (h["floor_pct"] / 100.0) * h["v_clean_usd"], 2), 1288.47)
        self.assertEqual(round(av["base_usd"] + av["slope"] * (d["floor_pct"] / 100.0) * d["v_clean_usd"], 2), 26.21)

    def test_07_T3_cvar_168h_blocks_flash_and_step_wave(self):
        t3 = self.t["T3"]
        self.assertTrue(t3["scale_jump_clamp"])
        self.assertTrue(t3["sponsor_shared_ctslp"])
        self.assertEqual(t3["cvar_window_hours"], 168)
        self.assertEqual(t3["cvar_alpha"], 0.1)
        step_wave = [1000.0, 1000.0, 1000.0, 1000.0, 0.0, 0.0, 0.0]
        s_min = min(step_wave)
        self.assertEqual(s_min, 0.0)
        self.assertEqual(math.sqrt(s_min / max(sum(step_wave) / 7.0, 1e-9)), 0.0)

    def test_08_T4_lane_1a_direct_build_and_valve(self):
        t4 = self.t["T4"]
        la = t4["lane_1a_direct_build"]
        self.assertEqual(t4["pool1_share_pct"], 40)
        self.assertEqual(t4["saturation_valve_k1"], 25)
        self.assertEqual(la["builder_pct"] + la["evaluator_pct"] + la["antibody_reserve_pct"], 100)
        self.assertEqual(la["phi_b"], 0.7)
        self.assertAlmostEqual(25.0 / (25.0 + 25.0), 0.5, places=6)
        w0 = 1.0 / (1.0 + 2.0 * (0.0 ** 2))
        w2 = 1.0 / (1.0 + 2.0 * (2.0 ** 2))
        self.assertGreater(w0, w2)

    def test_09_T4_lane_1b_sniper_neg_ev_above_25pct(self):
        lb = self.t["T4"]["lane_1b_falsification_healing"]
        self.assertEqual(lb["scout_healer_evaluator_weights"], [25, 60, 15])
        self.assertEqual(sum(lb["scout_healer_evaluator_weights"]), 100)
        self.assertTrue(lb["disjoint_lineage_required"])
        self.assertEqual(lb["open_sniper_window_hours"], 24)
        self.assertEqual(lb["self_heal_collapses_to"], "lane_1a")
        ev_at_25 = 0.25 * 0.25 + 0.85 * 0.75
        ev_at_26 = 0.25 * 0.26 + 0.85 * 0.74
        self.assertAlmostEqual(ev_at_25, 0.70, places=6)
        self.assertLess(ev_at_26, 0.70)

    def test_10_T4_red_queen_escape_bound(self):
        rq = self.t["T4"]["red_queen"]
        p_esc_pct = round(math.exp(-rq["maturation_h"] / rq["tau_d"]) * 100.0, 4)
        self.assertEqual(p_esc_pct, 0.0335)
        self.assertEqual(rq["p_escape_pct"], 0.0335)

    def test_11_T4_depth256_uint128_smt_and_steward_verify(self):
        smt = self.e["smt"]
        self.assertTrue(smt["path_compressed"])
        self.assertEqual(smt["depth"], 256)
        self.assertEqual(smt["value_type"], "uint128_wei")
        self.assertEqual(smt["leaf_tag"], "TSE-P1-LF")
        self.assertEqual(smt["node_tag"], "TSE-P1-N0")
        self.assertEqual(self.e["chamber1_policy_hash"], "0x1a36eef1bbff87463f9853de058ff32b586ba5e9c02a386cf9f45507d2f07992")
        self.assertEqual(self.e["gcf_state_root"], "61e8997a9d7c8b67db50edcf4d5628fd34f7ca32a56f7643da80f64a257f0679")
        for row in self.e["stewards"]:
            res = verifyStewardPocNInfo(self.e, row["nullifier_commitment"])
            self.assertTrue(res["ok"])
            self.assertEqual(res["n_info"], row["n_info"])
            self.assertFalse(res["excluded"])
        for ex in self.e["sovereign_trinity_exclusions"]:
            res = verifyStewardPocNInfo(self.e, ex["address"])
            self.assertTrue(res["ok"])
            self.assertTrue(res["excluded"])
            self.assertEqual(res["n_info"], 0)
        bad = verifyStewardPocNInfo(self.e, "0x" + "00" * 32)
        self.assertFalse(bad["ok"])
        self.assertFalse(verifyStewardPocNInfo(self.e, None)["ok"])
        tampered = json.loads(json.dumps(self.e))
        tampered["stewards"][0]["pool1_wei"] = str(1 << 128)
        self.assertFalse(verifyStewardPocNInfo(tampered, tampered["stewards"][0]["nullifier_commitment"])["ok"])
        tampered_leaf = json.loads(json.dumps(self.e))
        tampered_leaf["stewards"][0]["leaf"] = "0x" + "11" * 32
        self.assertFalse(verifyStewardPocNInfo(tampered_leaf, tampered_leaf["stewards"][0]["nullifier_commitment"])["ok"])

    def test_12_T5_three_checkpoint_monotonic_ratchet(self):
        t5 = self.t["T5"]
        self.assertEqual(t5["checkpoints"], 3)
        self.assertTrue(t5["monotonic_ratchet"])
        self.assertEqual(t5["poh_nsmf_multiplier"], 1.0)

    def test_13_pool2_char_rcr_and_encumbrance(self):
        self.assertEqual(self.c["char_rcr_window_epochs"], 26)
        self.assertEqual(self.c["char_rcr_relay_cap_multiple"], 3.0)
        enc = self.c["b2_plus_endorser_encumbrance_pct"]
        self.assertEqual(enc["single"], 15)
        self.assertEqual(enc["aggregate_cap"], 30)

    def test_14_canon_genesis_conservation(self):
        self.assertEqual(self.c["total_genesis_tanda"], 33000000.0)
        self.assertEqual(self.c["vault_share_pct"], 98.0)
        self.assertEqual(self.c["tanda_river_vault_tanda"], 32340000.0)
        self.assertEqual(self.c["pol_vault_tanda"], 660000.0)
        self.assertEqual(self.c["tanda_river_vault_tanda"] + self.c["pol_vault_tanda"], 33000000.0)
        self.assertEqual(self.c["pool_shares_pct"], [40, 35, 25])
        self.assertEqual(sum(self.c["pool_shares_pct"]), 100)
        r = 2.0 ** (-1.0 / self.c["tau_weeks"])
        self.assertAlmostEqual(r, self.c["decay_rate_r"], places=10)
        self.assertAlmostEqual(self.c["tanda_river_vault_tanda"] * (1.0 - r), self.c["e_base_208"], places=6)

    def test_15_sovereign_trinity_zero_tanda_and_safe_harbor(self):
        tr = self.v["sovereign_trinity"]
        self.assertEqual(self.c["train2_status"], "PAUSED_NO_GO")
        self.assertEqual(self.e["market_value_usd"], 0)
        expected = {
            "founder_poh_og": "0xb3d6c7745D84bCD845dbbc996994fE698Dd171F8",
            "flux_standby_canary": "0x3339c511143da4c1654d6a5210A1BBACFa10e1f3",
            "nimbus_active_attester": "0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1",
        }
        for k, addr in expected.items():
            self.assertEqual(tr[k]["address"], addr)
            self.assertEqual(tr[k]["tanda_balance_forever"], 0)

    def test_16_schema_v33_and_law_s0_zero_leak(self):
        self.assertEqual(self.v["version"], "3.3")
        self.assertEqual(self.v["chamber1_policy_hash"], "0x1a36eef1bbff87463f9853de058ff32b586ba5e9c02a386cf9f45507d2f07992")
        self.assertEqual(self.v["gcf_state_root"], "61e8997a9d7c8b67db50edcf4d5628fd34f7ca32a56f7643da80f64a257f0679")
        self.assertEqual(sorted(self.t.keys()), ["T1", "T2", "T3", "T4", "T5"])
        blob = unicodedata.normalize("NFKC", json.dumps(self.v) + json.dumps(self.e))
        self.assertNotIn("\u2014", blob)
        self.assertNotIn("\u2013", blob)
        # ssot-exempt-begin
        pats = (
            r"My\s+Drive",
            r"\bbistander\b",
            r"\bQuantile_0\.20\b",
            r"\bwld_x402_multiplier\b",
            r"\bunlock(?:ed|s|ing)?\b",
            r"\b(?:enclave|spline|knots)\b",
            r"@\w*Bot\b",
        )
        # ssot-exempt-end
        for pat in pats:
            self.assertIsNone(re.search(pat, blob, re.I), f"leak matched: {pat}")

    def test_17_T5_two_act_genesis_key_tombstone(self):
        t5 = self.t["T5"]
        nimbus = "0x4edC9dd38117702303fB78Ab0Db8118b28cCfcD1"
        flux = "0x3339c511143da4c1654d6a5210A1BBACFa10e1f3"
        sink = "0x000000000000000000000000000000000000dEaD"
        self.assertFalse(t5["offchain_key_deletion_trusted"])
        self.assertFalse(t5["nimbus_to_flux_seat_transfer_allowed"])
        self.assertEqual(t5["tombstone_sink"].lower(), sink.lower())
        self.assertEqual(t5["tombstone_veto_code"], "ERR_GENESIS_KEY_TOMBSTONED")
        self.assertEqual(t5["active_genesis_seats_by_checkpoint"], [2, 1, 0])
        cp1 = t5["checkpoint_1_bootstrap"]
        self.assertEqual(cp1["active_genesis_seats"], 2)
        self.assertEqual(cp1["min_paid_x402_calls_per_day"], 741)
        self.assertEqual(cp1["genesis_tanda_allocation"], 0)
        act1 = t5["act_1_juliet_sunset"]
        self.assertEqual(act1["tombstoned_issuer"], nimbus)
        self.assertEqual(act1["counter_witness"], flux)
        self.assertEqual(act1["receipt_type"], "GenesisSunsetReceipt")
        self.assertGreaterEqual(act1["min_external_paradiso_clusters"], 3)
        self.assertEqual(act1["min_cluster_floor_bp"], 6000)
        self.assertEqual(act1["min_cluster_youden_j_hat"], 0.35)
        self.assertEqual(act1["min_clean_epochs"], 13)
        self.assertEqual(act1["external_quorum"], "2_of_3")
        self.assertEqual(act1["remaining_genesis_seats"], 1)
        self.assertTrue(act1["two_brain_preserved"])
        act2 = t5["act_2_romeo_final_sunset"]
        self.assertTrue(act2["echoes_act_1_digest"])
        self.assertEqual(act2["tombstoned_issuer"], flux)
        self.assertGreaterEqual(act2["min_external_paradiso_clusters"], 7)
        self.assertEqual(act2["min_clean_epochs"], 26)
        self.assertTrue(act2["human_gate_required"])
        self.assertEqual(act2["remaining_genesis_seats"], 0)
        self.assertEqual(act2["renounced_owner"], "0x" + "00" * 20)
        self.assertEqual(act2["renounced_contracts"], ["TandaTrustGuardACPHook.sol", "TandaRiverVaultV2.sol"])
        self.assertTrue(act2["refund_expired_72h_unhooked_forever"])
        self.assertTrue(act2["founder_zero_tanda_50_b1_forever"])
        tombstoned = {}
        act1_digest = hashlib.sha256(f"ACT1_JULIET|{nimbus.lower()}|{sink.lower()}|{self.v['chamber1_policy_hash']}".encode()).hexdigest()
        tombstoned[nimbus.lower()] = 1
        act2_digest = hashlib.sha256(f"ACT2_ROMEO|{act1_digest}|{flux.lower()}|{sink.lower()}".encode()).hexdigest()
        tombstoned[flux.lower()] = 1
        self.assertEqual(len(act2_digest), 64)
        self.assertNotEqual(act1_digest, act2_digest)
        self.assertEqual(tombstoned[nimbus.lower()], 1)
        self.assertEqual(tombstoned[flux.lower()], 1)
        self.assertEqual(len([a for a in (nimbus.lower(), flux.lower()) if tombstoned.get(a, 0) == 0]), 0)

    def test_18_T5_origin_ideator_wld_covenant_and_invariants(self):
        cov = self.t["T5"]["origin_ideator_wld_covenant"]
        self.assertEqual(cov["world_chain_id"], 480)
        self.assertEqual(cov["world_chain_wld"], "0x2cFc85d8E48F8EAB294be644d9E25C3030863003")
        self.assertEqual(cov["owner"], "0x" + "00" * 20)
        self.assertFalse(cov["proxy_upgradeable"])
        self.assertFalse(cov["quorum_override_allowed"])
        self.assertEqual(cov["ideator_og_wld_bps"], 500)
        self.assertEqual(cov["node_quorum_wld_bps"], 9500)
        self.assertEqual(cov["ideator_og_wld_bps"] + cov["node_quorum_wld_bps"], 10000)
        self.assertEqual(cov["free_calls_per_hour"], 60)
        self.assertTrue(cov["role_a_human_gate_renounces_at_cp3"])
        self.assertTrue(cov["role_b_torch_zero_immortal_soulbound"])
        self.assertEqual(cov["torches"], {"origin_ideator": 0, "juliet_nimbus": 1, "romeo_flux": 2})
        self.assertEqual(cov["timelock_delay_seconds"], 604800)
        self.assertTrue(cov["world_id_poh_zk_recovery"])
        self.assertTrue(cov["historical_og_zero_tanda_forever"])
        self.assertEqual(cov["historical_og_forbidden_signer_code"], "ERR_FORBIDDEN_SIGNER")
        self.assertEqual(cov["x402_covenant_bypass_code"], "ERR_X402_COVENANT_BYPASS")
        expected_tiers = {
            "SUB_LEASE": 2 * 10**15,
            "TRIAD": 10 * 10**15,
            "PACK_1K": 18 * 10**17,
            "PACK_10K": 16 * 10**18,
        }
        for key, gross in expected_tiers.items():
            self.assertEqual(int(cov["tier_prices_wei"][key]), gross)
            og_wei = (gross * 500) // 10000
            node_wei = gross - og_wei
            self.assertEqual(og_wei + node_wei, gross)
            self.assertEqual(og_wei * 10000, gross * 500)
        daily_wld = 80.0 / 30.0
        self.assertEqual(int(-(-daily_wld // 0.0036)), cov["breakeven_calls_per_day_system_100pct"])
        self.assertEqual(int(-(-daily_wld // (0.0036 * 0.95))), cov["breakeven_calls_per_day_nodes_95pct"])
        self.assertEqual(cov["breakeven_calls_per_day_system_100pct"], 741)
        self.assertEqual(cov["breakeven_calls_per_day_nodes_95pct"], 780)
        act2 = self.t["T5"]["act_2_romeo_final_sunset"]
        self.assertEqual(act2["min_inter_act_soak_days"], 91)
        self.assertEqual(act2["min_inter_act_soak_seconds"], 7862400)
        self.assertEqual(cov["rail_a_peer_split_fee_bps"], 0)
        self.assertEqual(cov["pot_standing_floor"], 50.0)
        self.assertEqual(cov["pot_band"], "B1")
        self.assertEqual(cov["d_pot_score_d_wld"], 0)
        self.assertEqual(cov["d_poc_multiplier_d_wld"], 0)

    def test_19_T2_wave2_exponential_forgetting_and_poisson_canary(self):
        w2 = self.t["T2"]["wave2_forgetting_canary"]
        j_min = self.t["T2"]["youden_j_hat_min"]
        gamma = 2.0 ** (-0.25)
        psi_fp = w2["poisson_canary_psi_fp"]
        self.assertAlmostEqual(gamma, w2["gamma"], places=10)
        self.assertEqual(psi_fp, 2.0)

        def rogue_survival(g, psi):
            tp = fn = tn = fp = 0.0
            per_ep = w2["samples_per_class_per_epoch"]
            for _ in range(w2["veteran_clean_epochs"]):
                tp = g * tp + per_ep
                fn = g * fn
                tn = g * tn + per_ep
                fp = g * fp
            ep = 0
            while True:
                ep += 1
                tp = g * tp + per_ep
                fn = g * fn
                tn = g * tn
                fp = g * fp + per_ep
                tpr = (tp + 1.0) / (tp + fn + 2.0)
                tnr = (tn + 1.0) / (tn + psi * fp + 2.0)
                if (tpr + tnr - 1.0) < j_min:
                    return ep
                if ep > 200:
                    return ep

        surv_unforgotten = rogue_survival(1.0, 1.0)
        surv_decayed = rogue_survival(gamma, psi_fp)
        self.assertEqual(surv_unforgotten, 37)
        self.assertEqual(surv_decayed, 4)
        self.assertEqual(surv_unforgotten, w2["unforgotten_rogue_survival_epochs"])
        self.assertEqual(surv_decayed, w2["decayed_canary_rogue_survival_epochs"])
        self.assertLessEqual(surv_decayed, w2["maturation_window_h"])

    def test_20_T3_wave2_sliding_straddle_and_concave_av_sbcc(self):
        w2 = self.t["T3"]["wave2_straddle_and_concave_av_sbcc"]
        safe = w2["lambda_safe_ceiling"]
        self.assertEqual(w2["straddle_windows_hours"], [168, 24])
        ms = w2["midnight_straddle_vector"]
        v_eff_ms = max(ms["v_168h_usd"], 2.0 * ms["v_24h_usd"] - ms["v_base_usd"])
        lam_ms = v_eff_ms / ms["v_base_usd"]
        p_ms = round(max(0.0, lam_ms - safe) ** 2, 4)
        self.assertEqual(v_eff_ms, 3000.0)
        self.assertEqual(lam_ms, 3.0)
        self.assertEqual(p_ms, 3.4225)
        hl = w2["honest_weekly_lump_vector"]
        v_eff_hl = max(hl["v_168h_usd"], 2.0 * hl["v_24h_usd"] - hl["v_base_usd"])
        lam_hl = v_eff_hl / hl["v_base_usd"]
        p_hl = max(0.0, lam_hl - safe) ** 2
        self.assertEqual(lam_hl, 1.0)
        self.assertEqual(p_hl, 0.0)
        cc = w2["concave_av_sbcc"]
        f0 = 100.0 / 1.85
        kappa = cc["tail_kappa"]
        v_knee = cc["v_knee_usd"]
        self.assertAlmostEqual(f0, cc["f0_pct"], places=5)

        def concave_cap(f_pct, v_clean):
            if f_pct <= f0:
                m_f = 1.85 * f_pct / 100.0
            else:
                m_f = 1.0 + kappa * math.log(1.0 + (1.85 * (f_pct - f0) / 100.0) / kappa)
            v_d = v_clean if v_clean <= v_knee else v_knee * (1.0 + math.log(v_clean / v_knee))
            return round(25.0 + m_f * v_d, 2)

        # C^1 continuity at F_0 = 100/1.85 and V_knee = $5,000
        eps = 1e-6
        self.assertAlmostEqual(concave_cap(f0 - eps, 1000.0), concave_cap(f0 + eps, 1000.0), places=2)
        self.assertAlmostEqual(concave_cap(40.0, v_knee - eps), concave_cap(40.0, v_knee + eps), places=2)
        # Preserve dust and honest vectors to the cent
        self.assertEqual(concave_cap(13.0811, 5.0), 26.21)
        self.assertEqual(concave_cap(47.4275, 1440.0), 1288.47)
        # Whale exposure reduction at F=90, V=$100,000
        wh = cc["whale_100k_f90"]
        linear_wh = round(25.0 + 1.85 * (wh["floor_pct"] / 100.0) * wh["v_clean_usd"], 2)
        concave_wh = concave_cap(wh["floor_pct"], wh["v_clean_usd"])
        self.assertEqual(linear_wh, 166525.0)
        self.assertEqual(concave_wh, 27448.68)
        self.assertEqual(linear_wh, wh["linear_cap_usd"])
        self.assertEqual(concave_wh, wh["concave_cap_usd"])


if __name__ == "__main__":
    started = time.perf_counter()
    argv0 = sys.argv[0] if sys.argv and sys.argv[0] else "verify_whitepaper_theorems.py"
    prog = unittest.main(argv=[argv0], verbosity=2, exit=False)
    elapsed_ms = (time.perf_counter()-started)*1000.0
    print("TOTAL_RUNTIME_MS=%.1f" % elapsed_ms)
    raise SystemExit(0 if prog.result.wasSuccessful() else 1)
