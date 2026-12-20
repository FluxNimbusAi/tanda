"""Canonical Python-lane reference equations for the TandaBill trust lane
(card t_9d121401, FluxNimbusAi/tanda).

Ground-truth oracle only. Scope contract: packages/trust-guard/src stays
strictly JS verification with zero scoring internals and zero enclave
tokens; nothing in this module is wired into that package. Nonce uniqueness
remains the attestation registry's job (see the package README), so the
NSMF lane models verified-human mass flow, never replay state.

Lanes:
  1. AV-SBCC  attestation-volume-scaled capacity band ceiling.
  2. NSMF     network sybil mass flow: Edmonds-Karp max-flow from a
              supersource S through verified human nullifiers (c0 = 1.0),
              across lease/counterparty edges, into sink T. Unverified bot
              nullifiers enter with capacity 0.0 and can never carry flow.
  3. RFC 8693 token-exchange depth decay over a floor series.
"""

import math
from collections import deque

# --------------------------------------------------------------------------
# Lane 1: AV-SBCC
# --------------------------------------------------------------------------


def av_sbcc_cap(tx_amounts):
    """Canonical AV-SBCC capacity ceiling for a transaction amount series."""
    n_eff = sum(min(1.0, v / 100.0) for v in tx_amounts)
    mu_t = min(96.0, 50.0 + 3.5 * math.log1p(2.2 * n_eff))
    h_t = 4.0 + 34.0 / math.sqrt(1.0 + 0.85 * n_eff)
    floor_t = max(0.0, mu_t - h_t)
    return round(
        min(
            1500.0,
            25.0 + 1.85 * (floor_t / 100.0) * sum(min(250.0, v) for v in tx_amounts),
        ),
        2,
    )


# --------------------------------------------------------------------------
# Lane 2: NSMF (Edmonds-Karp)
# --------------------------------------------------------------------------


def edmonds_karp(edges, s, t):
    """Edmonds-Karp max-flow over a capacity dict {u: {v: cap}}."""
    cap = {u: dict(vs) for u, vs in edges.items()}
    for u in list(cap):
        cap.setdefault(u, {})
    for vs in cap.values():
        for v in list(vs):
            vs.setdefault(v, 0.0)
    flow = 0.0
    while True:
        parent = {s: None}
        queue = deque([s])
        while queue and t not in parent:
            u = queue.popleft()
            for v, c in cap.get(u, {}).items():
                if v not in parent and c > 0.0:
                    parent[v] = u
                    queue.append(v)
        if t not in parent:
            return flow
        path = []
        v = t
        while parent[v] is not None:
            u = parent[v]
            path.append((u, v))
            v = u
        bottleneck = min(cap[u][v] for u, v in path)
        for u, v in path:
            cap[u][v] -= bottleneck
            cap.setdefault(v, {}).setdefault(u, 0.0)
            cap[v][u] += bottleneck
        flow += bottleneck


def nsf_max_flow(humans, bots=0):
    """NSMF: verified human nullifier mass flow (c0 = 1.0 each) from S to T.

    Graph: S -> human_i (1.0), human_i -> lease_i (1.0) [lease/counterparty
    edge], lease_i -> T (1.0). Every bot nullifier gets S -> bot_j (0.0),
    so sybil mass can never cross the source cut. Returns the max-flow value.
    """
    if humans <= 0:
        return 0.0
    edges = {}

    def add(u, v, c):
        du = edges.setdefault(u, {})
        du[v] = du.get(v, 0.0) + c
        edges.setdefault(v, {})

    s, t = "S", "T"
    for i in range(humans):
        human = f"human:{i}"
        lease = f"lease:{i}"
        add(s, human, 1.0)
        add(human, lease, 1.0)
        add(lease, t, 1.0)
    for j in range(bots):
        add(s, f"bot:{j}", 0.0)
    return edmonds_karp(edges, s, t)


# --------------------------------------------------------------------------
# Lane 3: RFC 8693
# --------------------------------------------------------------------------


def rfc8693_floor_decay(floors):
    """RFC 8693 depth decay over a floor series; depth = len(floors) - 1."""
    depth = len(floors) - 1
    if depth <= 0 or depth > 3:
        return 0.0
    return round((0.85 ** max(0, depth - 1)) * min(floors), 2)
