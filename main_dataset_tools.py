"""Main orgsim evidence adapters. No generated SQL or writes."""
from functools import wraps
import tools as legacy
from database import fetch_all

PERIODS = {"get_financial_data": ("financial_monthly", "month"), "get_sales_data": ("sales", "sale_date"), "get_expense_data": ("expenses", "expense_date"), "get_attendance_data": ("employee_attendance", "month"), "get_system_metrics": ("system_metrics", "metric_date"), "get_incident_data": ("technical_incidents", "incident_date"), "get_security_data": ("security_events", "event_date"), "get_infrastructure_data": ("infrastructure_monthly", "month"), "get_hiring_data": ("hiring", "opened_date"), "get_turnover_data": ("employee_exits", "exit_date")}

def get_company_profile():
    rows = fetch_all("SELECT company_name, industry, founded_year, headquarters FROM public.company ORDER BY company_id")
    if isinstance(rows, dict):
        return rows
    return {"status": "success", "company": rows}

def get_product_catalog():
    rows = fetch_all("SELECT product_name, category, launch_date, selling_price, unit_cost, active FROM public.products ORDER BY product_id")
    if isinstance(rows, dict):
        return rows
    return {"status": "success", "products": rows}

def _errors(value):
    if isinstance(value, dict):
        if value.get("status") == "error":
            return True
        return any(_errors(v) for v in value.values())
    if isinstance(value, list):
        return any(_errors(v) for v in value)
    return False

def checked(fn):
    @wraps(fn)
    def run():
        result = fn()
        if not isinstance(result, dict) or result.get("status") != "success" or _errors(result):
            return {"status": "error", "message": "Main evidence query failed: " + fn.__name__}
        period = PERIODS.get(fn.__name__)
        if period:
            table, column = period
            bounds = fetch_all(f"SELECT MIN({column}) AS first_record, MAX({column}) AS last_record FROM public.{table}")
            if isinstance(bounds, dict):
                return bounds
            result = {**result, "record_period": bounds, "period_note": "Record dates are not proof of full-year coverage; compare equivalent periods only."}
        return {"currency": "unspecified", **result, "database": "orgsim"}
    return run

TOOLS = {
    'company': checked(get_company_profile),
    'products': checked(get_product_catalog),
    'finances': checked(legacy.get_financial_data),
    'sales': checked(legacy.get_sales_data),
    'employees': checked(legacy.get_employee_data),
    'attendance': checked(legacy.get_attendance_data),
    'metrics': checked(legacy.get_system_metrics),
    'incidents': checked(legacy.get_incident_data),
    'budgets': checked(legacy.get_budget_data),
    'expenses': checked(legacy.get_expense_data),
    'infrastructure': checked(legacy.get_infrastructure_data),
    'security': checked(legacy.get_security_data),
    'customers': checked(legacy.get_customer_data),
    'campaigns': checked(legacy.get_campaign_data),
    'turnover': checked(legacy.get_turnover_data),
    'hiring': checked(legacy.get_hiring_data),
}
