#!/usr/bin/env python3
"""Unit and regression tests for services/cso_onchain_guardian.py.

Covers:
  - Clean World Chain Mainnet-480 bills (real DF-1 settled & D1 self-rescued receipts + healthy active escrow)
  - SC-1 multi-payer refundSettlement drain precursor (HIGH warning window + CRITICAL open drain window)
  - SC-2 owner seat wallet rotation hijack (decoded events, raw EVM logs, seat transitions, self-rotation safety)
  - SC-3 expiry extension stall (multi-settlement unresolved round + expiresAt horizon extension)
  - SC-4 spoofed non-canonical TandaRouter clone detection
  - Exact TandaRouter pauseNewActivity() (0x53ec61be) verification against contracts/TandaRouter.sol
  - Zero-key hardware-wallet Emergency Action Packet generation (cast send --ledger)
  - Loopback-bound local Strata AI analyst (temperature=0.0, STRATA_API_KEY non-leak, offline/--no-llm fallback)
  - Read-only JSON-RPC bill state decoding & CLI modes
"""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "services"))

import cso_onchain_guardian as cg  # noqa: E402


OWNER_WALLET = "0xF76b2c6eA85C30ef3562b471A1E33C8d57786D5F"
COPAYER_WALLET = "0x2cF606F6cA5a5159816AC3C55eed64c672e54a1b"
THIRD_WALLET = "0xdb96ca9fbCcD91dEFc27f3b3FD998c9d56Ae22aC"
ATTACKER_WALLET = "0xDeaD00000000000000000000000000000000bEEF"
SAMPLE_BILL = "0xAaAaAaAaAaAaAaAaAaAaAaAaAaAaAaAaAaAaAaAa"
BASE_TS = 1_796_700_000


class _FakeHTTPResponse:
    def __init__(self, payload: dict):
        self._raw = json.dumps(payload).encode("utf-8")

    def read(self, _limit: int = -1) -> bytes:
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class CsoOnchainGuardianTests(unittest.TestCase):
    def test_exact_tandarouter_pause_selector_against_solidity_source(self):
        proof = cg.verify_router_pause_selector(REPO_ROOT / "contracts" / "TandaRouter.sol")
        self.assertTrue(proof["source_verified"])
        self.assertTrue(proof["oz_pause_absent"])
        self.assertEqual(proof["function_name"], "pauseNewActivity")
        self.assertEqual(proof["function_signature"], "pauseNewActivity()")
        self.assertEqual(proof["selector"], "0x53ec61be")
        self.assertEqual(proof["resume_function_signature"], "resumeNewActivity()")
        self.assertEqual(proof["resume_selector"], "0x43b7acb1")
        # Confirm standard OpenZeppelin pause() is 0x8456cb59 and distinct from TandaRouter's A10 selector.
        self.assertEqual(cg.selector4("pause()"), "0x8456cb59")
        self.assertNotEqual(proof["selector"], "0x8456cb59")

    def test_verify_router_pause_selector_rejects_unexpected_oz_pause_surface(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad_sol = Path(tmp) / "TandaRouter.sol"
            bad_sol.write_text(
                "contract TandaRouter {\n"
                "  function pauseNewActivity() external {}\n"
                "  function resumeNewActivity() external {}\n"
                "  function pause() external {}\n"
                "}\n",
                encoding="utf-8",
            )
            with self.assertRaises(RuntimeError):
                cg.verify_router_pause_selector(bad_sol)

    def test_clean_mainnet480_real_receipts_and_healthy_active_bills(self):
        df1_path = REPO_ROOT / "proofs" / "mainnet480_settlement_receipts.json"
        d1_path = REPO_ROOT / "proofs" / "mainnet480_d1_refund_receipt.json"
        self.assertTrue(df1_path.exists())
        self.assertTrue(d1_path.exists())

        df1_report = cg.analyze_bills(json.loads(df1_path.read_text(encoding="utf-8")), now_ts=BASE_TS)
        self.assertEqual(df1_report["status"], "CLEAN")
        self.assertEqual(df1_report["findings_count"], 0)
        self.assertFalse(df1_report["guardian_response"]["action_required"])

        d1_report = cg.analyze_bills(json.loads(d1_path.read_text(encoding="utf-8")), now_ts=BASE_TS)
        self.assertEqual(d1_report["status"], "CLEAN")
        self.assertEqual(d1_report["findings_count"], 0)
        self.assertFalse(d1_report["guardian_response"]["action_required"])

        # Healthy multi-payer bill only 2h into its 72h MAX_HOLD window (outside 12h warning window).
        healthy_active = {
            "bill": SAMPLE_BILL,
            "chainId": 480,
            "owner": OWNER_WALLET,
            "router": cg.CANONICAL_ROUTER,
            "token": cg.CANONICAL_USDC,
            "escrowBalance": 0,
            "settlementInitiated": True,
            "createdAt": BASE_TS - 7200,
            "expiresAt": BASE_TS - 7200 + cg.MAX_HOLD_SECONDS,
            "pulled": {OWNER_WALLET: 250_000, COPAYER_WALLET: 250_000},
            "settlements": [
                {
                    "settlementId": 0,
                    "totalAmount": 500_000,
                    "initiatedAt": BASE_TS - 7200,
                    "fullyConfirmedAt": 0,
                    "settledAt": 0,
                    "refunded": False,
                }
            ],
        }
        healthy_report = cg.analyze_bills([healthy_active], now_ts=BASE_TS)
        self.assertEqual(healthy_report["findings_count"], 0)

    def test_sc1_multipayer_refund_drain_precursor_and_open_window(self):
        init_ts = BASE_TS - (cg.MAX_HOLD_SECONDS - 3600)  # 1h remaining before MAX_HOLD
        bill_warning = {
            "bill": SAMPLE_BILL,
            "chainId": 480,
            "owner": OWNER_WALLET,
            "router": cg.CANONICAL_ROUTER,
            "settlementInitiated": True,
            "createdAt": init_ts,
            "expiresAt": init_ts + cg.MAX_HOLD_SECONDS,
            "pulled": {OWNER_WALLET: 250_000, COPAYER_WALLET: 250_000},
            "settlements": [
                {
                    "settlementId": 0,
                    "totalAmount": 500_000,
                    "initiatedAt": init_ts,
                    "fullyConfirmedAt": 0,
                    "settledAt": 0,
                    "refunded": False,
                }
            ],
        }
        rep_high = cg.analyze_bills([bill_warning], now_ts=BASE_TS)
        self.assertEqual(rep_high["findings_count"], 1)
        f_high = rep_high["findings"][0]
        self.assertEqual(f_high["rule_id"], cg.RULE_SC1)
        self.assertEqual(f_high["severity"], "HIGH")
        self.assertEqual(f_high["phase"], "APPROACHING_MAX_HOLD")
        self.assertEqual(f_high["non_owner_pulled"], 250_000)

        # Past MAX_HOLD -> escalates to CRITICAL because owner refundSettlement() is live immediately.
        rep_crit = cg.analyze_bills([bill_warning], now_ts=init_ts + cg.MAX_HOLD_SECONDS)
        self.assertEqual(rep_crit["findings_count"], 1)
        f_crit = rep_crit["findings"][0]
        self.assertEqual(f_crit["rule_id"], cg.RULE_SC1)
        self.assertEqual(f_crit["severity"], "CRITICAL")
        self.assertEqual(f_crit["phase"], "DRAIN_WINDOW_OPEN")

        # Single-payer owner-only deposit approaching MAX_HOLD is safe (no co-payer to drain).
        owner_only = dict(bill_warning, pulled={OWNER_WALLET: 500_000})
        self.assertEqual(cg.analyze_bills([owner_only], now_ts=BASE_TS)["findings_count"], 0)

        # Fully-confirmed multi-payer bill cannot be drained via refundSettlement().
        confirmed = dict(
            bill_warning,
            settlements=[
                dict(bill_warning["settlements"][0], fullyConfirmedAt=init_ts + 600)
            ],
        )
        self.assertEqual(cg.analyze_bills([confirmed], now_ts=init_ts + cg.MAX_HOLD_SECONDS)["findings_count"], 0)

    def test_sc2_owner_seat_rotation_hijack_and_self_rotation_immunity(self):
        # Owner rotating co-payer's seat on a funded bill -> CRITICAL SC-2.
        hijacked_event_bill = {
            "bill": SAMPLE_BILL,
            "chainId": 480,
            "owner": OWNER_WALLET,
            "router": cg.CANONICAL_ROUTER,
            "escrowBalance": 500_000,
            "pulled": {OWNER_WALLET: 250_000, COPAYER_WALLET: 250_000},
            "events": [
                {
                    "event": "SeatWalletRotated",
                    "seatId": 1,
                    "from": COPAYER_WALLET,
                    "to": ATTACKER_WALLET,
                    "actor": OWNER_WALLET,
                }
            ],
            "seats": [
                {
                    "seatId": 1,
                    "wallet": ATTACKER_WALLET,
                    "oldWallet": COPAYER_WALLET,
                    "rotatedBy": OWNER_WALLET,
                }
            ],
        }
        rep = cg.analyze_bills([hijacked_event_bill], now_ts=BASE_TS)
        sc2_hits = [f for f in rep["findings"] if f["rule_id"] == cg.RULE_SC2]
        # Deduplicated across matching event + seat state transition.
        self.assertEqual(len(sc2_hits), 1)
        self.assertEqual(sc2_hits[0]["severity"], "CRITICAL")
        self.assertEqual(sc2_hits[0]["old_wallet"], COPAYER_WALLET.lower())
        self.assertEqual(sc2_hits[0]["new_wallet"], ATTACKER_WALLET.lower())

        # Raw EVM log format for SeatWalletRotated also triggers SC-2.
        raw_log_bill = {
            "bill": SAMPLE_BILL,
            "chainId": 480,
            "owner": OWNER_WALLET,
            "router": cg.CANONICAL_ROUTER,
            "escrowBalance": 100_000,
            "logs": [
                {
                    "topics": [
                        cg.TOPIC_SEAT_WALLET_ROTATED,
                        "0x" + f"{1:064x}",
                        "0x000000000000000000000000" + COPAYER_WALLET[2:].lower(),
                        "0x000000000000000000000000" + ATTACKER_WALLET[2:].lower(),
                    ],
                    "tx_from": OWNER_WALLET,
                }
            ],
        }
        self.assertEqual(cg.analyze_bills([raw_log_bill], now_ts=BASE_TS)["findings"][0]["rule_id"], cg.RULE_SC2)

        # Co-payer rotating their OWN seat wallet (actor == oldWallet) is legitimate self-recovery.
        self_rotated = {
            "bill": SAMPLE_BILL,
            "chainId": 480,
            "owner": OWNER_WALLET,
            "router": cg.CANONICAL_ROUTER,
            "escrowBalance": 500_000,
            "events": [
                {
                    "event": "SeatWalletRotated",
                    "seatId": 1,
                    "from": COPAYER_WALLET,
                    "to": THIRD_WALLET,
                    "actor": COPAYER_WALLET,
                }
            ],
        }
        self.assertEqual(cg.analyze_bills([self_rotated], now_ts=BASE_TS)["findings_count"], 0)

        # Owner rotating owner's OWN seat wallet (actor == owner == oldWallet) is also legitimate.
        owner_self_rotated = {
            "bill": SAMPLE_BILL,
            "chainId": 480,
            "owner": OWNER_WALLET,
            "router": cg.CANONICAL_ROUTER,
            "escrowBalance": 500_000,
            "events": [
                {
                    "event": "SeatWalletRotated",
                    "seatId": 0,
                    "from": OWNER_WALLET,
                    "to": THIRD_WALLET,
                    "actor": OWNER_WALLET,
                }
            ],
        }
        self.assertEqual(cg.analyze_bills([owner_self_rotated], now_ts=BASE_TS)["findings_count"], 0)

    def test_sc3_expiry_extension_stall_detection(self):
        # Disjunct A: settlements_count >= 2 with unresolved earlier settlement #0.
        multi_round_stall = {
            "bill": SAMPLE_BILL,
            "chainId": 480,
            "owner": OWNER_WALLET,
            "router": cg.CANONICAL_ROUTER,
            "settlementInitiated": True,
            "createdAt": BASE_TS - 10_000,
            "expiresAt": BASE_TS + cg.MAX_HOLD_SECONDS,
            "pulled": {COPAYER_WALLET: 300_000},
            "settlements": [
                {
                    "settlementId": 0,
                    "totalAmount": 299_999,
                    "initiatedAt": BASE_TS - 9_000,
                    "fullyConfirmedAt": 0,
                    "settledAt": 0,
                    "refunded": False,
                },
                {
                    "settlementId": 1,
                    "totalAmount": 1,
                    "initiatedAt": BASE_TS,
                    "fullyConfirmedAt": 0,
                    "settledAt": 0,
                    "refunded": False,
                },
            ],
        }
        rep_a = cg.analyze_bills([multi_round_stall], now_ts=BASE_TS)
        sc3_a = [f for f in rep_a["findings"] if f["rule_id"] == cg.RULE_SC3]
        self.assertEqual(len(sc3_a), 1)
        self.assertEqual(sc3_a[0]["severity"], "HIGH")
        self.assertEqual(sc3_a[0]["unresolved_earlier_settlement_ids"], [0])

        # Disjunct B: single settlement initiated late, pushing expiresAt - createdAt > MAX_HOLD + grace.
        horizon_stall = {
            "bill": SAMPLE_BILL,
            "chainId": 480,
            "owner": OWNER_WALLET,
            "router": cg.CANONICAL_ROUTER,
            "escrowBalance": 100_000,
            "createdAt": BASE_TS - 50 * 3600,
            "expiresAt": BASE_TS + cg.MAX_HOLD_SECONDS,
            "settlements": [],
        }
        rep_b = cg.analyze_bills([horizon_stall], now_ts=BASE_TS)
        sc3_b = [f for f in rep_b["findings"] if f["rule_id"] == cg.RULE_SC3]
        self.assertEqual(len(sc3_b), 1)
        self.assertEqual(sc3_b[0]["severity"], "HIGH")

    def test_sc4_spoofed_router_clone_detection(self):
        spoofed = {
            "bill": SAMPLE_BILL,
            "chainId": 480,
            "owner": OWNER_WALLET,
            "router": "0x8888888888888888888888888888888888888888",
            "settlements": [],
        }
        rep = cg.analyze_bills([spoofed], now_ts=BASE_TS)
        self.assertEqual(rep["findings_count"], 1)
        f = rep["findings"][0]
        self.assertEqual(f["rule_id"], cg.RULE_SC4)
        self.assertEqual(f["severity"], "HIGH")
        self.assertEqual(f["canonical_router"], cg.CANONICAL_ROUTER)

        # Legacy direct bill with zero router is not a spoofed router bind.
        legacy_zero = dict(spoofed, router=cg.ZERO_ADDRESS)
        self.assertEqual(cg.analyze_bills([legacy_zero], now_ts=BASE_TS)["findings_count"], 0)

    def test_zero_key_guardian_emergency_packet_contents(self):
        report = cg.analyze_bills(
            [
                {
                    "bill": SAMPLE_BILL,
                    "chainId": 480,
                    "owner": OWNER_WALLET,
                    "router": "0x8888888888888888888888888888888888888888",
                }
            ],
            now_ts=BASE_TS,
        )
        resp = cg.build_guardian_response(report["findings"])
        self.assertTrue(resp["action_required"])
        self.assertTrue(resp["zero_key_custody"])
        self.assertEqual(resp["chain_id"], 480)
        self.assertEqual(resp["target_router"], "0x720febe8D0856AC74f2c191e4a3Ee6130fAea0b6")
        self.assertEqual(resp["guardian_eoa"], "0x31509269cFD3c227f5a7b2640bc03Bd1dA44084F")
        self.assertEqual(resp["function_signature"], "pauseNewActivity()")
        self.assertEqual(resp["selector"], "0x53ec61be")
        self.assertEqual(resp["calldata"], "0x53ec61be")

        pkt = resp["emergency_packet"]
        self.assertIsNotNone(pkt)
        self.assertIn("cast send --ledger", pkt["cast_send_ledger_command"])
        self.assertIn("0x31509269cFD3c227f5a7b2640bc03Bd1dA44084F", pkt["cast_send_ledger_command"])
        self.assertIn("0x720febe8D0856AC74f2c191e4a3Ee6130fAea0b6", pkt["cast_send_ledger_command"])
        self.assertIn("0x53ec61be", pkt["cast_send_ledger_raw_calldata_command"])
        self.assertNotIn("private-key", pkt["cast_send_ledger_command"])

    def test_local_strata_ai_explanation_mocked_loopback_and_offline_fallback(self):
        fixtures = cg.build_golden_fixtures(now_ts=BASE_TS)
        attack_report = cg.analyze_bills(fixtures["attacks"], now_ts=BASE_TS)

        captured_requests = []

        def fake_urlopen(req, timeout=6.0):
            captured_requests.append(
                {
                    "url": req.full_url,
                    "body": json.loads(req.data.decode("utf-8")),
                    "has_auth": req.has_header("Authorization"),
                    "timeout": timeout,
                }
            )
            return _FakeHTTPResponse(
                {
                    "choices": [
                        {
                            "message": {
                                "content": (
                                    "Multi-payer drain & hijack precursors detected on Mainnet-480; "
                                    "co-payers should prepare direct clone refundExpired() and guardian "
                                    "should execute TandaRouter.pauseNewActivity() (0x53ec61be)."
                                )
                            }
                        }
                    ]
                }
            )

        prev_api_key = os.environ.get("STRATA_API_KEY")
        os.environ["STRATA_API_KEY"] = "test-ephemeral-strata-loopback-token"
        try:
            ai_res = cg.explain_with_local_ai(
                attack_report,
                llm_url="http://127.0.0.1:8080/v1/chat/completions",
                use_llm=True,
                urlopen_fn=fake_urlopen,
            )
            self.assertEqual(ai_res["source"], "local_strata_ai")
            self.assertEqual(ai_res["endpoint"], "http://127.0.0.1:8080/v1/chat/completions")
            self.assertEqual(ai_res["temperature"], 0.0)
            self.assertTrue(ai_res["summary"].startswith("[CSO-THREAT]"))
            self.assertEqual(len(captured_requests), 1)
            self.assertEqual(captured_requests[0]["body"]["temperature"], 0.0)
            self.assertTrue(captured_requests[0]["has_auth"])
            # Zero-leak assertion: bearer value never appears in output dict.
            self.assertNotIn("test-ephemeral-strata-loopback-token", json.dumps(ai_res))

            # Offline fallback when local Strata server is unreachable.
            def failing_urlopen(_req, timeout=6.0):
                raise urllib.error.URLError("connection refused")

            offline_res = cg.explain_with_local_ai(
                attack_report,
                llm_url="http://127.0.0.1:13305/api/v1/chat/completions",
                use_llm=True,
                urlopen_fn=failing_urlopen,
            )
            self.assertEqual(offline_res["source"], "deterministic_fallback")
            self.assertTrue(offline_res["summary"].startswith("[CSO-THREAT]"))
            self.assertIn("0x53ec61be", offline_res["summary"])
            self.assertNotIn("test-ephemeral-strata-loopback-token", json.dumps(offline_res))
        finally:
            if prev_api_key is None:
                os.environ.pop("STRATA_API_KEY", None)
            else:
                os.environ["STRATA_API_KEY"] = prev_api_key

        # Non-loopback endpoints MUST fail closed with ValueError.
        for bad_url in (
            "https://api.openai.com/v1/chat/completions",
            "http://192.168.1.50:8080/v1/chat/completions",
            "http://localhost:8080/v1/chat/completions",
            "http://user:pass@127.0.0.1:8080/v1/chat/completions",
        ):
            with self.assertRaises(ValueError, msg=f"expected ValueError for {bad_url}"):
                cg.explain_with_local_ai(attack_report, llm_url=bad_url, use_llm=True, urlopen_fn=fake_urlopen)

    def test_fetch_bill_via_rpc_and_cli_json_pipeline(self):
        init_ts = BASE_TS - (cg.MAX_HOLD_SECONDS - 1800)

        def word(val: int) -> str:
            return f"{val & ((1 << 256) - 1):064x}"

        def addr_word(addr: str) -> str:
            return word(int(addr, 16))

        def fake_rpc(_method: str, params: list) -> str:
            call_obj = params[0]
            to = call_obj["to"].lower()
            data = call_obj["data"].lower()
            if to == cg.CANONICAL_FACTORY.lower() and data.startswith(cg.SEL_RPC["cloneRecord"]):
                return "0x" + "".join(
                    [
                        addr_word(OWNER_WALLET),
                        addr_word(cg.CANONICAL_USDC),
                        addr_word(cg.CANONICAL_ROUTER),
                        "11" * 32,
                        word(init_ts),
                    ]
                )
            if data == cg.SEL_RPC["owner"]:
                return "0x" + addr_word(OWNER_WALLET)
            if data == cg.SEL_RPC["router"]:
                return "0x" + addr_word(cg.CANONICAL_ROUTER)
            if data == cg.SEL_RPC["token"]:
                return "0x" + addr_word(cg.CANONICAL_USDC)
            if data == cg.SEL_RPC["escrowBalance"]:
                return "0x" + word(0)
            if data == cg.SEL_RPC["settlementInitiated"]:
                return "0x" + word(1)
            if data == cg.SEL_RPC["expiresAt"]:
                return "0x" + word(init_ts + cg.MAX_HOLD_SECONDS)
            if data == cg.SEL_RPC["MAX_HOLD"]:
                return "0x" + word(cg.MAX_HOLD_SECONDS)
            if data == cg.SEL_RPC["rescueState"]:
                return "0x" + "".join([word(0), word(0), word(0), word(0), word(0)])
            if data == cg.SEL_RPC["seat_at"] + word(0):
                return "0x" + "".join([addr_word(OWNER_WALLET), word(init_ts), word(1)])
            if data == cg.SEL_RPC["seat_at"] + word(1):
                return "0x" + "".join([addr_word(COPAYER_WALLET), word(init_ts), word(1)])
            if data.startswith(cg.SEL_RPC["seat_at"]):
                raise RuntimeError("revert out of bounds")
            if data == cg.SEL_RPC["settlement_at"] + word(0):
                return "0x" + "".join(
                    [word(500_000), word(0), word(init_ts), word(3), word(1), word(0), word(0), word(0)]
                )
            if data.startswith(cg.SEL_RPC["settlement_at"]):
                raise RuntimeError("revert out of bounds")
            if data == cg.SEL_RPC["pulled"] + addr_word(OWNER_WALLET):
                return "0x" + word(250_000)
            if data == cg.SEL_RPC["pulled"] + addr_word(COPAYER_WALLET):
                return "0x" + word(250_000)
            return "0x" + word(0)

        bill_state = cg.fetch_bill_via_rpc(SAMPLE_BILL, rpc_fn=fake_rpc)
        report = cg.analyze_bills([bill_state], now_ts=BASE_TS)
        self.assertEqual(report["findings_count"], 1)
        self.assertEqual(report["findings"][0]["rule_id"], cg.RULE_SC1)

        with tempfile.TemporaryDirectory() as tmp:
            snap_file = Path(tmp) / "snapshot.json"
            snap_file.write_text(json.dumps({"bills": [bill_state]}), encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = cg.main(
                    [
                        "--snapshot",
                        str(snap_file),
                        "--now-ts",
                        str(BASE_TS),
                        "--no-llm",
                        "--json",
                        "--fail-on-findings",
                    ]
                )
            self.assertEqual(rc, 1)
            cli_out = json.loads(buf.getvalue())
            self.assertEqual(cli_out["tag"], "[CSO-THREAT]")
            self.assertEqual(cli_out["guardian_response"]["selector"], "0x53ec61be")
            self.assertTrue(cli_out["ai_analyst"]["summary"].startswith("[CSO-THREAT]"))

    def test_loopback_bill_index_http_ingestion_and_external_url_rejection(self):
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer

        bill_lc = SAMPLE_BILL.lower()

        class _MockBillIndexHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):  # noqa: D401
                return

            def do_GET(self):
                if self.path == "/api/settlements/deadlines":
                    body = json.dumps({"bills": [{"bill": bill_lc, "settlement": 0, "past_due": 0}]}).encode("utf-8")
                elif self.path == f"/settlements/{bill_lc}":
                    body = json.dumps(
                        {
                            "bill": bill_lc,
                            "owner": OWNER_WALLET,
                            "router": cg.CANONICAL_ROUTER,
                            "escrowBalance": 500_000,
                            "settlements": [],
                            "events": [
                                {
                                    "event": "SeatWalletRotated",
                                    "seatId": 1,
                                    "from": COPAYER_WALLET,
                                    "to": ATTACKER_WALLET,
                                    "actor": OWNER_WALLET,
                                }
                            ],
                        }
                    ).encode("utf-8")
                else:
                    self.send_response(404)
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        srv = HTTPServer(("127.0.0.1", 0), _MockBillIndexHandler)
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            loaded = cg.load_snapshot_source(f"http://127.0.0.1:{port}")
            rep = cg.analyze_bills(loaded, now_ts=BASE_TS)
            self.assertEqual(rep["bills_scanned"], 1)
            self.assertEqual(rep["findings_count"], 1)
            self.assertEqual(rep["findings"][0]["rule_id"], cg.RULE_SC2)
        finally:
            srv.shutdown()
            srv.server_close()

        with self.assertRaises(ValueError):
            cg.load_snapshot_source("https://evil.example/snapshot.json")

    def test_md03_shlex_quote_no_redirect_log_discovery_and_river_vault_sentinel(self):
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer

        # 1) shlex.quote protects Ledger cast command against metacharacters in RPC URL
        orig_rpc = cg.DEFAULT_MAINNET_RPC
        try:
            cg.DEFAULT_MAINNET_RPC = "https://rpc.example/v1; echo INJECTED"
            resp = cg.build_guardian_response([{"rule_id": cg.RULE_SC1, "severity": "CRITICAL", "bill": SAMPLE_BILL}])
            self.assertIn("'https://rpc.example/v1; echo INJECTED'", resp["cast_send_ledger_command"])
        finally:
            cg.DEFAULT_MAINNET_RPC = orig_rpc

        # 2) NoRedirectHandler blocks 302 redirect on loopback endpoint
        class _RedirectHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def do_GET(self):
                self.send_response(302)
                self.send_header("Location", "http://evil.example/leak")
                self.end_headers()

        srv = HTTPServer(("127.0.0.1", 0), _RedirectHandler)
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            with self.assertRaises(urllib.error.HTTPError):
                cg._http_get_json(f"http://127.0.0.1:{port}/health")
        finally:
            srv.shutdown()
            srv.server_close()

        # 3) fetch_bill_via_rpc discovers non-seat sponsor via EscrowFunded log
        init_ts = BASE_TS - (cg.MAX_HOLD_SECONDS - 1800)

        def w(val: int) -> str:
            return f"{val & ((1 << 256) - 1):064x}"

        def aw(addr: str) -> str:
            return w(int(addr, 16))

        def log_aware_rpc(method: str, params: list):
            if method == "eth_getLogs":
                return [
                    {
                        "address": SAMPLE_BILL.lower(),
                        "topics": [cg.TOPIC_ESCROW_FUNDED, "0x" + aw(THIRD_WALLET)],
                        "data": "0x" + w(300_000) + w(300_000),
                    }
                ]
            data = params[0]["data"].lower()
            if data == cg.SEL_RPC["owner"]:
                return "0x" + aw(OWNER_WALLET)
            if data == cg.SEL_RPC["router"]:
                return "0x" + aw(cg.CANONICAL_ROUTER)
            if data == cg.SEL_RPC["token"]:
                return "0x" + aw(cg.CANONICAL_USDC)
            if data == cg.SEL_RPC["settlementInitiated"]:
                return "0x" + w(1)
            if data == cg.SEL_RPC["expiresAt"]:
                return "0x" + w(init_ts + cg.MAX_HOLD_SECONDS)
            if data == cg.SEL_RPC["MAX_HOLD"]:
                return "0x" + w(cg.MAX_HOLD_SECONDS)
            if data == cg.SEL_RPC["seat_at"] + w(0):
                return "0x" + aw(OWNER_WALLET) + w(init_ts) + w(1)
            if data.startswith(cg.SEL_RPC["seat_at"]):
                raise RuntimeError("revert")
            if data == cg.SEL_RPC["settlement_at"] + w(0):
                return "0x" + "".join([w(300_000), w(0), w(init_ts), w(1), w(0), w(0), w(0), w(0)])
            if data.startswith(cg.SEL_RPC["settlement_at"]):
                raise RuntimeError("revert")
            if data == cg.SEL_RPC["pulled"] + aw(THIRD_WALLET):
                return "0x" + w(300_000)
            return "0x" + w(0)

        state_rpc = cg.fetch_bill_via_rpc(SAMPLE_BILL, rpc_fn=log_aware_rpc)
        self.assertEqual(state_rpc["pulled"].get(THIRD_WALLET.lower()), 300_000)

        # 4) analyze_river_vault detects RV1 root mismatch, RV2 solvency drift, and RV3 founder anomaly
        good_root = "0x" + "ab" * 32
        ref_ledger = {
            "epoch_id": 0,
            "evm_keccak256_root": good_root,
            "onchain_anchor_budget_units": str(100 * 10**18),
            "founder_excluded_verified": True,
        }
        clean_rv = cg.analyze_river_vault(
            {
                "vault": SAMPLE_BILL,
                "vault_balance": 32_340_000 * 10**18,
                "total_committed_unclaimed": 100 * 10**18,
                "epoch_publisher": OWNER_WALLET,
                "founder_balance": 0,
                "epochs": [{"epoch_id": 0, "merkle_root": good_root, "max_claimable": 100 * 10**18, "claimed": 0}],
            },
            ref_ledger,
        )
        self.assertEqual(clean_rv["status"], "CLEAN")
        self.assertEqual(clean_rv["findings_count"], 0)

        bad_rv = cg.analyze_river_vault(
            {
                "vault": SAMPLE_BILL,
                "vault_balance": 50 * 10**18,
                "total_committed_unclaimed": 100 * 10**18,
                "epoch_publisher": cg.FOUNDER_EXCLUDED,
                "founder_balance": 1,
                "epochs": [{"epoch_id": 0, "merkle_root": "0x" + "cd" * 32, "max_claimable": 100 * 10**18, "claimed": 0}],
            },
            ref_ledger,
        )
        self.assertEqual(bad_rv["status"], "ALERT")
        found_rules = {f["rule_id"] for f in bad_rv["findings"]}
        self.assertEqual(
            found_rules,
            {cg.RULE_RV1_ROOT_MISMATCH, cg.RULE_RV2_SOLVENCY_DRIFT, cg.RULE_RV3_FOUNDER_ANOMALY},
        )


if __name__ == "__main__":
    unittest.main()
