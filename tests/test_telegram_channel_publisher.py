#!/usr/bin/env python3
"""Unit & lifecycle regression tests for @TandaBill Telegram channel publisher."""
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import telegram_channel_publisher as pub  # noqa: E402


class TelegramChannelPublisherTests(unittest.TestCase):
    def test_builtin_selftests_6_of_6(self):
        rc, results = pub.run_selftests(verbose=False)
        self.assertEqual(rc, 0)
        self.assertEqual(len(results), 6)

    def test_committed_editorial_queue_is_valid_and_clean(self):
        q = json.loads(pub.DEFAULT_QUEUE_PATH.read_text(encoding="utf-8"))
        rep = pub.validate_queue(q)
        self.assertTrue(rep["ok"], rep["errors"])
        self.assertEqual(rep["post_count"], 5)
        self.assertEqual(rep["chat_id"], "@TandaBill")

    def test_denies_ssot_watermark_html_emdash_and_bot_handle_leaks(self):
        def mk(html_text: str, kind: str = "text") -> dict:
            obj = {
                "post_id": "tg_20261208_88_probe",
                "pillar": "SHIPPED_RECEIPT",
                "kind": kind,
                "not_before_utc": "2026-12-08T14:00:00Z",
                "pin": False,
                "disable_web_page_preview": True,
                "html": html_text,
            }
            obj["content_sha256"] = pub.compute_content_sha256(obj)
            return obj

        bad_cases = [
            mk("<b>Missing close"),
            mk("<b>Wrong close</i>"),
            mk('<a href="http://insecure.example">bad link</a>'),
            mk("One \u2014 two \u2014 three em dashes."),
            mk("Daily streaks give bonus."),
            mk("Passive income from protocol yield."),
            mk("Ask @ValorEthosBot to approve."),
            mk("Retired id app_037888545fd6af21d686a535524c0e11 mentioned."),
        ]
        for case in bad_cases:
            res = pub.validate_post(case)
            self.assertFalse(res["ok"], f"Expected rejection for: {case['html']}")

    def test_committed_queue_full_three_post_lifecycle_with_mocked_telegram(self):
        fake_png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
        sent_log = []

        def fake_fetch(url: str) -> tuple[int, str, bytes]:
            self.assertIn("app.tandabill.world/api/og?bill=", url)
            return 200, "image/png", fake_png

        def fake_api(token: str, method: str, **kw):
            sent_log.append((method, kw))
            if method == "sendPhoto":
                return {"ok": True, "result": {"message_id": 10 + len(sent_log)}}
            if method == "sendMessage":
                return {"ok": True, "result": {"message_id": 20 + len(sent_log)}}
            return {"ok": True, "result": True}

        with tempfile.TemporaryDirectory(prefix="tg_pub_test_") as tmpdir:
            sdir = pathlib.Path(tmpdir) / "state"
            env = {"TANDABILL_CHANNEL_BOT_TOKEN": "999999:secret_abc"}

            # 00:56Z -> Post #1 due immediately, sync description, pinned
            r1 = pub.publish_due(
                queue_path=pub.DEFAULT_QUEUE_PATH,
                state_dir=sdir,
                now_ts=pub.parse_utc_iso("2026-12-08T00:56:00Z"),
                sync_description=True,
                env=env,
                fetcher=fake_fetch,
                api_caller=fake_api,
            )
            self.assertTrue(r1["ok"] and r1["action"] == "published", r1)
            self.assertEqual(r1["post_id"], "tg_20261208_01_welcome_anchor")
            self.assertTrue(r1["pinned"])
            self.assertTrue(r1["description_synced"])
            self.assertEqual(
                [c[0] for c in sent_log],
                ["setChatDescription", "sendPhoto", "pinChatMessage"],
            )

            # 01:05Z -> Post #2 not yet due -> none_due
            r_wait = pub.publish_due(
                queue_path=pub.DEFAULT_QUEUE_PATH,
                state_dir=sdir,
                now_ts=pub.parse_utc_iso("2026-12-08T01:05:00Z"),
                sync_description=True,
                env=env,
                fetcher=fake_fetch,
                api_caller=fake_api,
            )
            self.assertEqual(r_wait["action"], "none_due")
            self.assertEqual(r_wait["next_due_utc"], "2026-12-08T14:00:00Z")

            # 14:05Z -> Post #2 due & published (no re-description sync needed)
            r2 = pub.publish_due(
                queue_path=pub.DEFAULT_QUEUE_PATH,
                state_dir=sdir,
                now_ts=pub.parse_utc_iso("2026-12-08T14:05:00Z"),
                sync_description=True,
                env=env,
                fetcher=fake_fetch,
                api_caller=fake_api,
            )
            self.assertTrue(r2["ok"] and r2["action"] == "published", r2)
            self.assertEqual(r2["post_id"], "tg_20261208_02_both_exits_proven")
            self.assertFalse(r2["description_synced"])

            # 15:00Z -> Post #3 future, even manually forcing post_id blocked if future; wait 21:05Z
            r3 = pub.publish_due(
                queue_path=pub.DEFAULT_QUEUE_PATH,
                state_dir=sdir,
                now_ts=pub.parse_utc_iso("2026-12-08T21:05:00Z"),
                env=env,
                fetcher=fake_fetch,
                api_caller=fake_api,
            )
            self.assertTrue(r3["ok"] and r3["action"] == "published", r3)
            self.assertEqual(r3["post_id"], "tg_20261208_03_glassbox_swarm_hbs")

            # 22:00Z on Dec 8 -> posts #4/#5 gated until 2026-12-09T14:00:00Z
            r4 = pub.publish_due(
                queue_path=pub.DEFAULT_QUEUE_PATH,
                state_dir=sdir,
                now_ts=pub.parse_utc_iso("2026-12-08T22:00:00Z"),
                env=env,
                fetcher=fake_fetch,
                api_caller=fake_api,
            )
            self.assertEqual(r4["action"], "none_due")
            self.assertEqual(r4["next_due_utc"], "2026-12-09T14:00:00Z")

            # 14:05Z on Dec 9 -> Post #4 due & published
            r5 = pub.publish_due(
                queue_path=pub.DEFAULT_QUEUE_PATH,
                state_dir=sdir,
                now_ts=pub.parse_utc_iso("2026-12-09T14:05:00Z"),
                env=env,
                fetcher=fake_fetch,
                api_caller=fake_api,
            )
            self.assertTrue(r5["ok"] and r5["action"] == "published", r5)
            self.assertEqual(r5["post_id"], "tg_20261209_04_dual_door_welcome_studio")

            # 21:05Z on Dec 9 -> Post #5 due & published
            r6 = pub.publish_due(
                queue_path=pub.DEFAULT_QUEUE_PATH,
                state_dir=sdir,
                now_ts=pub.parse_utc_iso("2026-12-09T21:05:00Z"),
                env=env,
                fetcher=fake_fetch,
                api_caller=fake_api,
            )
            self.assertTrue(r6["ok"] and r6["action"] == "published", r6)
            self.assertEqual(r6["post_id"], "tg_20261209_05_friendly_testers_you_said_we_did")

            # 22:00Z on Dec 9 -> queue exhausted, none_due
            r7 = pub.publish_due(
                queue_path=pub.DEFAULT_QUEUE_PATH,
                state_dir=sdir,
                now_ts=pub.parse_utc_iso("2026-12-09T22:00:00Z"),
                env=env,
                fetcher=fake_fetch,
                api_caller=fake_api,
            )
            self.assertEqual(r7["action"], "none_due")
            self.assertIsNone(r7["next_due_utc"])

    def test_hardlock_state_paths_denied(self):
        res = pub.publish_due(
            queue_path=pub.DEFAULT_QUEUE_PATH,
            state_dir="/tmp/x/handoff/from_ag/tg",
            dry_run=True,
        )
        self.assertFalse(res["ok"])
        self.assertEqual(res["code"], "HARDLOCK_DENY")


if __name__ == "__main__":
    unittest.main(verbosity=2)
