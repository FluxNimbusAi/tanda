"""Prequential ACI shadow evaluation harness for Chain-480 bill outcomes.

Read-only shadow module for the TandaHBS Prequential Adaptive Conformal
Inference (ACI) lane, scaffolded under the d3b0m3n local engineering order
of 2026-12-19. Ingests terminal bill outcomes (settled vs ghosted), enforces
the refundExpired self-rescue exemption (Delta_rescue == 0.0 inside the 72h
window), maintains 4-strata sliding-window conformal quantiles under an
Adaptive Conformal Inference update rule, and computes 7-day Champion vs
Challenger Brier and ECE metrics. No promotion gate is armed in this module:
weight promotion stays a separate gated act outside its authority.

Part-1 Private Enclave isolation: this module ships zero private weights and
zero spline tuples. Predictors are injected by the caller; the public CI
harness uses only the strictly neutral stub at 0.25.

Law S0: zero prose dashes in any string, comment or document.
"""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Callable, Dict, List, Mapping, Optional, Sequence

RESCUE_EXEMPT_WINDOW_HOURS = 72.0
N_STRATA = 4
ALPHA_MIN = 0.01
ALPHA_MAX = 0.5
NEUTRAL_STUB_PROBABILITY = 0.25
DEFAULT_WINDOW = 240
DEFAULT_ALPHA0 = 0.25
DEFAULT_GAMMA = 0.05

MODULE_ATTESTATION = {
    "read_only": True,
    "private_weights": False,
    "spline_tuples": False,
    "neutral_stub_probability": NEUTRAL_STUB_PROBABILITY,
    "promotion_gate_armed": False,
}


@dataclass(frozen=True)
class BillOutcome:
    """One terminal Chain-480 bill outcome: settled (True) vs ghosted (False)."""

    bill_id: str
    settled: bool
    refund_expired: bool
    rescue_exit: bool
    exit_age_hours: float
    observed_at: str
    stratum: int
    p_champion: float
    p_challenger: float

    @property
    def outcome(self) -> float:
        return 1.0 if self.settled else 0.0


def is_rescue_exempt(outcome: BillOutcome) -> bool:
    """A refundExpired self-rescue exit inside the 72h window is exempt."""
    return (
        outcome.refund_expired
        and outcome.rescue_exit
        and 0.0 <= outcome.exit_age_hours <= RESCUE_EXEMPT_WINDOW_HOURS
    )


class RescueExemptionGuard:
    """Enforces Delta_rescue == 0.0 for refundExpired self-rescue exits.

    Every ledger row carries the penalty delta actually observed for that
    row. An exempt row observed with a nonzero delta is a violation and is
    recorded, never silently accepted.
    """

    def __init__(self) -> None:
        self.exempt_seen = 0
        self.violations: List[str] = []

    def observe(self, outcome: BillOutcome, observed_delta_rescue: float) -> bool:
        if not is_rescue_exempt(outcome):
            return True
        self.exempt_seen += 1
        if observed_delta_rescue != 0.0:
            self.violations.append(
                f"{outcome.bill_id}: exempt exit observed Delta_rescue {observed_delta_rescue}"
            )
            return False
        return True

    def audit(
        self,
        outcomes: Sequence[BillOutcome],
        observed_deltas: Optional[Mapping[str, float]] = None,
    ) -> Dict[str, object]:
        deltas: Mapping[str, float] = observed_deltas or {}
        for outcome in outcomes:
            self.observe(outcome, float(deltas.get(outcome.bill_id, 0.0)))
        return {
            "exempt_seen": self.exempt_seen,
            "violations": list(self.violations),
            "invariant": "Delta_rescue == 0.0 for refundExpired self-rescue exits within 72h",
        }


def conformal_quantile(scores: Sequence[float], alpha: float) -> float:
    """Finite-sample conformal quantile: the ceil((n+1)(1-alpha))-th smallest."""
    n = len(scores)
    if n == 0:
        return float("nan")
    k = min(max(math.ceil((n + 1) * (1.0 - alpha)), 1), n)
    return sorted(scores)[k - 1]


def _clip_alpha(alpha: float) -> float:
    return min(max(alpha, ALPHA_MIN), ALPHA_MAX)


class SlidingWindowConformal:
    """One stratum: sliding window of conformal scores plus an ACI alpha track."""

    def __init__(
        self,
        window: int = DEFAULT_WINDOW,
        alpha0: float = DEFAULT_ALPHA0,
        gamma: float = DEFAULT_GAMMA,
    ) -> None:
        if window < 1:
            raise ValueError("window must be >= 1")
        if not 0.0 < alpha0 < 1.0:
            raise ValueError("alpha0 must be in (0, 1)")
        self.window = window
        self.alpha = alpha0
        self.gamma = gamma
        self._scores: deque = deque(maxlen=window)

    def observe(self, score: float) -> Dict[str, float]:
        """Prequential step: read the quantile in force, then update.

        Returns the quantile in force before the new score, the miss
        indicator (1.0 when the score exceeds the in-force quantile) and the
        alpha after the ACI update.
        """
        quantile_before = conformal_quantile(self._scores, self.alpha)
        miss = 0.0
        if self._scores and score > quantile_before:
            miss = 1.0
        self.alpha = _clip_alpha(self.alpha + self.gamma * (self.alpha - miss))
        self._scores.append(score)
        return {"quantile_before": quantile_before, "miss": miss, "alpha_after": self.alpha}

    @property
    def coverage(self) -> float:
        if not self._scores:
            return float("nan")
        quantile = conformal_quantile(self._scores, self.alpha)
        return sum(1 for s in self._scores if s <= quantile) / len(self._scores)

    @property
    def size(self) -> int:
        return len(self._scores)


class ACIStrataBank:
    """The 4-strata conformal bank. Strata indices 0..3, tracked independently.

    Each stratum tracks the calibration residual of the champion arm:
    score = abs(p_champion - outcome) in [0, 1].
    """

    def __init__(
        self,
        window: int = DEFAULT_WINDOW,
        alpha0: float = DEFAULT_ALPHA0,
        gamma: float = DEFAULT_GAMMA,
    ) -> None:
        self._strata = [SlidingWindowConformal(window, alpha0, gamma) for _ in range(N_STRATA)]

    def observe(self, outcome: BillOutcome) -> Dict[str, float]:
        if not 0 <= outcome.stratum < N_STRATA:
            raise ValueError(f"stratum must be within 0..3, got {outcome.stratum}")
        score = abs(outcome.p_champion - outcome.outcome)
        return self._strata[outcome.stratum].observe(score)

    def snapshot(self) -> Dict[int, Dict[str, float]]:
        return {
            i: {"alpha": s.alpha, "coverage": s.coverage, "size": float(s.size)}
            for i, s in enumerate(self._strata)
        }


def brier_score(
    outcomes: Sequence[BillOutcome],
    predictor: Callable[[BillOutcome], float],
) -> float:
    if not outcomes:
        return float("nan")
    return sum((predictor(o) - o.outcome) ** 2 for o in outcomes) / len(outcomes)


def expected_calibration_error(
    outcomes: Sequence[BillOutcome],
    predictor: Callable[[BillOutcome], float],
    bins: int = 10,
) -> float:
    if not outcomes:
        return float("nan")
    n = len(outcomes)
    total = 0.0
    for b in range(bins):
        lo = b / bins
        hi = (b + 1) / bins
        bucket = [
            o for o in outcomes
            if (lo <= predictor(o) < hi) or (b == bins - 1 and predictor(o) == 1.0)
        ]
        if not bucket:
            continue
        accuracy = sum(o.outcome for o in bucket) / len(bucket)
        confidence = sum(predictor(o) for o in bucket) / len(bucket)
        total += abs(accuracy - confidence) * (len(bucket) / n)
    return total


def neutral_stub_predictor(outcome: BillOutcome, arm: str = "champion") -> float:
    """The strictly neutral public CI stub at 0.25. Zero private weights."""
    if arm not in ("champion", "challenger"):
        raise ValueError("arm must be champion or challenger")
    return NEUTRAL_STUB_PROBABILITY


def outcome_from_record(record: Mapping[str, object]) -> BillOutcome:
    """Ingest one raw terminal-outcome record; missing predictors default to the stub."""
    return BillOutcome(
        bill_id=str(record["bill_id"]),
        settled=bool(record["settled"]),
        refund_expired=bool(record.get("refund_expired", False)),
        rescue_exit=bool(record.get("rescue_exit", False)),
        exit_age_hours=float(record.get("exit_age_hours", 0.0)),
        observed_at=str(record["observed_at"]),
        stratum=int(record.get("stratum", 0)),
        p_champion=float(record.get("p_champion", NEUTRAL_STUB_PROBABILITY)),
        p_challenger=float(record.get("p_challenger", NEUTRAL_STUB_PROBABILITY)),
    )


def _parse_ts(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def within_window(
    outcomes: Sequence[BillOutcome],
    now: str,
    days: float = 7.0,
) -> List[BillOutcome]:
    """Keeps outcomes observed within the last `days` relative to `now`."""
    now_dt = _parse_ts(now)
    cutoff = now_dt - timedelta(days=days)
    return [o for o in outcomes if cutoff <= _parse_ts(o.observed_at) <= now_dt]


@dataclass(frozen=True)
class ShadowReport:
    days: float
    outcomes_in_window: int
    strata: Dict[int, Dict[str, float]]
    champion_brier: float
    champion_ece: float
    challenger_brier: float
    challenger_ece: float
    rescue_audit: Dict[str, object]
    is_shadow: bool = True
    promotion_gate: str = "NOT_ARMED"


def evaluate_shadow(
    outcomes: Sequence[BillOutcome],
    now: str,
    days: float = 7.0,
    observed_deltas: Optional[Mapping[str, float]] = None,
    window: int = DEFAULT_WINDOW,
    alpha0: float = DEFAULT_ALPHA0,
    gamma: float = DEFAULT_GAMMA,
) -> ShadowReport:
    """Main entry. Read-only: no state store, no chain write, no promotion.

    Ingests terminal outcomes in timestamp order, audits the rescue
    exemption, feeds the 4-strata ACI bank and computes the 7-day Champion
    vs Challenger Brier and ECE metrics before any weight promotion gate.
    The promotion gate itself is never armed here.
    """
    ordered = sorted(outcomes, key=lambda o: _parse_ts(o.observed_at))
    bank = ACIStrataBank(window, alpha0, gamma)
    for outcome in ordered:
        bank.observe(outcome)
    guard = RescueExemptionGuard()
    rescue_audit = guard.audit(ordered, observed_deltas)
    windowed = within_window(ordered, now, days)
    return ShadowReport(
        days=days,
        outcomes_in_window=len(windowed),
        strata=bank.snapshot(),
        champion_brier=brier_score(windowed, lambda o: o.p_champion),
        champion_ece=expected_calibration_error(windowed, lambda o: o.p_champion),
        challenger_brier=brier_score(windowed, lambda o: o.p_challenger),
        challenger_ece=expected_calibration_error(windowed, lambda o: o.p_challenger),
        rescue_audit=rescue_audit,
    )
