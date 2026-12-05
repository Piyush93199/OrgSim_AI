"""OrgSim 2.0 organizational directory (metadata only; no LLM execution)."""
from dataclasses import dataclass
from typing import Optional

@dataclass(frozen=True)
class AgentRole:
    key: str
    title: str
    department: str
    reports_to: Optional[str]
    level: str
    capabilities: tuple[str, ...]
    executable: bool = False


def role(key, title, department, parent, level, *capabilities, executable=False):
    return AgentRole(key, title, department, parent, level, tuple(capabilities), executable)

ROLES = {
    r.key: r for r in [
        role('CEO','Chief Executive Officer','Executive Leadership',None,'executive','strategy','major_decisions'),
        role('COO','Chief Operating Officer','Executive Leadership','CEO','executive','operations','delivery_oversight'),
        role('CFO','Chief Financial Officer','Executive Leadership','CEO','executive','financial_oversight'),
        role('CTO','Chief Technology Officer','Executive Leadership','CEO','executive','technology_oversight',executable=True),
        role('FINANCE_MANAGER','Finance Manager','Finance & Accounts','CFO','manager','budget_review'),
        role('FINANCIAL_ANALYST','Financial Analyst','Finance & Accounts','FINANCE_MANAGER','specialist','financial_analysis'),
        role('SALES_MANAGER','Sales Manager','Sales & Business Development','COO','manager','product_sales'),
        role('MARKETING_MANAGER','Marketing Manager','Marketing','COO','manager','marketing_oversight',executable=True),
        role('MARKET_RESEARCH','Market Research Agent','Marketing','MARKETING_MANAGER','specialist','market_research'),
        role('HR_MANAGER','HR Manager','Human Resources','COO','manager','workforce_analysis',executable=True),
        role('DELIVERY_MANAGER','Delivery Manager','Operations & Delivery','COO','manager','operational_workload'),
        role('BUSINESS_ANALYST','Business Analyst','Operations & Delivery','DELIVERY_MANAGER','specialist','business_performance'),
        role('INFRASTRUCTURE_MANAGER','Infrastructure Manager','IT Infrastructure','CTO','manager','infrastructure_analysis'),
        role('SECURITY_ANALYST','Security Analyst','IT Security','CTO','specialist','security_analysis'),
        role('COMPLIANCE_MANAGER','Compliance Manager','Legal & Compliance','CEO','manager','compliance_evidence_gaps'),
        role('CUSTOMER_SUCCESS_MANAGER','Customer Success Manager','Customer Success','COO','manager','customer_satisfaction'),
    ]
}

# Existing executable functions are not renamed in Phase 3A.
LEGACY_ROUTES = {'HR':'HR_MANAGER','FINANCE':'FINANCE_MANAGER',
                 'MARKETING':'MARKETING_MANAGER','CTO':'CTO'}
# Finance legacy execution maps to Finance Manager, although no new Finance Manager
# implementation has been created. It is the existing finance_agent function.

def reporting_path(key):
    if key not in ROLES:
        raise KeyError(key)
    path, seen = [], set()
    while key is not None:
        if key in seen:
            raise ValueError('Reporting cycle detected')
        if key not in ROLES:
            raise ValueError('Missing reporting parent: ' + key)
        seen.add(key)
        path.append(key)
        key = ROLES[key].reports_to
    return path


def validate_registry():
    if len(ROLES) != 16:
        raise ValueError('Expected 16 company roles')
    for key, entry in ROLES.items():
        if entry.key != key or reporting_path(key)[-1] != 'CEO':
            raise ValueError('Invalid role or reporting hierarchy: ' + key)
    for legacy, target in LEGACY_ROUTES.items():
        if target not in ROLES:
            raise ValueError('Missing legacy mapping: ' + legacy)
    return True


def organization_summary():
    return {'company_roles': len(ROLES), 'orchestrators': 1,
            'total_roles': len(ROLES)+1,
            'departments': len({r.department for r in ROLES.values() if r.department != 'Executive Leadership'}),
            'legacy_routes': dict(LEGACY_ROUTES)}
