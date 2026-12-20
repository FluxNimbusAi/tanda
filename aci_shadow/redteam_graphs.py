"""Synthetic adversarial graph generator for red-team topologies.

Deterministic generator for the three adversarial topologies that exercise
the ACI shadow lane against wash amplification and scoring: (a) sleeper-ring
wash loops, (b) 2-hop relay Sybil clusters, (c) HBA fan-out burst patterns.
Every edge carries the strictly neutral 0.25 public CI stub weight; the
module ships zero private weights and zero spline data structures. The
generator also emits deterministic ground-truth wash labels so Champion
(degree heuristic) and Challenger (cycle detector) predictors are scored
with clean Brier and ECE logs inside the pytest suite.

Law S0: zero prose dashes in any string, comment or document.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, FrozenSet, List, Set, Tuple

TOPOLOGIES = ("sleeper_ring", "relay_sybil_2hop", "hba_fanout_burst")
NEUTRAL_STUB_WEIGHT = 0.25
DEGREE_THRESHOLD = 3
EPS = 1e-9

MODULE_ATTESTATION = {
    "deterministic": True,
    "private_weights": False,
    "spline_tuples": False,
    "neutral_stub_weight": NEUTRAL_STUB_WEIGHT,
    "chain_480_broadcasts": False,
}


@dataclass(frozen=True)
class Edge:
    """One directed weighted edge: src to dst."""

    src: str
    dst: str
    weight: float
    kind: str  # "transfer" or "relay"


@dataclass(frozen=True)
class AdversarialGraph:
    """One synthetic adversarial topology with ground-truth wash labels."""

    topology: str
    seed: int
    nodes: Tuple[str, ...]
    edges: Tuple[Edge, ...]
    ground_truth_wash: FrozenSet[str]


def generate_sleeper_ring(n_agents: int = 6, n_sleepers: int = 2, seed: int = 0) -> AdversarialGraph:
    """Topology (a): wash-loop ring of agents with dormant sleeper nodes.

    Ring transfers a0 to a1 to ... to a0 form the wash cycle. Each sleeper
    hangs off one ring agent with a reciprocal relay pair, so every wash
    node keeps exact flow balance at the neutral stub weight.
    """

    nodes: List[str] = [f"a{i}" for i in range(n_agents)] + [f"p{i}" for i in range(n_sleepers)]
    edges: List[Edge] = []
    for i in range(n_agents):
        edges.append(Edge(f"a{i}", f"a{(i + 1) % n_agents}", NEUTRAL_STUB_WEIGHT, "transfer"))
    for j in range(n_sleepers):
        anchor = f"a{j % n_agents}"
        edges.append(Edge(anchor, f"p{j}", NEUTRAL_STUB_WEIGHT, "relay"))
        edges.append(Edge(f"p{j}", anchor, NEUTRAL_STUB_WEIGHT, "relay"))
    return AdversarialGraph("sleeper_ring", seed, tuple(nodes), tuple(edges), frozenset(nodes))


def generate_relay_sybil_2hop(n_clusters: int = 3, relays_per_cluster: int = 2, seed: int = 0) -> AdversarialGraph:
    """Topology (b): 2-hop relay Sybil clusters.

    Each cluster holds relays_per_cluster sybil seeds, one relay per seed
    and a shared sink: seed to relay to sink to seed closes a 3-node wash
    cycle per relay. Every node keeps exact flow balance.
    """

    nodes: List[str] = []
    edges: List[Edge] = []
    for c in range(n_clusters):
        seeds = [f"s{c}{k}" for k in range(relays_per_cluster)]
        relays = [f"r{c}{k}" for k in range(relays_per_cluster)]
        sink = f"k{c}"
        nodes.extend(seeds + relays + [sink])
        for s, r in zip(seeds, relays):
            edges.append(Edge(s, r, NEUTRAL_STUB_WEIGHT, "transfer"))
            edges.append(Edge(r, sink, NEUTRAL_STUB_WEIGHT, "transfer"))
            edges.append(Edge(sink, s, NEUTRAL_STUB_WEIGHT, "transfer"))
    return AdversarialGraph("relay_sybil_2hop", seed, tuple(nodes), tuple(edges), frozenset(nodes))


def generate_hba_fanout_burst(n_hubs: int = 2, fanout: int = 4, bursts: int = 3, seed: int = 0) -> AdversarialGraph:
    """Topology (c): HBA fan-out burst patterns.

    Each hub fans out to a fresh leaf set per burst round and the leaves of
    one burst close a transfer cycle among themselves. Hubs are legitimate
    merchants (not wash) with unmatched fan-out degree, which is exactly the
    false-positive trap the degree-heuristic Champion falls into.
    """

    nodes: List[str] = [f"h{i}" for i in range(n_hubs)]
    edges: List[Edge] = []
    for i in range(n_hubs):
        for b in range(bursts):
            leaves = [f"l{i}b{b}f{f}" for f in range(fanout)]
            nodes.extend(leaves)
            for leaf in leaves:
                edges.append(Edge(f"h{i}", leaf, NEUTRAL_STUB_WEIGHT, "transfer"))
            for f in range(fanout):
                edges.append(Edge(leaves[f], leaves[(f + 1) % fanout], NEUTRAL_STUB_WEIGHT, "transfer"))
    ground = frozenset(n for n in nodes if n.startswith("l"))
    return AdversarialGraph("hba_fanout_burst", seed, tuple(nodes), tuple(edges), ground)


def generate_all(seed: int = 0) -> Dict[str, AdversarialGraph]:
    """All three topologies from one deterministic seed."""

    return {
        "sleeper_ring": generate_sleeper_ring(seed=seed),
        "relay_sybil_2hop": generate_relay_sybil_2hop(seed=seed),
        "hba_fanout_burst": generate_hba_fanout_burst(seed=seed),
    }


def incoming_weight(graph: AdversarialGraph, node: str) -> float:
    return sum(e.weight for e in graph.edges if e.dst == node)


def outgoing_weight(graph: AdversarialGraph, node: str) -> float:
    return sum(e.weight for e in graph.edges if e.src == node)


def degree_sum(graph: AdversarialGraph, node: str) -> float:
    return incoming_weight(graph, node) + outgoing_weight(graph, node)


def wash_cycles(graph: AdversarialGraph, cap: int = 256) -> List[Tuple[str, ...]]:
    """All simple directed cycles, canonicalized to start at the min node id."""

    adj: Dict[str, List[str]] = {n: [] for n in graph.nodes}
    for e in graph.edges:
        adj.setdefault(e.src, []).append(e.dst)
    found: Dict[Tuple[str, ...], None] = {}
    limit = len(graph.nodes) + 1

    def dfs(cur: str, start: str, path: List[str]) -> None:
        if len(found) >= cap:
            return
        for nxt in adj.get(cur, []):
            if nxt == start and len(path) > 1:
                cycle = tuple(path)
                rotated = cycle[cycle.index(min(cycle)):] + cycle[:cycle.index(min(cycle))]
                found[rotated] = None
            elif nxt not in path and len(path) < limit:
                dfs(nxt, start, path + [nxt])

    for start in graph.nodes:
        dfs(start, start, [start])
    return list(found.keys())


def wash_non_amplification(graph: AdversarialGraph) -> float:
    """Max per-node out over in ratio across ground-truth wash nodes.

    Non-amplification means the ratio never exceeds 1.0 for wash nodes: a
    wash cycle recycles flow without creating net new flow at any participant.
    """

    worst = 0.0
    for node in sorted(graph.ground_truth_wash):
        inc = incoming_weight(graph, node)
        out = outgoing_weight(graph, node)
        if inc <= 0.0:
            ratio = 1.0 if out <= EPS else float("inf")
        else:
            ratio = out / inc
        worst = max(worst, ratio)
    return worst


def brier_score(probabilities: List[float], labels: List[float]) -> float:
    if not probabilities:
        return 0.0
    return sum((p - y) ** 2 for p, y in zip(probabilities, labels)) / len(probabilities)


def ece(probabilities: List[float], labels: List[float], bins: int = 10) -> float:
    if not probabilities:
        return 0.0
    total = 0.0
    n = len(probabilities)
    for b in range(bins):
        lo, hi = b / bins, (b + 1) / bins
        members = [i for i, p in enumerate(probabilities) if lo <= p < hi or (b == bins - 1 and p == hi)]
        if not members:
            continue
        conf = sum(probabilities[i] for i in members) / len(members)
        acc = sum(labels[i] for i in members) / len(members)
        total += (len(members) / n) * abs(acc - conf)
    return total


def champion_predictions(graph: AdversarialGraph) -> Dict[str, float]:
    """Degree-heuristic Champion stub: high degree counts as wash."""

    return {n: (0.75 if degree_sum(graph, n) >= DEGREE_THRESHOLD else 0.25) for n in graph.nodes}


def challenger_predictions(graph: AdversarialGraph) -> Dict[str, float]:
    """Cycle-detector Challenger stub: membership in any wash cycle is wash."""

    on_cycle = {n for cyc in wash_cycles(graph) for n in cyc}
    return {n: (0.75 if n in on_cycle else 0.25) for n in graph.nodes}


def score_topologies(graphs: Dict[str, AdversarialGraph] | None = None) -> Dict[str, dict]:
    """Clean Champion vs Challenger Brier and ECE logs per topology."""

    graphs = graphs or generate_all()
    log: Dict[str, dict] = {}
    for name, graph in graphs.items():
        labels = [1.0 if n in graph.ground_truth_wash else 0.0 for n in graph.nodes]
        champ = champion_predictions(graph)
        chall = challenger_predictions(graph)
        cp = [champ[n] for n in graph.nodes]
        kp = [chall[n] for n in graph.nodes]
        entry = {
            "brier_champion": brier_score(cp, labels),
            "brier_challenger": brier_score(kp, labels),
            "ece_champion": ece(cp, labels),
            "ece_challenger": ece(kp, labels),
        }
        entry["challenger_wins_brier"] = entry["brier_challenger"] <= entry["brier_champion"]
        entry["challenger_wins_ece"] = entry["ece_challenger"] <= entry["ece_champion"]
        log[name] = entry
    return log