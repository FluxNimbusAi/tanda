"""Regression unit tests for scripts/guru_dispatcher.py."""
from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import guru_dispatcher as gd  # noqa: E402


class GuruDispatcherTests(unittest.TestCase):
    def test_builtin_selftests_pass_6_of_6(self) -> None:
        rc, results = gd.run_selftests(verbose=False)
        self.assertEqual(rc, 0)
        self.assertEqual(len(results), 6)
        self.assertTrue(all(line.startswith("PASS [") for line in results))

    def test_telegram_first_law_cannot_be_muted_or_replaced(self) -> None:
        self.assertIs(gd.TELEGRAM_FIRST_LAW, True)
        with tempfile.TemporaryDirectory() as tmp:
            ok = gd.dispatch_baton(
                "Xixi",
                "t_1234abcd",
                "Locale copy",
                ["Craft EN/ES/PT/ID parity module"],
                state_dir=tmp,
                now_ts=1_796_688_000,
                env={},
            )
            self.assertTrue(ok["ok"])
            self.assertIn("@XixiValorBot", ok["telegram_block"])

            muted = gd.dispatch_baton(
                "Xixi",
                "t_1234abcd",
                "Locale copy",
                ["Craft EN/ES/PT/ID parity module"],
                mute_telegram=True,
                state_dir=tmp,
                now_ts=1_796_688_000,
                env={},
            )
            self.assertFalse(muted["ok"])
            self.assertEqual(muted["code"], "TELEGRAM_FIRST_LAW_VIOLATION")

    def test_cloud_guard_denies_routine_6h_and_excess_steps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            routine = gd.dispatch_baton(
                "Nimbus",
                "t_aa11bb22",
                "Routine 6h wave",
                ["Routine check"],
                wake_reason="routine_6h",
                max_steps=8,
                state_dir=tmp,
                now_ts=1_796_688_000,
                env={},
            )
            self.assertFalse(routine["ok"])
            self.assertEqual(routine["code"], gd.CLOUD_GUARD_DENY)

            too_many_steps = gd.dispatch_baton(
                "Harley",
                "t_aa11bb22",
                "Security gate",
                ["Audit harness"],
                wake_reason="security_gate",
                max_steps=16,
                state_dir=tmp,
                now_ts=1_796_688_000,
                env={},
            )
            self.assertFalse(too_many_steps["ok"])
            self.assertEqual(too_many_steps["code"], gd.CLOUD_GUARD_DENY)

    def test_daily_cloud_cap_and_maintenance_cooldown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t0 = 1_796_688_000 + 21 * 3600
            first = gd.dispatch_baton(
                "Nimbus",
                "t_bb22cc33",
                "Rig hygiene",
                ["Prune stale branches"],
                wake_reason="rig_maintenance_24h",
                max_steps=10,
                state_dir=tmp,
                now_ts=t0,
                env={},
            )
            self.assertTrue(first["ok"])

            second_same_day = gd.dispatch_baton(
                "Nimbus",
                "t_bb22cc34",
                "Second wake",
                ["Second check"],
                wake_reason="env_blocker",
                max_steps=10,
                state_dir=tmp,
                now_ts=t0 + 300,
                env={},
            )
            self.assertFalse(second_same_day["ok"])
            self.assertEqual(second_same_day["code"], gd.CLOUD_GUARD_DENY)

            next_day_too_soon = gd.dispatch_baton(
                "Nimbus",
                "t_bb22cc35",
                "Early next-day maint",
                ["Repeat maint"],
                wake_reason="rig_maintenance_24h",
                max_steps=10,
                state_dir=tmp,
                now_ts=t0 + 6 * 3600,
                env={},
            )
            self.assertFalse(next_day_too_soon["ok"])
            self.assertEqual(next_day_too_soon["code"], gd.CLOUD_GUARD_DENY)

    def test_telegram_hygiene_blocks_leading_symbols_and_peer_tags(self) -> None:
        bad_lead = gd.validate_telegram_block(
            "Aeye", "t_cc33dd44", "@FluxNimbusWatcherBot probe urls"
        )
        self.assertFalse(bad_lead[0])
        self.assertEqual(bad_lead[1], gd.TELEGRAM_HYGIENE_DENY)

        bad_slash = gd.validate_telegram_block(
            "Aeye", "t_cc33dd44", "SWARM WATCH\n/guru\nAssigned: @FluxNimbusWatcherBot"
        )
        self.assertFalse(bad_slash[0])
        self.assertEqual(bad_slash[1], gd.TELEGRAM_HYGIENE_DENY)

        bad_peer = gd.validate_telegram_block(
            "Flux", "t_cc33dd44", "SWARM ORDER\nAssigned: @ValorEthosBot\nNotify @HarleyValorBot"
        )
        self.assertFalse(bad_peer[0])
        self.assertEqual(bad_peer[1], gd.TELEGRAM_HYGIENE_DENY)

    def test_hardlock_paths_denied(self) -> None:
        with self.assertRaises(ValueError):
            gd.resolve_state_dir("/tmp/project/handoff/for_ag/state")
        with self.assertRaises(ValueError):
            gd.resolve_state_dir("/tmp/project/.env.production")


if __name__ == "__main__":
    unittest.main()
