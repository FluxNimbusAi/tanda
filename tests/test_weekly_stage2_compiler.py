"""Tests for weekly Stage 2 SMT compiler (CARD-R16-TANDA-1)."""
import unittest
import re
import json
import tempfile
import subprocess
import sys
from pathlib import Path

# Import the module under test
sys.path.insert(0, str(Path(__file__).parent.parent / 'scripts'))
import poc_smt_epoch as smt


class TestWeeklyStage2Compiler(unittest.TestCase):
    """Test suite for compile_weekly_stage2_rollup and CLI integration."""

    def setUp(self):
        """Set up common test fixtures."""
        self.vault_address = "0x" + "1" * 40
        self.chain_id = 480
        self.epoch_id = 1
        
        # Starter-only external contributor (KZN-START-001)
        self.starter_candidate = {
            'claim_commitment': 'a' * 64,
            'claimer_signer': None,
            'challenge_id': 'KZN-START-001',
            'is_constructive_starter': True,
            'p1_wei': 1000000000000000000,  # 1 ETH
            'p2_wei': 0,
            'p3_wei': 0,
            'ascent_mask': 0,
            'flags': 0,
            'leaf_origin': smt.LEAF_ORIGIN_COMMUNITY,
        }
        
        # Zero-pinned subject (bare 20B)
        zp_addr = sorted(smt.SIX_ZERO_PINNED_ADDRESSES)[0]
        self.zero_pinned_bare = {
            'claim_commitment': 'b' * 64,
            'claimer_signer': zp_addr,
            'challenge_id': 'KZN-ZP-001',
            'is_constructive_starter': False,
            'p1_wei': 0,
            'p2_wei': 0,
            'p3_wei': 0,
            'ascent_mask': 0,
            'flags': 0,
            'leaf_origin': smt.LEAF_ORIGIN_COMMUNITY,
        }
        
        # Zero-pinned subject (32B padded)
        self.zero_pinned_padded = {
            'claim_commitment': 'c' * 64,
            'claimer_signer': '0x' + ('00' * 12) + zp_addr[2:],
            'challenge_id': 'KZN-ZP-002',
            'is_constructive_starter': False,
            'p1_wei': 0,
            'p2_wei': 0,
            'p3_wei': 0,
            'ascent_mask': 0,
            'flags': 0,
            'leaf_origin': smt.LEAF_ORIGIN_COMMUNITY,
        }

    def test_starter_only_advances_community_count(self):
        """Test (i): Starter-only external contributor advances verified_community_count from 0 to 1."""
        payload = {
            'epoch_id': self.epoch_id,
            'vault_address': self.vault_address,
            'chain_id': self.chain_id,
            'active_nullifiers': 5000,
            'pool1_budget_wei': None,  # Omit budget, use formula
            'candidates': [self.starter_candidate],
        }
        
        result = smt.compile_weekly_stage2_rollup(payload)
        
        # Verify community count advanced to 1
        community_leaves = [leaf for leaf in result['leaves'] if leaf.get('leaf_origin') == smt.LEAF_ORIGIN_COMMUNITY]
        self.assertEqual(len(community_leaves), 1)
        
        # Verify leaf_97b_hex format
        leaf = community_leaves[0]
        self.assertIn('leaf_97b_hex', leaf)
        self.assertEqual(len(leaf['leaf_97b_hex']), 194)
        self.assertTrue(leaf['leaf_97b_hex'].startswith('00'))
        
        # Verify keccak256 matches leaf_hash
        leaf_bytes = bytes.fromhex(leaf['leaf_97b_hex'])
        computed_hash = smt.keccak256(leaf_bytes).hex()
        expected_hash = leaf['leaf_hash'][2:].lower() if leaf['leaf_hash'].startswith('0x') else leaf['leaf_hash'].lower()
        self.assertEqual(computed_hash, expected_hash)
        
        # Verify community count
        self.assertEqual(result['verified_community_count'], 1)
        
        # Verify RFC6962 inclusion proof with 4 args
        proof = result['proofs'][0]
        self.assertTrue(smt.verify_rfc6962_inclusion_proof(
            leaf['leaf_hash'],
            proof['claim_commitment'],
            proof['non_empty_bitmap'],
            result['smt']['epoch_root']
        ))
        
        # Test tampered root returns False
        self.assertFalse(smt.verify_rfc6962_inclusion_proof(
            leaf['leaf_hash'],
            proof['claim_commitment'],
            proof['non_empty_bitmap'],
            '0x' + 'f' * 64
        ))
        
        # Test tampered sibling returns False
        tampered_siblings = [{'level': 0, 'hash': '0x' + 'f' * 64}]
        self.assertFalse(smt.verify_rfc6962_inclusion_proof(
            leaf['leaf_hash'],
            proof['claim_commitment'],
            tampered_siblings,
            result['smt']['epoch_root']
        ))

    def test_starter_p1_exceeds_20_percent_budget(self):
        """Test (ii): Starter p1_wei vs 20% budget boundary."""
        # 20pct boundary: p1_wei = 1 ETH, budget = 5 ETH -> succeeds
        payload_20pct = {
            'epoch_id': self.epoch_id,
            'vault_address': self.vault_address,
            'chain_id': self.chain_id,
            'active_nullifiers': 5000,
            'pool1_budget_wei': 5 * 10**18,
            'candidates': [self.starter_candidate],
        }
        result = smt.compile_weekly_stage2_rollup(payload_20pct)
        self.assertIsNotNone(result)
        
        # 100pct: p1_wei = 1 ETH, budget = 1 ETH -> raises ValueError
        starter_100pct = self.starter_candidate.copy()
        starter_100pct['p1_wei'] = 1 * 10**18
        payload_100pct = {
            'epoch_id': self.epoch_id,
            'vault_address': self.vault_address,
            'chain_id': self.chain_id,
            'active_nullifiers': 5000,
            'pool1_budget_wei': 1 * 10**18,
            'candidates': [starter_100pct],
        }
        with self.assertRaises(ValueError):
            smt.compile_weekly_stage2_rollup(payload_100pct)
        
        # 30pct: p1_wei = 3 ETH, budget = 10 ETH -> raises ValueError
        starter_30pct = self.starter_candidate.copy()
        starter_30pct['p1_wei'] = 3 * 10**18
        payload_30pct = {
            'epoch_id': self.epoch_id,
            'vault_address': self.vault_address,
            'chain_id': self.chain_id,
            'active_nullifiers': 5000,
            'pool1_budget_wei': 10 * 10**18,
            'candidates': [starter_30pct],
        }
        with self.assertRaises(ValueError):
            smt.compile_weekly_stage2_rollup(payload_30pct)

    def test_zero_pinned_auto_demote(self):
        """Test (iii): Both 20B bare and 32B padded zero-pinned subjects auto-demote to internal_swarm_dogfood."""
        # Test bare 20B zero-pinned
        payload_bare = {
            'epoch_id': self.epoch_id,
            'vault_address': self.vault_address,
            'chain_id': self.chain_id,
            'active_nullifiers': 1000,
            'pool1_budget_wei': 5000000000000000000,
            'candidates': [self.zero_pinned_bare],
        }
        
        result_bare = smt.compile_weekly_stage2_rollup(payload_bare)
        
        # Verify auto-demote to dogfood
        leaf = result_bare['leaves'][0]
        self.assertEqual(leaf['leaf_origin'], smt.LEAF_ORIGIN_DOGFOOD)
        self.assertEqual(leaf['p1_wei'], 0)
        self.assertEqual(leaf['p2_wei'], 0)
        self.assertEqual(leaf['p3_wei'], 0)
        self.assertTrue(leaf['flags'] & smt.FLAG_INTERNAL_SWARM_DOGFOOD)
        
        # Verify counts
        community_count = sum(1 for l in result_bare['leaves'] if l.get('leaf_origin') == smt.LEAF_ORIGIN_COMMUNITY)
        dogfood_count = sum(1 for l in result_bare['leaves'] if l.get('leaf_origin') == smt.LEAF_ORIGIN_DOGFOOD)
        self.assertEqual(community_count, 0)
        self.assertEqual(dogfood_count, 1)
        self.assertEqual(result_bare['verified_community_count'], 0)
        self.assertEqual(result_bare['internal_dogfood_count'], 1)
        
        # Test padded 32B zero-pinned
        payload_padded = {
            'epoch_id': self.epoch_id,
            'vault_address': self.vault_address,
            'chain_id': self.chain_id,
            'active_nullifiers': 1000,
            'pool1_budget_wei': 5000000000000000000,
            'candidates': [self.zero_pinned_padded],
        }
        
        result_padded = smt.compile_weekly_stage2_rollup(payload_padded)
        
        # Verify auto-demote
        leaf = result_padded['leaves'][0]
        self.assertEqual(leaf['leaf_origin'], smt.LEAF_ORIGIN_DOGFOOD)
        self.assertEqual(leaf['p1_wei'], 0)
        self.assertTrue(leaf['flags'] & smt.FLAG_INTERNAL_SWARM_DOGFOOD)
        
        # Test that nonzero wei raises ValueError
        zero_pinned_with_wei = self.zero_pinned_bare.copy()
        zero_pinned_with_wei['p1_wei'] = 100000000000000000
        
        payload_with_wei = {
            'epoch_id': self.epoch_id,
            'vault_address': self.vault_address,
            'chain_id': self.chain_id,
            'active_nullifiers': 1000,
            'pool1_budget_wei': 5000000000000000000,
            'candidates': [zero_pinned_with_wei],
        }
        
        with self.assertRaises(ValueError) as ctx:
            smt.compile_weekly_stage2_rollup(payload_with_wei)
        
        self.assertIn('zero-pinned or dogfood candidate must have zero wei', str(ctx.exception))

    def test_cli_round_trip(self):
        """Test (iv): CLI --compile-weekly-candidates and --weekly-out round-trip."""
        # Create a temporary payload file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            payload = {
                'epoch_id': self.epoch_id,
                'vault_address': self.vault_address,
                'chain_id': self.chain_id,
                'active_nullifiers': 2000,
                'pool1_budget_wei': None,
                'candidates': [self.starter_candidate],
            }
            json.dump(payload, f)
            payload_path = f.name
        
        # Create output path
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            output_path = f.name
        
        try:
            # Run CLI command
            cmd = [
                sys.executable, '-B',
                str(Path(__file__).parent.parent / 'scripts' / 'poc_smt_epoch.py'),
                '--compile-weekly-candidates', payload_path,
                '--weekly-out', output_path,
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            # Verify success
            self.assertEqual(result.returncode, 0, f"CLI failed: {result.stderr}")
            self.assertIn('SUCCESS', result.stdout)
            
            # Verify output file exists and is valid JSON
            self.assertTrue(Path(output_path).exists())
            
            with open(output_path, 'r', encoding='utf-8') as f:
                content = f.read()
                self.assertTrue(content.endswith('\n'))  # LF newline
                self.assertNotIn('\r', content)
                parsed = json.loads(content)
                
                # Verify structure
                self.assertIn('epoch_id', parsed)
                self.assertIn('leaves', parsed)
                self.assertEqual(parsed['epoch_id'], self.epoch_id)
                self.assertEqual(parsed['verified_community_count'], 1)
                
        finally:
            # Cleanup
            Path(payload_path).unlink(missing_ok=True)
            Path(output_path).unlink(missing_ok=True)


class TestZeroDependencyGate(unittest.TestCase):
    """Test that scripts/poc_smt_epoch.py only imports from allowed modules."""

    def test_no_forbidden_imports(self):
        """Verify no os, sys, math, pathlib, or decimal imports in poc_smt_epoch.py."""
        script_path = Path(__file__).parent.parent / 'scripts' / 'poc_smt_epoch.py'
        content = script_path.read_text(encoding='utf-8')
        
        # Check for forbidden imports
        forbidden_patterns = [
            r'^import os\b',
            r'^import sys\b',
            r'^import math\b',
            r'^import pathlib\b',
            r'^import decimal\b',
            r'^from os\b',
            r'^from sys\b',
            r'^from math\b',
            r'^from pathlib\b',
            r'^from decimal\b',
        ]
        
        for pattern in forbidden_patterns:
            matches = re.findall(pattern, content, re.MULTILINE)
            self.assertEqual(len(matches), 0, f"Forbidden import found: {pattern}")


if __name__ == '__main__':
    unittest.main()
