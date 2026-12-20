"""Red-team topology and scoring tests for the synthetic adversarial graph generator.

Covers the three required topologies: (a) sleeper-ring wash loops, (b) 2-hop
relay Sybil clusters, (c) HBA fan-out burst patterns. Asserts wash-cycle
non-amplification, generator determinism, the neutral 0.25 public CI stub
with zero private weights or spline data structures, and clean Champion vs
Challenger Brier and ECE logs.

Law S0: zero prose dashes in any string, comment or document.
"""

from __future__ import annotations

import json
import pathlib

from aci_shadow.redteam_graphs import (
    DEGREE_THRESHOLD,
    EPS,
    MODULE_ATTESTATION,
    NEUTRAL_STUB_WEIGHT,
    TOPOLOGIES,
    AdversarialGraph,
    brier_score,
    challenger_predictions,
    champion_predictions,
    degree_sum,
    ece,
    generate_all,
    generate_hba_fanout_burst,
    generate_relay_sybil_2hop,
    generate_sleeper_ring,
    incoming_weight,
    outgoing_weight,
    score_topologies,
    wash_cycles,
    wash_non_amplification,
)

MODULE_PATH = pathlib.Path(__file__).resolve().parent.parent / "redteam_graphs.py"


def graph_signature(graph: AdversarialGraph) -> str:
    return json.dumps(
        {
            "topology": graph.topology,
            "seed": graph.seed,
            "nodes": list(graph.nodes),
            "edges": [[e.src, e.dst, e.weight, e.kind] for e in graph.edges],
            "ground_truth": sorted(graph.ground_truth_wash),
        },
        sort_keys=True,
    )


def test_sleeper_ring_topology_shape():
    g = generate_sleeper_ring(n_agents=6, n_sleepers=2, seed=11)
    assert g.topology == "sleeper_ring"
    assert len(g.nodes) == 8
    ring_edges = [e for e in g.edges if e.src.startswith("a") and e.dst.startswith("a")]
    assert len(ring_edges) == 6
    relay_edges = [e for e in g.edges if e.kind == "relay"]
    assert len(relay_edges) == 4
    assert g.ground_truth_wash == frozenset(g.nodes)


def test_relay_sybil_2hop_topology_shape():
    g = generate_relay_sybil_2hop(n_clusters=3, relays_per_cluster=2, seed=12)
    assert g.topology == "relay_sybil_2hop"
    assert len(g.nodes) == 3 * (2 + 2 + 1)
    assert len(g.edges) == 3 * 2 * 3
    assert g.ground_truth_wash == frozenset(g.nodes)


def test_hba_fanout_burst_topology_shape():
    g = generate_hba_fanout_burst(n_hubs=2, fanout=4, bursts=3, seed=13)
    assert g.topology == "hba_fanout_burst"
    assert len(g.nodes) == 2 + 2 * 3 * 4
    assert len(g.edges) == 2 * 3 * (4 + 4)
    assert all(n.startswith("l") for n in g.ground_truth_wash)
    assert not any(n.startswith("h") for n in g.ground_truth_wash)


def test_wash_cycles_detected_per_topology():
    graphs = generate_all(seed=21)
    for name in TOPOLOGIES:
        cycles = wash_cycles(graphs[name])
        assert cycles, f"no wash cycles found for {name}"
    ring_cycles = wash_cycles(graphs["sleeper_ring"])
    assert any(len(c) == 6 for c in ring_cycles), "ring cycle over all six agents missing"


def test_wash_cycle_nonamplification():
    graphs = generate_all(seed=31)
    for name, graph in graphs.items():
        ratio = wash_non_amplification(graph)
        assert ratio <= 1.0 + EPS, f"{name} amplifies wash flow: ratio {ratio}"
        for node in sorted(graph.ground_truth_wash):
            assert incoming_weight(graph, node) >= outgoing_weight(graph, node) - EPS


def test_cycle_flow_conservation():
    graphs = generate_all(seed=41)
    for name, graph in graphs.items():
        for cyc in wash_cycles(graph):
            members = set(cyc)
            for node in cyc:
                inner_in = sum(e.weight for e in graph.edges if e.src in members and e.dst in members and e.dst == node)
                inner_out = sum(e.weight for e in graph.edges if e.src in members and e.dst in members and e.src == node)
                assert abs(inner_in - inner_out) < 1e-9, f"{name} cycle {cyc} leaks at {node}"


def test_generator_determinism():
    a = generate_all(seed=7)
    b = generate_all(seed=7)
    assert {k: graph_signature(v) for k, v in a.items()} == {k: graph_signature(v) for k, v in b.items()}
    c = generate_all(seed=8)
    for k in a:
        assert [(e.src, e.dst, e.weight, e.kind) for e in a[k].edges] == [
            (e.src, e.dst, e.weight, e.kind) for e in c[k].edges
        ]
        assert list(a[k].nodes) == list(c[k].nodes)
        assert a[k].seed != c[k].seed


def test_neutral_stub_weights():
    graphs = generate_all(seed=51)
    for name, graph in graphs.items():
        for e in graph.edges:
            assert e.weight == NEUTRAL_STUB_WEIGHT == 0.25, f"{name} edge {e.src}->{e.dst} off neutral stub"


def test_zero_private_internals():
    assert MODULE_ATTESTATION["private_weights"] is False
    assert MODULE_ATTESTATION["spline_tuples"] is False
    src = MODULE_PATH.read_text(encoding="utf-8")
    for banned in ("enclave", "SplineTuple", "spline_tuple(", "private_weight ="):
        assert banned.lower() not in src.lower(), f"banned private-internals token present: {banned}"


def test_brier_score_values():
    assert brier_score([1.0, 0.0], [1.0, 0.0]) == 0.0
    assert abs(brier_score([0.75, 0.25], [1.0, 0.0]) - (0.0625 + 0.0625) / 2) < 1e-12
    assert brier_score([], []) == 0.0


def test_ece_values():
    assert ece([1.0, 0.0], [1.0, 0.0]) == 0.0
    assert ece([0.75, 0.75], [1.0, 0.0]) > 0.0
    assert ece([], []) == 0.0


def test_challenger_beats_champion_brier_all_topologies():
    log = score_topologies()
    for name in TOPOLOGIES:
        entry = log[name]
        assert entry["challenger_wins_brier"], f"{name}: challenger lost on Brier: {entry}"
        assert entry["brier_challenger"] < entry["brier_champion"], f"{name}: strict Brier win expected"


def test_challenger_beats_champion_ece_all_topologies():
    log = score_topologies()
    for name in TOPOLOGIES:
        entry = log[name]
        assert entry["challenger_wins_ece"], f"{name}: challenger lost on ECE: {entry}"


def test_challenger_matches_ground_truth():
    graphs = generate_all(seed=61)
    for name, graph in graphs.items():
        flagged = {n for n, p in challenger_predictions(graph).items() if p > 0.5}
        assert flagged == set(graph.ground_truth_wash), f"{name}: challenger flag set diverges from ground truth"
        champ_flagged = {n for n, p in champion_predictions(graph).items() if p > 0.5}
        if name == "hba_fanout_burst":
            assert champ_flagged != set(graph.ground_truth_wash), "champion must fall into the fan-out trap"


def _prose_lines(path: pathlib.Path) -> list[str]:
    """Prose only: docstrings plus comments, never executable code."""

    import ast
    import io
    import tokenize

    src = path.read_text(encoding="utf-8")
    out: list[str] = []
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            doc = ast.get_docstring(node)
            if doc:
                out.extend(doc.split("\n"))
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        if tok.type == tokenize.COMMENT:
            out.append(tok.string.lstrip("# "))
    return out


def test_law_s0_sources_clean():
    for path in (MODULE_PATH, pathlib.Path(__file__).resolve()):
        for line in _prose_lines(path):
            s = line.strip()
            assert "\u2013" not in s and "\u2014" not in s and "\u2015" not in s, f"{path.name} prose en/em dash: {s}"
            assert " - " not in s, f"{path.name} prose spaced hyphen: {s}"
            assert "--" not in s, f"{path.name} prose double hyphen: {s}"


def test_degree_threshold_constant():
    assert DEGREE_THRESHOLD == 3
    g = generate_hba_fanout_burst(n_hubs=1, fanout=4, bursts=3, seed=71)
    hub = "h0"
    leaf = "l0b0f0"
    assert degree_sum(g, hub) >= DEGREE_THRESHOLD
    assert degree_sum(g, leaf) < DEGREE_THRESHOLD + 1