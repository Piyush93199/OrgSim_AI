import unittest
from unittest.mock import patch
from types import SimpleNamespace
import company_orchestrator as co
import hierarchy_delegation as hd
import company_agents as ca

class Tests(unittest.TestCase):
    def test_finance_required(self):
        roles = co.required_roles('Review client proposal, delivery capacity and financial feasibility')
        self.assertIn('FINANCIAL_ANALYST', roles)
        self.assertIn('SALES_MANAGER', roles)
        self.assertIn('DELIVERY_MANAGER', roles)

    def test_chain(self):
        self.assertEqual(hd.delegation_chain('FINANCIAL_ANALYST'),
            ['CENTRAL_ORCHESTRATOR','CEO','CFO','FINANCE_MANAGER','FINANCIAL_ANALYST'])

    def test_supervisor_retry_and_status(self):
        class FakeClient:
            def __init__(self, **kwargs): pass
            def chat(self, **kwargs):
                return SimpleNamespace(message=SimpleNamespace(content=''))
        events=[]
        with patch.object(hd, 'Client', FakeClient):
            review = hd.supervisor_review('SALES_MANAGER','Report', 'query', lambda k,**kw:events.append(k), client_factory=FakeClient)
        self.assertEqual(review['status'], 'needs_human_review')
        self.assertIn('supervisor_review_completed', events)

    def test_required_coverage_not_lost(self):
        selected=[]
        def fake_role(role, query, prior='', on_event=None, evidence_cache=None):
            selected.append(role)
            return '### Important Findings\n- Evidence is limited.\n### Risks or Opportunities\n- More data needed.\n### Recommended Actions\n- Verify requirements.'
        with patch.object(co, 'execute_company_role', side_effect=fake_role), \
             patch.object(co, 'supervisor_review', return_value=None), \
             patch.object(co, 'generate_final_response', return_value='Report'), \
             patch.object(co, '_choose', return_value='FINAL'):
            result=co.run_company_workflow('Review sales proposal, project requirements, delivery capacity and financial costs')
        self.assertIn('FINANCIAL_ANALYST', selected)
        self.assertEqual(result['missing_required_roles'], [])

    def test_report_fallback_is_evidence_only(self):
        report=ca._fallback('SALES_MANAGER', {'pipeline':{'clients':[{'id':1}]}}, [])
        self.assertIn('clients (1 records)', report)
        self.assertNotIn('healthy margin', report)

if __name__ == '__main__': unittest.main()
