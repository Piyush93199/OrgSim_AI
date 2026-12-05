import unittest
from unittest.mock import patch
from hierarchy_delegation import delegation_chain, route_task, return_findings, supervisor_review

class Tests(unittest.TestCase):
    def test_chain(self):
        self.assertEqual(delegation_chain('FINANCIAL_ANALYST'),
            ['CENTRAL_ORCHESTRATOR','CEO','CFO','FINANCE_MANAGER','FINANCIAL_ANALYST'])
    def test_handoff_round_trip(self):
        events=[]
        chain=route_task('BUSINESS_ANALYST',lambda t,**k:events.append((t,k)))
        return_findings(chain,lambda t,**k:events.append((t,k)))
        self.assertEqual(len(events),2*(len(chain)-1))
        self.assertEqual(events[0][1]['from_agent'],'CENTRAL_ORCHESTRATOR')
        self.assertEqual(events[-1][1]['to_agent'],'CENTRAL_ORCHESTRATOR')
    def test_review_no_approval(self):
        class Dummy:
            def __init__(self,timeout): pass
            def chat(self,**kwargs):
                class R: pass
                r=R(); r.message=R(); r.message.content='Scope needs confirmation; no authorization given.'
                return r
        result=supervisor_review('BUSINESS_ANALYST','Some report','Query',lambda *a,**k:None,client_factory=Dummy)
        self.assertEqual(result['reviewer'],'DELIVERY_MANAGER')
        self.assertEqual(result['status'],'reviewed')
    def test_registry_coverage(self):
        from config.agent_registry import ROLES
        for role in ROLES:
            self.assertEqual(delegation_chain(role)[-1],role)

if __name__=='__main__': unittest.main()
