"""Offline verification for all 16 OrgSim roles. Run from project root via unittest discovery."""
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
if not (ROOT / 'company_agents.py').exists():
    ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))

try:
    import ollama
except ImportError:
    stub = types.ModuleType('ollama')
    stub.Client = lambda **kwargs: None
    sys.modules['ollama'] = stub

from config.agent_registry import ROLES, reporting_path, validate_registry
import company_agents as agents
from hierarchy_delegation import delegation_chain, route_task, return_findings, supervisor_review

GOOD_REPORT = (
    '### Important Findings\n- Company evidence was retrieved for analysis.\n'
    '- No new inquiry is established by existing records.\n'
    '### Risks or Opportunities\n- Further evidence is required before a commitment.\n'
    '### Recommended Actions\n- Request verified scope and resource information.\n'
    '- Obtain human review before taking action.'
)

class FakeClient:
    calls = []
    def __init__(self, **kwargs):
        pass
    def chat(self, **kwargs):
        self.calls.append(kwargs)
        return types.SimpleNamespace(message=types.SimpleNamespace(content=GOOD_REPORT))

class EmptyClient(FakeClient):
    def chat(self, **kwargs):
        return types.SimpleNamespace(message=types.SimpleNamespace(content=''))

class AllRolesTests(unittest.TestCase):
    def setUp(self):
        fake = {}
        for key, original in agents.TOOLS.items():
            def fn():
                return {"status": "success", "currency": "unspecified", "records": [{"value": 1}]}
            fn.__name__ = original.__name__
            fake[key] = fn
        patcher = patch.object(agents, "TOOLS", fake)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_registry_exactly_16(self):
        self.assertEqual(len(ROLES), 16)
        self.assertTrue(validate_registry())
        self.assertEqual(set(agents.ROLE_TOOLS), set(ROLES))

    def test_all_roles_have_valid_hierarchy(self):
        for role in ROLES:
            with self.subTest(role=role):
                path = reporting_path(role)
                self.assertEqual(path[0], role)
                self.assertEqual(path[-1], 'CEO')
                self.assertEqual(len(path), len(set(path)))
                self.assertEqual(delegation_chain(role)[-1], role)

    def test_each_role_executes_with_allowed_tools(self):
        for role in ROLES:
            with self.subTest(role=role):
                events = []
                with patch.object(agents, 'Client', FakeClient):
                    report = agents.execute_company_role(role, 'Assess the company', on_event=events.append)
                self.assertIn('### Important Findings', report)
                self.assertIn('### Recommended Actions', report)
                completed = [e for e in events if e['type'] == 'agent_completed']
                self.assertEqual(len(completed), 1)
                self.assertFalse(completed[0]['fallback'])
                self.assertEqual(len(completed[0]['tools']), len(agents.ROLE_TOOLS[role]))
                self.assertTrue(all(e['type'] != 'tool_failed' for e in events))

    def test_each_role_handles_empty_model_response(self):
        for role in ROLES:
            with self.subTest(role=role):
                events = []
                with patch.object(agents, 'Client', EmptyClient):
                    report = agents.execute_company_role(role, 'Assess the company', on_event=events.append)
                self.assertIn('### Important Findings', report)
                self.assertIn('validated model interpretation was unavailable', report)
                self.assertTrue([e for e in events if e['type'] == 'agent_completed'][0]['fallback'])

    def test_all_roles_route_and_report(self):
        for role in ROLES:
            with self.subTest(role=role):
                events = []
                chain = route_task(role, lambda t, **kw: events.append((t, kw)))
                return_findings(chain, lambda t, **kw: events.append((t, kw)))
                self.assertEqual(len([x for x in events if x[0] == 'delegation']), len(chain)-1)
                self.assertEqual(len([x for x in events if x[0] == 'report_up']), len(chain)-1)

    def test_supervisor_reviews_for_all_subordinates(self):
        for role in ROLES:
            if role == 'CEO':
                continue
            with self.subTest(role=role):
                events = []
                record = supervisor_review(role, GOOD_REPORT, 'Assess', lambda t, **kw: events.append((t, kw)), client_factory=FakeClient)
                self.assertEqual(record['reviewer'], ROLES[role].reports_to)
                self.assertEqual(record['status'], 'reviewed')
                self.assertTrue(any(e[0] == 'supervisor_review_completed' for e in events))

    def test_cross_agent_cache(self):
        shared = {}
        events1, events2 = [], []
        with patch.object(agents, 'Client', FakeClient):
            agents.execute_company_role('BUSINESS_ANALYST', 'Assess', on_event=events1.append, evidence_cache=shared)
            agents.execute_company_role('SALES_MANAGER', 'Assess', on_event=events2.append, evidence_cache=shared)
        self.assertTrue(any(e['type'] == 'tool_cached' for e in events2))

if __name__ == '__main__':
    unittest.main(verbosity=2)
