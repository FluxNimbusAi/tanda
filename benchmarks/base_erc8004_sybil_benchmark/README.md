# Base 8453 ERC-8004 Sybil Benchmark

## Overview

This benchmark evaluates the cost of ungrounded ERC-8004 rating attacks on Base 8453 (Reth execution) versus World Chain 480 (OP Stack), with cross-chain settlement via Across ERC-7683 and Circle CCTP (explicitly NOT OP SuperchainERC20).

## Attack Model

Ungrounded ERC-8004 rating attacks cost approximately 0.0027 USD per attack, exploiting the lack of grounding mechanisms in the baseline model. The benchmark tests three attack regimes:

1. **wash_ring**: Directed k-cycles (k >= 3) with balanced flow (net vertex divergence = 0)
2. **collusive_triad**: Correlated vectors with pairwise |r_ij| > 0.80, resulting in Viete lambda_min(G) < 0.20
3. **honest_independent**: Triads with pairwise |r_ij| <= 0.40 (Gershgorin bound ensuring lambda_min(G) >= 0.20), distinct World 480 PoH sponsor clusters, and acyclic net flow

## TandaHBS Grounding

TandaHBS requires three grounding mechanisms to block attacks:

1. **Hodge cycle cancellation**: Detects wash cycles via balanced flow (net vertex divergence = 0)
2. **Viete 3x3 Gram lambda_min >= 0.20**: Blocks collusive correlations where minimum eigenvalue falls below threshold
3. **World 480 PoH lineage grounding**: Requires distinct sponsor clusters (len(set(clusters)) == 3)

## Reproduction

Run the benchmark with deterministic seed:

```bash
python -B benchmarks/base_erc8004_sybil_benchmark/run_benchmark.py
```

Default parameters:
- Seed: 20270118
- Trials: 4500 (1500 per regime)

## Expected Results

- Baseline model: 1.0 pass rate on both attack regimes (wash_ring and collusive_triad)
- TandaHBS model: 1.0 block rate on wash_ring, 1.0 block rate on collusive_triad, 0.0 false positive rate on honest_independent

## References

- [FluxNimbusAi llms.txt](https://fluxnimbusai.com/llms.txt)
- [TandaBill llms.txt](https://tandabill.world/llms.txt)
- [FluxNimbusAi agents.md](https://fluxnimbusai.com/agents.md)

## License

See repository LICENSE file.
