# ==========================================================
# ORGSIM AI - DATABASE-BACKED DEPARTMENT TOOLS
# ==========================================================

from database import fetch_all, fetch_one

# Currency is not documented in the synthetic dataset. Do not assume INR/USD.
MONETARY_CURRENCY = "unspecified"


# ==========================================================
# SMALL HELPERS
#
# FUNCTIONALITY: TOOL EXECUTION LOGGING & DATABASE ERROR DETECTION
# Provides common helpers for tracing tool calls/results and identifying database failures.
# ==========================================================

def tool_start(tool_name):
    print("\n[TOOL CALLED]")
    print(tool_name)


def tool_end(result):
    print("[TOOL RESULT]")
    print(result)
    return result


def db_error(result):
    return (
        isinstance(result, dict)
        and result.get("status") == "error"
    )


# ==========================================================
# HR TOOLS
#
# FUNCTIONALITY: HR ORGANIZATIONAL DATA ACCESS
# Provides evidence-grounded workforce, turnover, attendance, and hiring data to the HR Agent.
# ==========================================================

# FUNCTIONALITY: WORKFORCE PROFILE ANALYSIS
# Retrieves workforce size, department distribution, performance, satisfaction, hiring history, and tenure.
def get_employee_data() -> dict:
    """
    Retrieve current workforce information,
    department distribution and employee profile data.
    """

    tool_start("get_employee_data")

    summary = fetch_one(
        """
        SELECT
            COUNT(*) AS total_employee_records,
            COUNT(*) FILTER (
                WHERE employment_status = 'ACTIVE'
            ) AS active_employees,
            COUNT(*) FILTER (
                WHERE employment_status = 'EXITED'
            ) AS exited_employees,
            ROUND(AVG(monthly_salary), 2)
                AS average_monthly_salary,
            ROUND(AVG(performance_rating), 2)
                AS average_performance_rating,
            ROUND(AVG(satisfaction_score), 2)
                AS average_satisfaction_score
        FROM employees;
        """
    )

    if db_error(summary):
        return summary

    departments = fetch_all(
        """
        SELECT
            department,
            COUNT(*) AS active_employees,
            ROUND(AVG(monthly_salary), 2)
                AS average_monthly_salary,
            ROUND(AVG(performance_rating), 2)
                AS average_performance_rating,
            ROUND(AVG(satisfaction_score), 2)
                AS average_satisfaction_score
        FROM employees
        WHERE employment_status = 'ACTIVE'
        GROUP BY department
        ORDER BY active_employees DESC;
        """
    )

    hiring_by_year = fetch_all(
        """
        SELECT
            EXTRACT(YEAR FROM hire_date)::INTEGER AS year,
            COUNT(*) AS employees_hired
        FROM employees
        WHERE hire_date >= DATE '2024-01-01'
        GROUP BY EXTRACT(YEAR FROM hire_date)
        ORDER BY year;
        """
    )

    tenure = fetch_one(
        """
        SELECT
            ROUND(
                AVG(
                    (
                        COALESCE(exit_date, CURRENT_DATE)
                        - hire_date
                    )::NUMERIC / 365.25
                ),
                2
            ) AS average_tenure_years
        FROM employees;
        """
    )

    result = {
        "status": "success",
        "summary": summary,
        "department_distribution": departments,
        "hiring_by_year": hiring_by_year,
        "tenure": tenure
    }

    result["currency"] = MONETARY_CURRENCY
    return tool_end(result)


# FUNCTIONALITY: EMPLOYEE TURNOVER ANALYSIS
# Retrieves exits, voluntary/involuntary turnover, department trends, exit reasons, and monthly/yearly patterns.
def get_turnover_data() -> dict:
    """
    Retrieve employee exits, trends, departments
    and exit reasons.
    """

    tool_start("get_turnover_data")

    summary = fetch_one(
        """
        SELECT
            (SELECT COUNT(*) FROM employees)
                AS total_employee_records,

            (SELECT COUNT(*)
             FROM employees
             WHERE employment_status = 'ACTIVE')
                AS active_employees,

            (SELECT COUNT(*) FROM employee_exits)
                AS total_exits,

            (SELECT COUNT(*)
             FROM employee_exits
             WHERE exit_type = 'VOLUNTARY')
                AS voluntary_exits,

            (SELECT COUNT(*)
             FROM employee_exits
             WHERE exit_type = 'INVOLUNTARY')
                AS involuntary_exits;
        """
    )

    if db_error(summary):
        return summary

    yearly_trend = fetch_all(
        """
        SELECT
            EXTRACT(YEAR FROM exit_date)::INTEGER AS year,
            COUNT(*) AS employee_exits
        FROM employee_exits
        WHERE exit_date >= DATE '2024-01-01'
        GROUP BY EXTRACT(YEAR FROM exit_date)
        ORDER BY year;
        """
    )

    department_trend = fetch_all(
        """
        SELECT
            e.department,
            COUNT(*) AS employee_exits
        FROM employee_exits ee
        JOIN employees e
            ON e.employee_id = ee.employee_id
        WHERE ee.exit_date >= DATE '2024-01-01'
        GROUP BY e.department
        ORDER BY employee_exits DESC;
        """
    )

    exit_reasons = fetch_all(
        """
        SELECT
            reason,
            COUNT(*) AS occurrences
        FROM employee_exits
        WHERE exit_date >= DATE '2024-01-01'
        GROUP BY reason
        ORDER BY occurrences DESC;
        """
    )

    monthly_trend = fetch_all(
        """
        SELECT
            DATE_TRUNC(
                'month',
                exit_date
            )::DATE AS month,
            COUNT(*) AS employee_exits
        FROM employee_exits
        WHERE exit_date >= DATE '2024-01-01'
        GROUP BY DATE_TRUNC('month', exit_date)
        ORDER BY month;
        """
    )

    result = {
        "status": "success",
        "summary": summary,
        "yearly_exit_trend": yearly_trend,
        "department_exit_trend": department_trend,
        "exit_reasons": exit_reasons,
        "monthly_exit_trend": monthly_trend
    }

    return tool_end(result)


# FUNCTIONALITY: ATTENDANCE & WORKLOAD ANALYSIS
# Retrieves attendance, absence, leave, overtime, department workload, and recent trends.
def get_attendance_data() -> dict:
    """
    Retrieve attendance, absence, leave and overtime trends.
    """

    tool_start("get_attendance_data")

    overall = fetch_one(
        """
        SELECT
            COUNT(*) AS attendance_records,

            ROUND(
                AVG(
                    present_days::NUMERIC
                    / NULLIF(working_days, 0)
                    * 100
                ),
                2
            ) AS average_attendance_percentage,

            ROUND(AVG(absent_days), 2)
                AS average_absent_days,

            ROUND(AVG(leave_days), 2)
                AS average_leave_days,

            ROUND(AVG(overtime_hours), 2)
                AS average_overtime_hours
        FROM employee_attendance;
        """
    )

    if db_error(overall):
        return overall

    yearly = fetch_all(
        """
        SELECT
            EXTRACT(YEAR FROM month)::INTEGER AS year,

            ROUND(
                AVG(
                    present_days::NUMERIC
                    / NULLIF(working_days, 0)
                    * 100
                ),
                2
            ) AS attendance_percentage,

            ROUND(AVG(absent_days), 2)
                AS average_absent_days,

            ROUND(AVG(overtime_hours), 2)
                AS average_overtime_hours

        FROM employee_attendance

        GROUP BY EXTRACT(YEAR FROM month)

        ORDER BY year;
        """
    )

    departments = fetch_all(
        """
        SELECT
            e.department,

            ROUND(
                AVG(
                    a.present_days::NUMERIC
                    / NULLIF(a.working_days, 0)
                    * 100
                ),
                2
            ) AS attendance_percentage,

            ROUND(AVG(a.absent_days), 2)
                AS average_absent_days,

            ROUND(AVG(a.overtime_hours), 2)
                AS average_overtime_hours

        FROM employee_attendance a

        JOIN employees e
            ON e.employee_id = a.employee_id

        GROUP BY e.department

        ORDER BY average_overtime_hours DESC;
        """
    )

    recent = fetch_all(
        """
        SELECT
            month,

            ROUND(
                AVG(
                    present_days::NUMERIC
                    / NULLIF(working_days, 0)
                    * 100
                ),
                2
            ) AS attendance_percentage,

            ROUND(AVG(absent_days), 2)
                AS average_absent_days,

            ROUND(AVG(overtime_hours), 2)
                AS average_overtime_hours

        FROM employee_attendance

        GROUP BY month

        ORDER BY month DESC

        LIMIT 12;
        """
    )

    if isinstance(recent, list):
        recent.reverse()

    result = {
        "status": "success",
        "overall": overall,
        "yearly_trend": yearly,
        "department_trend": departments,
        "recent_12_months": recent,
        "overtime_period": "monthly employee attendance record; not hours per week"
    }

    return tool_end(result)


# FUNCTIONALITY: RECRUITMENT & HIRING ANALYSIS
# Retrieves hiring volume, candidates, offers, acceptance, departments, and time-to-hire.
def get_hiring_data() -> dict:
    """
    Retrieve recruitment and hiring performance.
    """

    tool_start("get_hiring_data")

    summary = fetch_one(
        """
        SELECT
            COUNT(*) AS total_hiring_records,

            COUNT(*) FILTER (
                WHERE status = 'FILLED'
            ) AS filled_positions,

            ROUND(
                AVG(
                    closed_date - opened_date
                ) FILTER (
                    WHERE closed_date IS NOT NULL
                ),
                2
            ) AS average_time_to_hire_days,

            SUM(candidates_applied)
                AS total_candidates,

            SUM(candidates_interviewed)
                AS total_interviews,

            SUM(offers_made)
                AS total_offers,

            SUM(offers_accepted)
                AS accepted_offers

        FROM hiring;
        """
    )

    if db_error(summary):
        return summary

    yearly = fetch_all(
        """
        SELECT
            EXTRACT(YEAR FROM opened_date)::INTEGER AS year,
            COUNT(*) AS positions,
            SUM(candidates_applied) AS candidates,
            SUM(offers_made) AS offers,
            SUM(offers_accepted) AS accepted_offers,
            ROUND(
                AVG(closed_date - opened_date),
                2
            ) AS average_time_to_hire_days
        FROM hiring
        WHERE opened_date >= DATE '2024-01-01'
        GROUP BY EXTRACT(YEAR FROM opened_date)
        ORDER BY year;
        """
    )

    departments = fetch_all(
        """
        SELECT
            department,
            COUNT(*) AS positions,
            SUM(candidates_applied) AS candidates,
            SUM(offers_accepted) AS hires
        FROM hiring
        GROUP BY department
        ORDER BY positions DESC;
        """
    )

    result = {
        "status": "success",
        "summary": summary,
        "yearly_hiring": yearly,
        "department_hiring": departments
    }

    return tool_end(result)


# ==========================================================
# FINANCE TOOLS
#
# FUNCTIONALITY: FINANCE ORGANIZATIONAL DATA ACCESS
# Provides revenue, profitability, budget, and expense evidence to the Finance Agent.
# ==========================================================

# FUNCTIONALITY: FINANCIAL PERFORMANCE ANALYSIS
# Retrieves revenue, COGS, operating expenses, profit, margins, and historical financial trends.
def get_financial_data() -> dict:
    """
    Retrieve revenue, COGS, operating expenses,
    gross profit and operating result.
    """

    tool_start("get_financial_data")

    overall = fetch_one(
        """
        SELECT
            ROUND(SUM(revenue), 2)
                AS total_revenue,

            ROUND(SUM(cost_of_goods_sold), 2)
                AS total_cogs,

            ROUND(SUM(operating_expenses), 2)
                AS total_operating_expenses,

            ROUND(SUM(gross_profit), 2)
                AS total_gross_profit,

            ROUND(SUM(net_operating_result), 2)
                AS total_net_operating_result

        FROM financial_monthly;
        """
    )

    if db_error(overall):
        return overall

    yearly = fetch_all(
        """
        SELECT
            EXTRACT(YEAR FROM month)::INTEGER AS year,

            ROUND(SUM(revenue), 2)
                AS revenue,

            ROUND(SUM(cost_of_goods_sold), 2)
                AS cogs,

            ROUND(SUM(operating_expenses), 2)
                AS operating_expenses,

            ROUND(SUM(gross_profit), 2)
                AS gross_profit,

            ROUND(SUM(net_operating_result), 2)
                AS net_operating_result,

            ROUND(
                (
                    SUM(gross_profit)
                    / NULLIF(SUM(revenue), 0)
                    * 100
                ),
                2
            ) AS gross_margin_percentage

        FROM financial_monthly

        GROUP BY EXTRACT(YEAR FROM month)

        ORDER BY year;
        """
    )

    monthly = fetch_all(
        """
        SELECT
            month,
            revenue,
            operating_expenses,
            gross_profit,
            net_operating_result
        FROM financial_monthly
        ORDER BY month DESC
        LIMIT 12;
        """
    )

    if isinstance(monthly, list):
        monthly.reverse()

    result = {
        "status": "success",
        "overall": overall,
        "yearly_performance": yearly,
        "recent_12_months": monthly
    }

    result["currency"] = MONETARY_CURRENCY
    return tool_end(result)


# FUNCTIONALITY: BUDGET ANALYSIS
# Retrieves company and departmental budget allocations, revisions, and yearly budget trends.
def get_budget_data() -> dict:
    """
    Retrieve departmental budgets over the available years.
    """

    tool_start("get_budget_data")

    yearly = fetch_all(
        """
        SELECT
            year,
            ROUND(SUM(allocated_budget), 2)
                AS allocated_budget,
            ROUND(SUM(revised_budget), 2)
                AS revised_budget
        FROM department_budgets
        GROUP BY year
        ORDER BY year;
        """
    )

    if db_error(yearly):
        return yearly

    departments = fetch_all(
        """
        SELECT
            year,
            department,
            allocated_budget,
            revised_budget,
            ROUND(
                revised_budget - allocated_budget,
                2
            ) AS budget_revision
        FROM department_budgets
        ORDER BY year, revised_budget DESC;
        """
    )

    result = {
        "status": "success",
        "yearly_company_budget": yearly,
        "department_budgets": departments
    }

    result["currency"] = MONETARY_CURRENCY
    return tool_end(result)


# FUNCTIONALITY: EXPENSE ANALYSIS
# Retrieves yearly, departmental, category-level, and recent monthly expense trends.
def get_expense_data() -> dict:
    """
    Retrieve company expense trends and categories.
    """

    tool_start("get_expense_data")

    yearly = fetch_all(
        """
        SELECT
            EXTRACT(YEAR FROM expense_date)::INTEGER AS year,
            ROUND(SUM(amount), 2) AS total_expenses
        FROM expenses
        GROUP BY EXTRACT(YEAR FROM expense_date)
        ORDER BY year;
        """
    )

    if db_error(yearly):
        return yearly

    departments = fetch_all(
        """
        SELECT
            department,
            ROUND(SUM(amount), 2) AS total_expenses
        FROM expenses
        GROUP BY department
        ORDER BY total_expenses DESC;
        """
    )

    categories = fetch_all(
        """
        SELECT
            category,
            ROUND(SUM(amount), 2) AS total_expenses
        FROM expenses
        GROUP BY category
        ORDER BY total_expenses DESC;
        """
    )

    recent = fetch_all(
        """
        SELECT
            DATE_TRUNC(
                'month',
                expense_date
            )::DATE AS month,

            ROUND(SUM(amount), 2)
                AS total_expenses

        FROM expenses

        GROUP BY DATE_TRUNC(
            'month',
            expense_date
        )

        ORDER BY month DESC

        LIMIT 12;
        """
    )

    if isinstance(recent, list):
        recent.reverse()

    by_year_department = fetch_all("""
        SELECT EXTRACT(YEAR FROM expense_date)::INTEGER AS year,
               department, ROUND(SUM(amount), 2) AS total_expenses,
               MIN(expense_date) AS first_record, MAX(expense_date) AS last_record
        FROM expenses GROUP BY 1, 2 ORDER BY 1 DESC, 2
    """)
    if db_error(by_year_department):
        return by_year_department

    result = {
        "status": "success",
        "yearly_expenses": yearly,
        "department_expenses": departments,
        "department_expenses_by_year": by_year_department,
        "expense_categories": categories,
        "recent_12_months": recent
    }

    result["currency"] = MONETARY_CURRENCY
    return tool_end(result)


# ==========================================================
# MARKETING TOOLS
#
# FUNCTIONALITY: MARKETING & SALES ORGANIZATIONAL DATA ACCESS
# Provides campaign, sales, customer, acquisition, and growth evidence to the Marketing Agent.
# ==========================================================

# FUNCTIONALITY: MARKETING CAMPAIGN PERFORMANCE ANALYSIS
# Retrieves campaign spend, impressions, clicks, conversions, CTR, conversion rate, ROAS, channel, and product performance.
def get_campaign_data() -> dict:
    """
    Retrieve marketing campaign performance,
    channels, spend and conversion data.
    """

    tool_start("get_campaign_data")

    summary = fetch_one(
        """
        SELECT
            COUNT(*) AS campaigns,

            ROUND(SUM(actual_spend), 2)
                AS total_spend,

            SUM(impressions)
                AS total_impressions,

            SUM(clicks)
                AS total_clicks,

            SUM(conversions)
                AS total_conversions,

            ROUND(SUM(attributed_revenue), 2)
                AS attributed_revenue,

            ROUND(
                SUM(clicks)::NUMERIC
                / NULLIF(SUM(impressions), 0)
                * 100,
                2
            ) AS ctr_percentage,

            ROUND(
                SUM(conversions)::NUMERIC
                / NULLIF(SUM(clicks), 0)
                * 100,
                2
            ) AS conversion_rate_percentage,

            ROUND(
                SUM(attributed_revenue)
                / NULLIF(SUM(actual_spend), 0),
                2
            ) AS roas

        FROM marketing_campaigns;
        """
    )

    if db_error(summary):
        return summary

    channels = fetch_all(
        """
        SELECT
            channel,
            COUNT(*) AS campaigns,
            ROUND(SUM(actual_spend), 2)
                AS spend,
            SUM(impressions) AS impressions,
            SUM(clicks) AS clicks,
            SUM(conversions) AS conversions,
            ROUND(SUM(attributed_revenue), 2)
                AS attributed_revenue,
            ROUND(
                SUM(attributed_revenue)
                / NULLIF(SUM(actual_spend), 0),
                2
            ) AS roas
        FROM marketing_campaigns
        GROUP BY channel
        ORDER BY roas DESC;
        """
    )

    products = fetch_all(
        """
        SELECT
            p.product_name,
            COUNT(*) AS campaigns,
            ROUND(SUM(mc.actual_spend), 2)
                AS spend,
            SUM(mc.conversions) AS conversions,
            ROUND(SUM(mc.attributed_revenue), 2)
                AS attributed_revenue
        FROM marketing_campaigns mc
        JOIN products p
            ON p.product_id = mc.product_id
        GROUP BY p.product_name
        ORDER BY attributed_revenue DESC;
        """
    )

    top_campaigns = fetch_all(
        """
        SELECT
            campaign_name,
            channel,
            actual_spend,
            impressions,
            clicks,
            conversions,
            attributed_revenue,
            ROUND(
                attributed_revenue
                / NULLIF(actual_spend, 0),
                2
            ) AS roas
        FROM marketing_campaigns
        ORDER BY
            attributed_revenue
            / NULLIF(actual_spend, 0)
            DESC
        LIMIT 5;
        """
    )

    result = {
        "status": "success",
        "summary": summary,
        "channel_performance": channels,
        "product_campaign_performance": products,
        "top_campaigns_by_roas": top_campaigns,
        "attribution_note": (
            "Campaign conversions and attributed revenue are marketing attribution metrics, "
            "not verified units sold or booked sales revenue. Do not sum or equate them "
            "with the sales table without an attribution reconciliation."
        )
    }

    result["currency"] = MONETARY_CURRENCY
    return tool_end(result)


# FUNCTIONALITY: SALES PERFORMANCE ANALYSIS
# Retrieves units sold, revenue, product performance, sales channels, and historical sales trends.
def get_sales_data() -> dict:
    """
    Retrieve smartwatch sales performance and trends.
    """

    tool_start("get_sales_data")

    summary = fetch_one(
        """
        SELECT
            SUM(quantity) AS total_units_sold,
            ROUND(SUM(gross_revenue), 2)
                AS total_revenue,
            COUNT(*) AS sales_transactions
        FROM sales;
        """
    )

    if db_error(summary):
        return summary

    yearly = fetch_all(
        """
        SELECT
            EXTRACT(YEAR FROM sale_date)::INTEGER AS year,
            SUM(quantity) AS units_sold,
            ROUND(SUM(gross_revenue), 2)
                AS revenue
        FROM sales
        GROUP BY EXTRACT(YEAR FROM sale_date)
        ORDER BY year;
        """
    )

    products = fetch_all(
        """
        SELECT
            p.product_name,
            SUM(s.quantity) AS units_sold,
            ROUND(SUM(s.gross_revenue), 2)
                AS revenue
        FROM sales s
        JOIN products p
            ON p.product_id = s.product_id
        GROUP BY p.product_name
        ORDER BY revenue DESC;
        """
    )

    channels = fetch_all(
        """
        SELECT
            sales_channel,
            SUM(quantity) AS units_sold,
            ROUND(SUM(gross_revenue), 2)
                AS revenue
        FROM sales
        GROUP BY sales_channel
        ORDER BY revenue DESC;
        """
    )

    recent = fetch_all(
        """
        SELECT
            DATE_TRUNC(
                'month',
                sale_date
            )::DATE AS month,

            SUM(quantity) AS units_sold,

            ROUND(SUM(gross_revenue), 2)
                AS revenue

        FROM sales

        GROUP BY DATE_TRUNC(
            'month',
            sale_date
        )

        ORDER BY month DESC

        LIMIT 12;
        """
    )

    if isinstance(recent, list):
        recent.reverse()

    result = {
        "status": "success",
        "summary": summary,
        "yearly_sales": yearly,
        "product_performance": products,
        "sales_channel_performance": channels,
        "recent_12_months": recent
    }

    result["currency"] = MONETARY_CURRENCY
    return tool_end(result)


# FUNCTIONALITY: CUSTOMER & ACQUISITION ANALYSIS
# Retrieves customer growth, segments, acquisition channels, satisfaction, activity, and locations.
def get_customer_data() -> dict:
    """
    Retrieve customer growth, segments,
    channels and satisfaction.
    """

    tool_start("get_customer_data")

    summary = fetch_one(
        """
        SELECT
            COUNT(*) AS total_customers,

            COUNT(*) FILTER (
                WHERE active = TRUE
            ) AS active_customers,

            COUNT(*) FILTER (
                WHERE active = FALSE
            ) AS inactive_customers,

            ROUND(
                AVG(satisfaction_rating),
                2
            ) AS average_satisfaction_rating

        FROM customers;
        """
    )

    if db_error(summary):
        return summary

    yearly = fetch_all(
        """
        SELECT
            EXTRACT(
                YEAR FROM first_purchase_date
            )::INTEGER AS year,

            COUNT(*) AS new_customers

        FROM customers

        GROUP BY EXTRACT(
            YEAR FROM first_purchase_date
        )

        ORDER BY year;
        """
    )

    segments = fetch_all(
        """
        SELECT
            customer_segment,
            COUNT(*) AS customers,
            ROUND(
                AVG(satisfaction_rating),
                2
            ) AS average_satisfaction
        FROM customers
        GROUP BY customer_segment
        ORDER BY customers DESC;
        """
    )

    acquisition = fetch_all(
        """
        SELECT
            acquisition_channel,
            COUNT(*) AS customers,
            ROUND(
                AVG(satisfaction_rating),
                2
            ) AS average_satisfaction
        FROM customers
        GROUP BY acquisition_channel
        ORDER BY customers DESC;
        """
    )

    cities = fetch_all(
        """
        SELECT
            city,
            COUNT(*) AS customers
        FROM customers
        GROUP BY city
        ORDER BY customers DESC;
        """
    )

    result = {
        "status": "success",
        "summary": summary,
        "new_customers_by_year": yearly,
        "customer_segments": segments,
        "acquisition_channels": acquisition,
        "customer_locations": cities
    }

    return tool_end(result)


# ==========================================================
# CTO TOOLS
#
# FUNCTIONALITY: TECHNOLOGY & INFRASTRUCTURE DATA ACCESS
# Provides system performance, incidents, infrastructure, cloud usage, and cybersecurity evidence to the CTO Agent.
# ==========================================================

# FUNCTIONALITY: SYSTEM PERFORMANCE MONITORING
# Retrieves CPU, memory, response time, availability, request volume, and system performance trends.
def get_system_metrics() -> dict:
    """
    Retrieve system performance, load,
    response time and availability.
    """

    tool_start("get_system_metrics")

    overall = fetch_one(
        """
        SELECT
            ROUND(AVG(average_cpu_percentage), 2)
                AS average_cpu_percentage,

            ROUND(MAX(peak_cpu_percentage), 2)
                AS maximum_peak_cpu_percentage,

            ROUND(AVG(average_memory_percentage), 2)
                AS average_memory_percentage,

            ROUND(AVG(average_response_ms), 2)
                AS average_response_ms,

            MAX(peak_response_ms)
                AS maximum_response_ms,

            ROUND(AVG(availability_percentage), 3)
                AS average_availability_percentage,

            SUM(request_volume)
                AS total_requests

        FROM system_metrics;
        """
    )

    if db_error(overall):
        return overall

    yearly = fetch_all(
        """
        SELECT
            EXTRACT(YEAR FROM metric_date)::INTEGER AS year,

            ROUND(AVG(average_cpu_percentage), 2)
                AS average_cpu_percentage,

            ROUND(AVG(average_response_ms), 2)
                AS average_response_ms,

            ROUND(AVG(availability_percentage), 3)
                AS availability_percentage,

            SUM(request_volume)
                AS request_volume

        FROM system_metrics

        GROUP BY EXTRACT(YEAR FROM metric_date)

        ORDER BY year;
        """
    )

    recent = fetch_all(
        """
        SELECT
            metric_date,
            average_cpu_percentage,
            peak_cpu_percentage,
            average_memory_percentage,
            average_response_ms,
            peak_response_ms,
            availability_percentage,
            request_volume
        FROM system_metrics
        ORDER BY metric_date DESC
        LIMIT 14;
        """
    )

    if isinstance(recent, list):
        recent.reverse()

    result = {
        "status": "success",
        "overall": overall,
        "yearly_system_trend": yearly,
        "recent_14_records": recent
    }

    return tool_end(result)


# FUNCTIONALITY: TECHNICAL INCIDENT ANALYSIS
# Retrieves incident severity, duration, affected users, payment failures, incident types, and affected services.
def get_incident_data() -> dict:
    """
    Retrieve technical incident history.
    """

    tool_start("get_incident_data")

    summary = fetch_one(
        """
        SELECT
            COUNT(*) AS total_incidents,

            COUNT(*) FILTER (
                WHERE severity = 'CRITICAL'
            ) AS critical_incidents,

            COUNT(*) FILTER (
                WHERE severity = 'HIGH'
            ) AS high_incidents,

            ROUND(AVG(duration_minutes), 2)
                AS average_duration_minutes,

            SUM(affected_users)
                AS total_affected_users,

            SUM(payment_failures)
                AS total_payment_failures

        FROM technical_incidents;
        """
    )

    if db_error(summary):
        return summary

    yearly = fetch_all(
        """
        SELECT
            EXTRACT(
                YEAR FROM incident_date
            )::INTEGER AS year,

            COUNT(*) AS incidents,

            SUM(payment_failures)
                AS payment_failures,

            ROUND(AVG(duration_minutes), 2)
                AS average_duration_minutes

        FROM technical_incidents

        GROUP BY EXTRACT(
            YEAR FROM incident_date
        )

        ORDER BY year;
        """
    )

    types = fetch_all(
        """
        SELECT
            incident_type,
            COUNT(*) AS incidents,
            SUM(affected_users)
                AS affected_users,
            SUM(payment_failures)
                AS payment_failures
        FROM technical_incidents
        GROUP BY incident_type
        ORDER BY incidents DESC;
        """
    )

    services = fetch_all(
        """
        SELECT
            service,
            COUNT(*) AS incidents,
            SUM(affected_users)
                AS affected_users
        FROM technical_incidents
        GROUP BY service
        ORDER BY incidents DESC;
        """
    )

    result = {
        "status": "success",
        "summary": summary,
        "yearly_incident_trend": yearly,
        "incident_types": types,
        "affected_services": services
    }

    return tool_end(result)


# FUNCTIONALITY: INFRASTRUCTURE CAPACITY & COST ANALYSIS
# Retrieves server capacity, compute, storage, database usage, cloud cost, and infrastructure growth.
def get_infrastructure_data() -> dict:
    """
    Retrieve infrastructure growth,
    usage and cloud-cost information.
    """

    tool_start("get_infrastructure_data")

    latest = fetch_one(
        """
        SELECT
            month,
            active_servers,
            cloud_compute_units,
            storage_tb,
            database_usage_percentage,
            monthly_cloud_cost
        FROM infrastructure_monthly
        ORDER BY month DESC
        LIMIT 1;
        """
    )

    if db_error(latest):
        return latest

    yearly = fetch_all(
        """
        SELECT
            EXTRACT(YEAR FROM month)::INTEGER AS year,

            ROUND(
                AVG(active_servers),
                2
            ) AS average_active_servers,

            ROUND(
                AVG(cloud_compute_units),
                2
            ) AS average_compute_units,

            ROUND(
                AVG(storage_tb),
                2
            ) AS average_storage_tb,

            ROUND(
                AVG(database_usage_percentage),
                2
            ) AS average_database_usage_percentage,

            ROUND(
                SUM(monthly_cloud_cost),
                2
            ) AS cloud_cost

        FROM infrastructure_monthly

        GROUP BY EXTRACT(YEAR FROM month)

        ORDER BY year;
        """
    )

    history = fetch_all(
        """
        SELECT
            month,
            active_servers,
            cloud_compute_units,
            storage_tb,
            database_usage_percentage,
            monthly_cloud_cost
        FROM infrastructure_monthly
        ORDER BY month DESC
        LIMIT 12;
        """
    )

    if isinstance(history, list):
        history.reverse()

    result = {
        "status": "success",
        "latest_infrastructure": latest,
        "yearly_infrastructure_trend": yearly,
        "recent_12_months": history
    }

    result["currency"] = MONETARY_CURRENCY
    return tool_end(result)


# FUNCTIONALITY: CYBERSECURITY EVENT ANALYSIS
# Retrieves security-event severity, unresolved events, resolution time, event types, and affected systems.
def get_security_data() -> dict:
    """
    Retrieve cybersecurity event history,
    severity and affected systems.
    """

    tool_start("get_security_data")

    summary = fetch_one(
        """
        SELECT
            COUNT(*) AS total_security_events,

            COUNT(*) FILTER (
                WHERE severity = 'CRITICAL'
            ) AS critical_events,

            COUNT(*) FILTER (
                WHERE severity = 'HIGH'
            ) AS high_events,

            COUNT(*) FILTER (
                WHERE resolved = FALSE
            ) AS unresolved_events,

            ROUND(
                AVG(resolution_hours)
                FILTER (
                    WHERE resolution_hours IS NOT NULL
                ),
                2
            ) AS average_resolution_hours

        FROM security_events;
        """
    )

    if db_error(summary):
        return summary

    yearly = fetch_all(
        """
        SELECT
            EXTRACT(
                YEAR FROM event_date
            )::INTEGER AS year,

            COUNT(*) AS security_events,

            COUNT(*) FILTER (
                WHERE severity IN (
                    'HIGH',
                    'CRITICAL'
                )
            ) AS serious_events

        FROM security_events

        GROUP BY EXTRACT(
            YEAR FROM event_date
        )

        ORDER BY year;
        """
    )

    event_types = fetch_all(
        """
        SELECT
            event_type,
            COUNT(*) AS occurrences
        FROM security_events
        GROUP BY event_type
        ORDER BY occurrences DESC;
        """
    )

    systems = fetch_all(
        """
        SELECT
            affected_system,
            COUNT(*) AS events
        FROM security_events
        GROUP BY affected_system
        ORDER BY events DESC;
        """
    )

    result = {
        "status": "success",
        "summary": summary,
        "yearly_security_trend": yearly,
        "event_types": event_types,
        "affected_systems": systems
    }

    return tool_end(result)


# ==========================================================
# SHARED CALCULATOR
#
# FUNCTIONALITY: SHARED BUSINESS CALCULATION TOOL
# Performs controlled arithmetic and percentage calculations for specialists that require derived metrics.
# ==========================================================

# FUNCTIONALITY: DERIVED METRIC CALCULATION
# Calculates arithmetic, percentages, and percentage changes with validation for invalid operations.
def calculator(
    value1: float,
    value2: float,
    operation: str
) -> dict:

    tool_start("calculator")

    if operation == "add":
        result = value1 + value2

    elif operation == "subtract":
        result = value1 - value2

    elif operation == "multiply":
        result = value1 * value2

    elif operation == "divide":

        if value2 == 0:
            return tool_end(
                {
                    "status": "error",
                    "message":
                        "Division by zero is not allowed."
                }
            )

        result = value1 / value2

    elif operation == "percentage_change":

        if value1 == 0:
            return tool_end(
                {
                    "status": "error",
                    "message":
                        "Original value cannot be zero."
                }
            )

        result = (
            (value2 - value1)
            / value1
        ) * 100

    elif operation == "percentage":

        if value2 == 0:
            return tool_end(
                {
                    "status": "error",
                    "message":
                        "Total value cannot be zero."
                }
            )

        result = (
            value1 / value2
        ) * 100

    else:

        return tool_end(
            {
                "status": "error",
                "message":
                    f"Unsupported operation: {operation}"
            }
        )

    return tool_end(
        {
            "status": "success",
            "operation": operation,
            "value1": value1,
            "value2": value2,
            "result": result
        }
    )


# ==========================================================
# TOOL FUNCTION GROUPS
#
# FUNCTIONALITY: DEPARTMENT-SPECIFIC TOOL REGISTRY
# Groups executable functions by department so agents can be restricted to their own approved capabilities.
# ==========================================================

HR_FUNCTIONS = {
    "get_employee_data": get_employee_data,
    "get_turnover_data": get_turnover_data,
    "get_attendance_data": get_attendance_data,
    "get_hiring_data": get_hiring_data
}


FINANCE_FUNCTIONS = {
    "get_financial_data": get_financial_data,
    "get_budget_data": get_budget_data,
    "get_expense_data": get_expense_data,
    "calculator": calculator
}


MARKETING_FUNCTIONS = {
    "get_campaign_data": get_campaign_data,
    "get_sales_data": get_sales_data,
    "get_customer_data": get_customer_data,
    "calculator": calculator
}


CTO_FUNCTIONS = {
    "get_system_metrics": get_system_metrics,
    "get_incident_data": get_incident_data,
    "get_infrastructure_data": get_infrastructure_data,
    "get_security_data": get_security_data
}