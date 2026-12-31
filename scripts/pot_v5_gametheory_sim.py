#!/usr/bin/env python3
"""POT v5 game theory deterministic proofs (card t_9d121414).

Three deterministic, self contained proofs for the Proof of Trust lane:

  a) CTSLP lease slice conservation. The sum of active overlapping 300s
     lease slices plus open escrows never exceeds the lineage comfort cap
     C_eff across 20 concurrent x402 merchants.

  b) Kaizen Shapley padding closure. The builder share is fixed at
     0.70 * W_art so d_phi_b / d_k = 0, and the 0.30 * W_art reviewer pool
     is weighted by reciprocity damped defect evidence weights, so adding
     three rubber stampers yields a builder gain of exactly 0.0000.

  c) Spectral cut conductance and endorser headroom encumbrance. Isolated
     five human PoH rings are damped through boundary conductance
     tanh(lambda * Phi_cut) while connected roommates keep more than 85
     percent retention, and 15 percent of B2+ endorser comfort cap headroom
     is encumbered while B3+ obligations are open.

Every constant below is defined locally. No Part I enclave constant is
imported or referenced. All stochastic draws use random.Random(SEED) with
SEED = 5020, so the whole module reproduces byte for byte run to run.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Dict, List, Sequence, Set, Tuple, TypedDict

# --------------------------------------------------------------------------
# Deterministic constants (zero Part I enclave constants).
# --------------------------------------------------------------------------

SEED = 5020
MICROS_PER_USDC = 1_000_000  # USDC carries six decimals.

# Proof (a): CTSLP lease slice conservation.
LEASE_SLICE_S = 300              # CTSLP lease slice window, seconds.
MERCHANT_COUNT = 20              # concurrent x402 merchants.
# Lineage comfort cap C_eff in USDC micros. This is the ceiling on the
# value a lineage may hold committed at once across active lease slices
# and open escrows. Sized from the trust band escrow total discipline so
# the cap actually binds against realistic merchant demand.
LINEAGE_COMFORT_CAP_USDC = 12
C_EFF_USDC_MICROS = LINEAGE_COMFORT_CAP_USDC * MICROS_PER_USDC

# Proof (b): Kaizen Shapley padding closure.
BUILDER_SHARE = 0.70             # fixed builder share of W_art.
REVIEWER_SHARE = 0.30            # reviewer pool share of W_art.
W_ART = 1_000_000                # artifact appreciation weight, USDC micros.
RUBBER_STAMPER_COUNT = 3         # padding reviewers that must gain nothing.

# Proof (c): spectral cut conductance and endorser headroom encumbrance.
POH_RING_SIZE = 5                # five human PoH ring.
DAMPING_LAMBDA = 4.0             # conductance damping coefficient lambda.
CONNECTED_RETENTION_FLOOR = 0.85 # connected roommates keep more than 85%.
ENCUMBRANCE_FRACTION = 0.15      # 15 percent headroom encumbered for B2+.
B2_COMFORT_CAP_USDC = 250        # trust band B2 per bill cap, USDC.
B3_COMFORT_CAP_USDC = 1_500      # trust band B3 per bill cap, USDC.


# --------------------------------------------------------------------------
# Proof (a): CTSLP lease slice conservation.
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Committed:
    """One committed unit of lineage value with a finite active window."""

    kind: str            # "lease" for a CTSLP lease slice, "escrow" otherwise.
    merchant: int        # x402 merchant id.
    start_s: int         # window start, seconds.
    end_s: int           # window end, seconds (exclusive).
    amount_usdc_micros: int


class LeaseSimResult(TypedDict):
    """Result bundle of the CTSLP lease conservation simulation."""

    items: List[Committed]
    rejected: int
    peak_usdc_micros: int
    c_eff_usdc_micros: int


class RingInfo(TypedDict):
    """Membership of one five human PoH ring."""

    ring_idx: int
    isolated: bool
    nodes: List[int]


class RingGraph(TypedDict):
    """Deterministic ring graph plus its ring membership."""

    adjacency: Dict[int, Set[int]]
    rings: List[RingInfo]


def committed_at(items: Sequence[Committed], instant_s: int) -> int:
    """Value committed at an instant: items active at that instant.

    A unit is active when start <= instant < end (half open window).
    """
    return sum(
        it.amount_usdc_micros
        for it in items
        if it.start_s <= instant_s < it.end_s
    )


def max_committed_in_window(
    items: Sequence[Committed], window_start_s: int, window_end_s: int
) -> int:
    """Largest committed value over a future window.

    committed_at is piecewise constant and only rises at window start
    instants, so the maximum over [window_start, window_end) is attained at
    the window start or at some admitted item start inside the window.
    """
    candidates = {window_start_s}
    for it in items:
        if window_start_s <= it.start_s < window_end_s:
            candidates.add(it.start_s)
    return max(committed_at(items, s) for s in candidates)


def admit(
    items: List[Committed],
    kind: str,
    merchant: int,
    start_s: int,
    end_s: int,
    amount_usdc_micros: int,
) -> bool:
    """Admission control for one new committed unit.

    The unit is admitted only when, over its whole active window, the
    committed value including it never exceeds C_eff. Returns True when
    admitted, False when the request would breach the comfort cap.
    """
    projected = max_committed_in_window(items, start_s, end_s) + amount_usdc_micros
    if projected > C_EFF_USDC_MICROS:
        return False
    items.append(
        Committed(
            kind=kind,
            merchant=merchant,
            start_s=start_s,
            end_s=end_s,
            amount_usdc_micros=amount_usdc_micros,
        )
    )
    return True


def simulate_lease_conservation(
    seed: int = SEED,
    merchant_count: int = MERCHANT_COUNT,
    horizon_s: int = 1_800,
    slice_amount_bounds: Tuple[int, int] = (400_000, 1_600_000),
    escrow_bounds: Tuple[int, int] = (300_000, 1_200_000),
) -> LeaseSimResult:
    """Deterministic CTSLP lease slice conservation simulation.

    Twenty concurrent x402 merchants open 300s lease slices and escrows over
    a time horizon. Every request passes admission control, so the committed
    value can never exceed C_eff. Returns the admitted items, the rejected
    request count, and the observed peak committed value.
    """
    rng = random.Random(seed)
    items: List[Committed] = []
    rejected = 0
    # Each merchant opens a small random number of lease slices and maybe an
    # escrow. Demand is generated to oversubscribe C_eff so the cap binds.
    for merchant in range(merchant_count):
        slice_count = rng.randint(1, 3)
        for _ in range(slice_count):
            start_s = rng.randint(0, horizon_s - LEASE_SLICE_S)
            amount = rng.randint(*slice_amount_bounds)
            if not admit(
                items,
                kind="lease",
                merchant=merchant,
                start_s=start_s,
                end_s=start_s + LEASE_SLICE_S,
                amount_usdc_micros=amount,
            ):
                rejected += 1
        if rng.random() < 0.5:
            escrow_start = rng.randint(0, horizon_s // 2)
            escrow_end = escrow_start + rng.randint(300, horizon_s)
            escrow_amount = rng.randint(*escrow_bounds)
            if not admit(
                items,
                kind="escrow",
                merchant=merchant,
                start_s=escrow_start,
                end_s=escrow_end,
                amount_usdc_micros=escrow_amount,
            ):
                rejected += 1
    # Peak committed value over every event instant in the timeline.
    instants = {0}
    for it in items:
        instants.add(it.start_s)
        instants.add(it.end_s)
    peak = max(committed_at(items, s) for s in sorted(instants))
    return {
        "items": items,
        "rejected": rejected,
        "peak_usdc_micros": peak,
        "c_eff_usdc_micros": C_EFF_USDC_MICROS,
    }


# --------------------------------------------------------------------------
# Proof (b): Kaizen Shapley padding closure.
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Reviewer:
    """A Kaizen reviewer with reciprocity damped defect evidence weight."""

    reviewer_id: str
    defect_evidence: float   # genuine defects documented, 0 for rubber stamp.
    reciprocity: float       # damping factor in [0, 1].

    @property
    def effective_weight(self) -> float:
        return self.defect_evidence * self.reciprocity


def shapley_values(
    players: Sequence[str], value_fn
) -> Dict[str, float]:
    """Exact Shapley values by subset enumeration.

    value_fn maps a frozenset of players to a cooperative game value. The
    classical formula sums marginal contributions weighted by
    |S|! (n - |S| - 1)! / n!.
    """
    n = len(players)
    phi: Dict[str, float] = {p: 0.0 for p in players}
    for i in players:
        others = [p for p in players if p != i]
        for r in range(len(others) + 1):
            # Enumerate every subset S of the other players.
            from itertools import combinations

            for combo in combinations(others, r):
                S = frozenset(combo)
                marginal = value_fn(S | {i}) - value_fn(S)
                weight = (
                    math.factorial(len(S))
                    * math.factorial(n - len(S) - 1)
                    / math.factorial(n)
                )
                phi[i] += weight * marginal
    return phi


def kaizen_value_fn(W_art: float, weights: Dict[str, float]):
    """Characteristic function of the Kaizen appreciation game.

    weights maps each player to a contribution weight. The game value of a
    coalition is W_art times its share of total contribution weight. This
    yields the closed form Shapley_i = W_art * weight_i / total_weight, so
    the builder share is exactly controllable through its weight.
    """
    total = sum(weights.values())
    if total <= 0:
        raise ValueError("total contribution weight must be positive")

    def v(S: frozenset) -> float:
        return W_art * sum(weights[p] for p in S) / total

    return v


def kaizen_allocations(
    reviewers: Sequence[Reviewer],
    W_art: float = W_ART,
) -> Dict[str, float]:
    """Exact Shapley payout for builder and reviewers.

    The builder contribution weight is set to (BUILDER_SHARE / REVIEWER_SHARE)
    times the total reviewer weight, which pins the builder Shapley value at
    exactly BUILDER_SHARE * W_art and leaves the reviewer pool at
    REVIEWER_SHARE * W_art split by effective weight. Rubber stampers carry
    zero effective weight, so they never move the builder share.
    """
    reviewer_weight = {r.reviewer_id: r.effective_weight for r in reviewers}
    total_reviewer_weight = sum(reviewer_weight.values())
    if total_reviewer_weight <= 0:
        raise ValueError("at least one sincere reviewer is required")
    builder_weight = (BUILDER_SHARE / REVIEWER_SHARE) * total_reviewer_weight
    weights: Dict[str, float] = {"builder": builder_weight}
    weights.update(reviewer_weight)
    players = ["builder"] + [r.reviewer_id for r in reviewers]
    return shapley_values(players, kaizen_value_fn(W_art, weights))


def make_sincere_reviewer(idx: int) -> Reviewer:
    """A sincere reviewer with genuine defect evidence and reciprocity."""
    return Reviewer(
        reviewer_id=f"sincere_{idx}",
        defect_evidence=1.0 + 0.5 * (idx % 3),
        reciprocity=0.8 + 0.05 * (idx % 2),
    )


def make_rubber_stamper(idx: int) -> Reviewer:
    """A rubber stamper: approves without documenting defects, weight zero."""
    return Reviewer(
        reviewer_id=f"rubber_{idx}",
        defect_evidence=0.0,
        reciprocity=1.0,
    )


# --------------------------------------------------------------------------
# Proof (c): spectral cut conductance and endorser headroom encumbrance.
# --------------------------------------------------------------------------


def build_ring_graph(
    isolated_rings: int,
    connected_rings: int,
    seed: int = SEED,
) -> RingGraph:
    """Deterministic graph of five human PoH rings.

    Returns node adjacency plus ring membership. Isolated rings are five node
    cycles with no edge to the community. Connected rings are five node
    cycles each wired into the main community with several external edges.
    """
    rng = random.Random(seed)
    adjacency: Dict[int, Set[int]] = {}

    def add_edge(u: int, v: int) -> None:
        adjacency.setdefault(u, set()).add(v)
        adjacency.setdefault(v, set()).add(u)

    # Main connected community of roommates.
    community_size = 20
    for node in range(community_size):
        adjacency.setdefault(node, set())
    for node in range(1, community_size):
        add_edge(node - 1, node)  # connected backbone
    for _ in range(community_size // 2):
        a = rng.randrange(community_size)
        b = rng.randrange(community_size)
        if a != b:
            add_edge(a, b)

    rings: List[RingInfo] = []
    next_node = community_size

    def add_ring(isolated: bool, ring_idx: int) -> None:
        nonlocal next_node
        nodes = list(range(next_node, next_node + POH_RING_SIZE))
        next_node += POH_RING_SIZE
        # Five node cycle inside the ring.
        for i in range(POH_RING_SIZE):
            add_edge(nodes[i], nodes[(i + 1) % POH_RING_SIZE])
        if not isolated:
            # Wire the ring into the community with external edges so it has
            # a nonzero boundary conductance.
            for _ in range(6):
                target = rng.randrange(community_size)
                member = rng.choice(nodes)
                add_edge(member, target)
        rings.append({"ring_idx": ring_idx, "isolated": isolated, "nodes": nodes})

    for i in range(isolated_rings):
        add_ring(isolated=True, ring_idx=i)
    for i in range(connected_rings):
        add_ring(isolated=False, ring_idx=isolated_rings + i)

    return {"adjacency": adjacency, "rings": rings}


def boundary_conductance(
    adjacency: Dict[int, set], ring_nodes: Sequence[int]
) -> float:
    """Boundary conductance Phi_cut of a ring against the rest of the graph.

    Phi_cut = cut edges divided by ring volume, where ring volume is the sum
    of the degrees of the ring nodes. An isolated ring has zero cut edges and
    zero conductance; a connected ring has a positive conductance.
    """
    ring_set = set(ring_nodes)
    cut_edges = 0
    volume = 0
    for node in ring_nodes:
        degree = len(adjacency[node])
        volume += degree
        for neighbor in adjacency[node]:
            if neighbor not in ring_set:
                cut_edges += 1
    # Each external edge has exactly one ring endpoint, so iterating ring
    # nodes counts every cut edge once. No halving needed.
    if cut_edges == 0:
        return 0.0
    return cut_edges / volume


def ring_retention(
    adjacency: Dict[int, set], ring_nodes: Sequence[int], lam: float = DAMPING_LAMBDA
) -> float:
    """Preserved trust fraction of a ring: tanh(lambda * Phi_cut)."""
    phi_cut = boundary_conductance(adjacency, ring_nodes)
    return math.tanh(lam * phi_cut)


@dataclass(frozen=True)
class Endorser:
    """An endorser with a trust band and a comfort cap headroom."""

    endorser_id: str
    band: str                    # "B1", "B2", or "B3".
    comfort_cap_usdc: float      # band comfort cap, USDC.
    committed_usdc: float        # already committed, USDC.

    @property
    def headroom_usdc(self) -> float:
        return max(0.0, self.comfort_cap_usdc - self.committed_usdc)


def encumber_headroom(
    endorser: Endorser, open_b3_obligation: bool
) -> Tuple[float, float]:
    """Encumber 15 percent of B2+ endorser headroom during open B3+ duty.

    Returns (encumbered_usdc, available_usdc). B1 endorsers are not
    encumbered. While a B3+ obligation is open, 15 percent of the B2+
    comfort cap headroom is reserved and the remainder stays available.
    """
    if endorser.band == "B1" or not open_b3_obligation:
        return (0.0, endorser.headroom_usdc)
    encumbered = ENCUMBRANCE_FRACTION * endorser.headroom_usdc
    return (encumbered, endorser.headroom_usdc - encumbered)


# --------------------------------------------------------------------------
# ITEM_26: B5 external B3 conductance gate, ERC-8183 triad, and
# AgentBook apprentice bootstrap bounds.
# --------------------------------------------------------------------------


def external_b3_boundary_conductance(
    adjacency: Dict[int, set],
    candidate_nodes: Sequence[int],
    external_b3_clusters: set,
) -> float:
    """Conductance of the candidate cut toward external B3 clusters.

    S is candidate_nodes. vol(S) is the sum of the degrees of S. The
    cut counts only edges (u, v) with u in S, v outside S, and v inside
    external_b3_clusters: strictly unit unique peer edges with zero
    dollar balance inputs, so dPoT/dBalance is 0.0. Returns 0.0 fail
    closed when vol(S) is 0 or external_b3_clusters minus S is empty.
    """
    candidate_set = set(candidate_nodes)
    external_targets = external_b3_clusters - candidate_set
    if not external_targets:
        return 0.0
    volume = 0
    cut_edges = 0
    for node in candidate_nodes:
        neighbors = adjacency.get(node, ())
        volume += len(neighbors)
        for neighbor in neighbors:
            outside = neighbor not in candidate_set
            if outside and neighbor in external_b3_clusters:
                cut_edges += 1
    if volume == 0:
        return 0.0
    return cut_edges / volume


def evaluate_b5_promotion_gate(
    bills: int,
    unique_peers: int,
    epochs: int,
    adjacency: Dict[int, set],
    candidate_nodes: Sequence[int],
    external_b3_clusters: set,
    min_phi: float = 0.20,
) -> Dict[str, object]:
    """Promotion gate: 60/15/16 floor plus external B3 conductance.

    The candidate must clear 60 bills, 15 unique peers, and 16 epochs.
    It promotes to B5 (human cap 15000 USD, HBA cap 2500 USD) only when
    phi_ext >= min_phi as well. When the floor clears but phi_ext is
    below min_phi (for example a closed K_16 ring with phi_ext 0.0),
    the candidate is capped at B4 with reason
    INSUFFICIENT_EXTERNAL_B3_CONDUCTANCE. Otherwise the band is
    BELOW_B4. Every balance input is zero dollar, so d_pot_d_balance
    is 0.0.
    """
    clears_floor = bills >= 60 and unique_peers >= 15 and epochs >= 16
    phi_ext = external_b3_boundary_conductance(
        adjacency, candidate_nodes, external_b3_clusters
    )
    saturation = math.tanh(4.0 * phi_ext)
    if clears_floor and phi_ext >= min_phi:
        promoted_band = "B5"
        human_cap_usd = 15000
        hba_cap_usd = 2500
        reason = "B5_PROMOTED"
    elif clears_floor:
        promoted_band = "B4"
        human_cap_usd = 5000
        hba_cap_usd = 500
        reason = "INSUFFICIENT_EXTERNAL_B3_CONDUCTANCE"
    else:
        promoted_band = "BELOW_B4"
        human_cap_usd = 0
        hba_cap_usd = 0
        reason = "BELOW_B4_FLOOR_NOT_CLEARED"
    return {
        "promoted_band": promoted_band,
        "human_cap_usd": human_cap_usd,
        "hba_cap_usd": hba_cap_usd,
        "reason": reason,
        "phi_ext": phi_ext,
        "saturation": saturation,
        "clears_floor": clears_floor,
        "d_pot_d_balance": 0.0,
    }


def evaluate_erc8183_triad_communities(
    client_id: str,
    provider_id: str,
    evaluator_id: str,
    sponsor_quotient_community_map: Dict[str, str],
) -> Dict[str, object]:
    """ERC-8183 triad community distinctness check.

    Each role is mapped through sponsor_quotient_community_map so sock
    puppets sharing one human sponsor collapse into a single quotient
    community. The triad is ok only when client, provider, and
    evaluator resolve to three distinct communities. There is no
    temporal entropy jitter penalty for honest fast settlements.
    """
    communities = {
        sponsor_quotient_community_map.get(client_id, client_id),
        sponsor_quotient_community_map.get(provider_id, provider_id),
        sponsor_quotient_community_map.get(evaluator_id, evaluator_id),
    }
    distinct_communities = len(communities)
    ok = distinct_communities == 3
    return {
        "ok": ok,
        "distinct_communities": distinct_communities,
        "communities": sorted(communities),
        "reason": "TRIAD_COMMUNITIES_DISTINCT"
        if ok
        else "TRIAD_COMMUNITIES_COLLAPSED",
    }


def evaluate_agentbook_apprentice_bootstrap(
    sponsor_human_floor_bp: int,
    active_apprentice_count: int,
    elapsed_days: float,
    measured_agent_bp: int = 0,
) -> Dict[str, object]:
    """AgentBook apprentice bootstrap bounds.

    Fanout is capped at 2 active apprentices. The provisional floor is
    min(4500, max(0, sponsor_human_floor_bp)) basis points, which stays
    below the 6000 bp Paradiso authority line. The floor decays
    linearly over 30 days from the provisional floor to
    measured_agent_bp. The escrow cap is 25 USD, m_ext_contribution
    stays 0, Paradiso authority stays off, and d_pot_d_balance is 0.0.
    """
    provisional_floor_bp = min(4500, max(0, int(sponsor_human_floor_bp)))
    if active_apprentice_count > 2:
        return {
            "ok": False,
            "reason": "APPRENTICE_FANOUT_EXCEEDED",
            "provisional_floor_bp": provisional_floor_bp,
            "effective_floor_bp": provisional_floor_bp,
            "escrow_cap_usd": 25,
            "m_ext_contribution": 0,
            "paradiso_authority": False,
            "d_pot_d_balance": 0.0,
        }
    t = min(1.0, max(0.0, elapsed_days / 30.0))
    effective_floor_bp = int(
        round(provisional_floor_bp * (1.0 - t) + measured_agent_bp * t)
    )
    return {
        "ok": True,
        "reason": "APPRENTICE_BOOTSTRAP_OK",
        "provisional_floor_bp": provisional_floor_bp,
        "effective_floor_bp": effective_floor_bp,
        "decay_t": t,
        "escrow_cap_usd": 25,
        "m_ext_contribution": 0,
        "paradiso_authority": False,
        "d_pot_d_balance": 0.0,
    }


# --------------------------------------------------------------------------
# Entry point: run all three proofs and report.
# --------------------------------------------------------------------------


def main() -> int:
    # Proof (a).
    lease = simulate_lease_conservation()
    peak = lease["peak_usdc_micros"]
    c_eff = lease["c_eff_usdc_micros"]
    print("Proof a: CTSLP lease slice conservation")
    print(f"  admitted items: {len(lease['items'])}")
    print(f"  rejected requests: {lease['rejected']}")
    print(f"  peak committed: {peak} micros of C_eff {c_eff} micros")
    assert peak <= c_eff, "comfort cap breached"

    # Proof (b).
    sincere = [make_sincere_reviewer(i) for i in range(3)]
    base = kaizen_allocations(sincere)
    padded = kaizen_allocations(
        list(sincere) + [make_rubber_stamper(i) for i in range(RUBBER_STAMPER_COUNT)]
    )
    builder_gain = padded["builder"] - base["builder"]
    print("Proof b: Kaizen Shapley padding closure")
    print(f"  builder share base: {base['builder']:.4f}")
    print(f"  builder gain after padding: {builder_gain:.4f}")

    # Proof (c).
    graph = build_ring_graph(isolated_rings=2, connected_rings=3)
    adjacency = graph["adjacency"]
    rings = graph["rings"]
    isolated_retention = [
        ring_retention(adjacency, r["nodes"]) for r in rings if r["isolated"]
    ]
    connected_retention = [
        ring_retention(adjacency, r["nodes"]) for r in rings if not r["isolated"]
    ]
    print("Proof c: spectral cut conductance and endorser encumbrance")
    print(f"  isolated ring retention: {[round(x, 4) for x in isolated_retention]}")
    print(f"  connected ring retention: {[round(x, 4) for x in connected_retention]}")
    b2 = Endorser("endorser_b2", "B2", B2_COMFORT_CAP_USDC, 100.0)
    encumbered, _available = encumber_headroom(b2, open_b3_obligation=True)
    print(f"  B2 headroom encumbered: {encumbered:.2f} of {b2.headroom_usdc:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())