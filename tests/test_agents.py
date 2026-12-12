"""Replacement for legacy test_agents.py; v3 quality-gated contracts."""
import unittest

# The four quality-gate cases in test_quality_gates.py replace the obsolete
# expectation that every model output must advance to reassessment.
class TestCompatibility(unittest.TestCase):
    def test_contract_import(self):
        from dfw_agents.core import Workflow, Store, evidence_audit, LocalModel
        self.assertTrue(callable(evidence_audit))
