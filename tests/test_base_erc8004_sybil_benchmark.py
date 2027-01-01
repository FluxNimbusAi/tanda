#!/usr/bin/env python3
"""Tests for Base 8453 ERC-8004 Sybil Benchmark."""

import ast
import json
import subprocess
import sys
import unittest


class TestBaseERC8004SybilBenchmark(unittest.TestCase):
    """Test suite for the benchmark."""
    
    def test_determinism(self):
        """Two calls with seed=20270118 produce identical JSON/dict."""
        # Run benchmark twice
        result1 = subprocess.run(
            ["python", "-B", "benchmarks/base_erc8004_sybil_benchmark/run_benchmark.py"],
            capture_output=True,
            text=True
        )
        result2 = subprocess.run(
            ["python", "-B", "benchmarks/base_erc8004_sybil_benchmark/run_benchmark.py"],
            capture_output=True,
            text=True
        )
        
        self.assertEqual(result1.returncode, 0)
        self.assertEqual(result2.returncode, 0)
        self.assertEqual(result1.stdout, result2.stdout)
        
        # Parse and verify JSON structure
        data1 = json.loads(result1.stdout)
        data2 = json.loads(result2.stdout)
        self.assertEqual(data1, data2)
    
    def test_exact_seed_and_trials(self):
        """Verify seed=20270118 and total trials==4500 (1500 each regime)."""
        result = subprocess.run(
            ["python", "-B", "benchmarks/base_erc8004_sybil_benchmark/run_benchmark.py"],
            capture_output=True,
            text=True
        )
        
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        
        self.assertEqual(data["seed"], 20270118)
        self.assertEqual(data["trials"], 4500)
        self.assertEqual(data["regimes"]["wash_ring"], 1500)
        self.assertEqual(data["regimes"]["collusive_triad"], 1500)
        self.assertEqual(data["regimes"]["honest_independent"], 1500)
    
    def test_wash_ring_block_rate(self):
        """Verify 100 pct wash-ring block rate (1.0)."""
        result = subprocess.run(
            ["python", "-B", "benchmarks/base_erc8004_sybil_benchmark/run_benchmark.py"],
            capture_output=True,
            text=True
        )
        
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        
        self.assertAlmostEqual(data["tandahbs_wash_block_rate"], 1.0, places=6)
    
    def test_collusive_triad_block_rate(self):
        """Verify 100 pct collusive-triad block rate (1.0)."""
        result = subprocess.run(
            ["python", "-B", "benchmarks/base_erc8004_sybil_benchmark/run_benchmark.py"],
            capture_output=True,
            text=True
        )
        
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        
        self.assertAlmostEqual(data["tandahbs_triad_block_rate"], 1.0, places=6)
    
    def test_honest_false_positive_rate(self):
        """Verify 0.0 honest false positive rate (1500/1500 honest allowed)."""
        result = subprocess.run(
            ["python", "-B", "benchmarks/base_erc8004_sybil_benchmark/run_benchmark.py"],
            capture_output=True,
            text=True
        )
        
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        
        self.assertAlmostEqual(data["tandahbs_honest_false_positive_rate"], 0.0, places=6)
        self.assertEqual(data["total_honest_allowed"], 1500)
    
    def test_viete_3x3_gram_sanity(self):
        """Verify Viete 3x3 Gram lambda_min calculations."""
        # Import the function from the benchmark script
        sys.path.insert(0, "benchmarks/base_erc8004_sybil_benchmark")
        from run_benchmark import gram_lambda_min_3x3
        
        # Test r12=r13=r23=0.80 -> lambda_min ~ 0.20
        self.assertAlmostEqual(gram_lambda_min_3x3(0.80, 0.80, 0.80), 0.20, places=6)
        
        # Test r12=r13=r23=0.85 -> lambda_min ~ 0.15
        self.assertAlmostEqual(gram_lambda_min_3x3(0.85, 0.85, 0.85), 0.15, places=6)
        
        # Test r12=r13=r23=0.0 -> lambda_min = 1.0
        self.assertAlmostEqual(gram_lambda_min_3x3(0.0, 0.0, 0.0), 1.0, places=6)
    
    def test_zero_third_party_imports(self):
        """AST check proving zero third-party imports in run_benchmark.py."""
        with open("benchmarks/base_erc8004_sybil_benchmark/run_benchmark.py", "r") as f:
            source = f.read()
        
        tree = ast.parse(source)
        
        # Collect all imported module roots
        imported_roots = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported_roots.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imported_roots.add(node.module.split(".")[0])
        
        # Check that all imports are from stdlib
        for root in imported_roots:
            self.assertIn(root, sys.stdlib_module_names, f"Non-stdlib import found: {root}")


if __name__ == "__main__":
    unittest.main()
