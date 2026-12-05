from config.agent_registry import ROLES, reporting_path

def title(role):
    return ROLES[role].title if role in ROLES else str(role).replace('_', ' ').title()

def departments():
    result = {}
    for key, value in ROLES.items():
        result.setdefault(value.department, []).append((key, value))
    return result

def path_text(role):
    try:
        return 'Central Orchestrator -> ' + ' -> '.join(title(x) for x in reversed(reporting_path(role)))
    except (KeyError, ValueError):
        return 'Reporting path unavailable'
