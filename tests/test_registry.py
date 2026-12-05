import unittest
from config.agent_registry import ROLES, LEGACY_ROUTES, reporting_path, validate_registry, organization_summary

class RegistryTests(unittest.TestCase):
    def test_registry(self):
        self.assertTrue(validate_registry())
        self.assertEqual(organization_summary()['total_roles'], 17)
    def test_reporting(self):
        self.assertEqual(reporting_path('BUSINESS_ANALYST'), ['BUSINESS_ANALYST','DELIVERY_MANAGER','COO','CEO'])
        self.assertEqual(reporting_path('FINANCIAL_ANALYST'), ['FINANCIAL_ANALYST','FINANCE_MANAGER','CFO','CEO'])
    def test_legacy_mapping(self):
        self.assertEqual(set(LEGACY_ROUTES), {'HR','FINANCE','MARKETING','CTO'})
        self.assertTrue(all(key in ROLES for key in LEGACY_ROUTES.values()))
    def test_cycles_detected(self):
        from unittest.mock import patch
        from config.agent_registry import AgentRole
        fake = dict(ROLES)
        fake['CEO'] = AgentRole('CEO','CEO','Executive Leadership','COO','executive',())
        with patch('config.agent_registry.ROLES',fake):
            with self.assertRaises(ValueError):
                reporting_path('COO')

if __name__ == '__main__': unittest.main()
