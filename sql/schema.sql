--
-- PostgreSQL database dump
--

\restrict THTK44Jsb3WIuxCbmPDGfVNSyS5wL1aPaQt3fizRQjfgds8twcpqNZGMTOlZdrI

-- Dumped from database version 18.7
-- Dumped by pg_dump version 18.7

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: public; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA public;


--
-- Name: SCHEMA public; Type: COMMENT; Schema: -; Owner: -
--

COMMENT ON SCHEMA public IS 'standard public schema';


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: company; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.company (
    company_id integer NOT NULL,
    company_name character varying(150) NOT NULL,
    industry character varying(100),
    founded_year integer,
    headquarters character varying(100)
);


--
-- Name: company_company_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.company_company_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: company_company_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.company_company_id_seq OWNED BY public.company.company_id;


--
-- Name: customers; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.customers (
    customer_id bigint NOT NULL,
    first_purchase_date date,
    city character varying(80),
    customer_segment character varying(50),
    acquisition_channel character varying(50),
    active boolean,
    satisfaction_rating numeric(3,2)
);


--
-- Name: customers_customer_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.customers_customer_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: customers_customer_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.customers_customer_id_seq OWNED BY public.customers.customer_id;


--
-- Name: department_budgets; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.department_budgets (
    budget_id integer NOT NULL,
    year integer,
    department character varying(80),
    allocated_budget numeric(15,2),
    revised_budget numeric(15,2)
);


--
-- Name: department_budgets_budget_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.department_budgets_budget_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: department_budgets_budget_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.department_budgets_budget_id_seq OWNED BY public.department_budgets.budget_id;


--
-- Name: employee_attendance; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.employee_attendance (
    attendance_id bigint NOT NULL,
    employee_id integer,
    month date NOT NULL,
    working_days integer,
    present_days integer,
    leave_days integer,
    absent_days integer,
    overtime_hours numeric(8,2)
);


--
-- Name: employee_attendance_attendance_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.employee_attendance_attendance_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: employee_attendance_attendance_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.employee_attendance_attendance_id_seq OWNED BY public.employee_attendance.attendance_id;


--
-- Name: employee_exits; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.employee_exits (
    exit_id integer NOT NULL,
    employee_id integer,
    exit_date date NOT NULL,
    exit_type character varying(30),
    reason character varying(150),
    replacement_required boolean
);


--
-- Name: employee_exits_exit_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.employee_exits_exit_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: employee_exits_exit_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.employee_exits_exit_id_seq OWNED BY public.employee_exits.exit_id;


--
-- Name: employees; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.employees (
    employee_id integer NOT NULL,
    first_name character varying(50),
    last_name character varying(50),
    department character varying(80),
    job_title character varying(100),
    hire_date date NOT NULL,
    exit_date date,
    employment_status character varying(30),
    monthly_salary numeric(12,2),
    city character varying(80),
    performance_rating numeric(3,2),
    satisfaction_score numeric(3,2)
);


--
-- Name: employees_employee_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.employees_employee_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: employees_employee_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.employees_employee_id_seq OWNED BY public.employees.employee_id;


--
-- Name: expenses; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.expenses (
    expense_id bigint NOT NULL,
    expense_date date,
    department character varying(80),
    category character varying(100),
    amount numeric(15,2),
    description character varying(200)
);


--
-- Name: expenses_expense_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.expenses_expense_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: expenses_expense_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.expenses_expense_id_seq OWNED BY public.expenses.expense_id;


--
-- Name: financial_monthly; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.financial_monthly (
    financial_id integer NOT NULL,
    month date NOT NULL,
    revenue numeric(15,2),
    cost_of_goods_sold numeric(15,2),
    operating_expenses numeric(15,2),
    gross_profit numeric(15,2),
    net_operating_result numeric(15,2)
);


--
-- Name: financial_monthly_financial_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.financial_monthly_financial_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: financial_monthly_financial_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.financial_monthly_financial_id_seq OWNED BY public.financial_monthly.financial_id;


--
-- Name: hiring; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.hiring (
    hiring_id integer NOT NULL,
    department character varying(80),
    position_title character varying(100),
    opened_date date,
    closed_date date,
    status character varying(30),
    candidates_applied integer,
    candidates_interviewed integer,
    offers_made integer,
    offers_accepted integer,
    hired_employee_id integer
);


--
-- Name: hiring_hiring_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.hiring_hiring_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: hiring_hiring_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.hiring_hiring_id_seq OWNED BY public.hiring.hiring_id;


--
-- Name: infrastructure_monthly; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.infrastructure_monthly (
    infrastructure_id integer NOT NULL,
    month date NOT NULL,
    active_servers integer,
    cloud_compute_units integer,
    storage_tb numeric(8,2),
    database_usage_percentage numeric(5,2),
    monthly_cloud_cost numeric(15,2)
);


--
-- Name: infrastructure_monthly_infrastructure_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.infrastructure_monthly_infrastructure_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: infrastructure_monthly_infrastructure_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.infrastructure_monthly_infrastructure_id_seq OWNED BY public.infrastructure_monthly.infrastructure_id;


--
-- Name: marketing_campaigns; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.marketing_campaigns (
    campaign_id integer NOT NULL,
    campaign_name character varying(150),
    product_id integer,
    channel character varying(50),
    start_date date,
    end_date date,
    budget numeric(15,2),
    actual_spend numeric(15,2),
    impressions bigint,
    clicks bigint,
    conversions integer,
    attributed_revenue numeric(15,2)
);


--
-- Name: marketing_campaigns_campaign_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.marketing_campaigns_campaign_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: marketing_campaigns_campaign_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.marketing_campaigns_campaign_id_seq OWNED BY public.marketing_campaigns.campaign_id;


--
-- Name: products; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.products (
    product_id integer NOT NULL,
    product_name character varying(100) NOT NULL,
    category character varying(50),
    launch_date date,
    selling_price numeric(12,2),
    unit_cost numeric(12,2),
    active boolean DEFAULT true
);


--
-- Name: products_product_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.products_product_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: products_product_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.products_product_id_seq OWNED BY public.products.product_id;


--
-- Name: sales; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.sales (
    sale_id bigint NOT NULL,
    sale_date date NOT NULL,
    product_id integer,
    customer_id bigint,
    quantity integer,
    unit_price numeric(12,2),
    discount_percentage numeric(5,2),
    sales_channel character varying(50),
    gross_revenue numeric(15,2)
);


--
-- Name: sales_sale_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.sales_sale_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: sales_sale_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.sales_sale_id_seq OWNED BY public.sales.sale_id;


--
-- Name: security_events; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.security_events (
    security_event_id bigint NOT NULL,
    event_date timestamp without time zone,
    event_type character varying(100),
    severity character varying(30),
    source character varying(100),
    affected_system character varying(100),
    resolved boolean,
    resolution_hours numeric(8,2)
);


--
-- Name: security_events_security_event_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.security_events_security_event_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: security_events_security_event_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.security_events_security_event_id_seq OWNED BY public.security_events.security_event_id;


--
-- Name: system_metrics; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.system_metrics (
    metric_id bigint NOT NULL,
    metric_date date NOT NULL,
    average_cpu_percentage numeric(5,2),
    peak_cpu_percentage numeric(5,2),
    average_memory_percentage numeric(5,2),
    average_response_ms integer,
    peak_response_ms integer,
    availability_percentage numeric(6,3),
    request_volume bigint
);


--
-- Name: system_metrics_metric_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.system_metrics_metric_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: system_metrics_metric_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.system_metrics_metric_id_seq OWNED BY public.system_metrics.metric_id;


--
-- Name: technical_incidents; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.technical_incidents (
    incident_id bigint NOT NULL,
    incident_date timestamp without time zone,
    incident_type character varying(100),
    severity character varying(30),
    service character varying(100),
    duration_minutes integer,
    affected_users integer,
    payment_failures integer,
    resolved boolean
);


--
-- Name: technical_incidents_incident_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.technical_incidents_incident_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: technical_incidents_incident_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.technical_incidents_incident_id_seq OWNED BY public.technical_incidents.incident_id;


--
-- Name: company company_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.company ALTER COLUMN company_id SET DEFAULT nextval('public.company_company_id_seq'::regclass);


--
-- Name: customers customer_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.customers ALTER COLUMN customer_id SET DEFAULT nextval('public.customers_customer_id_seq'::regclass);


--
-- Name: department_budgets budget_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.department_budgets ALTER COLUMN budget_id SET DEFAULT nextval('public.department_budgets_budget_id_seq'::regclass);


--
-- Name: employee_attendance attendance_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.employee_attendance ALTER COLUMN attendance_id SET DEFAULT nextval('public.employee_attendance_attendance_id_seq'::regclass);


--
-- Name: employee_exits exit_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.employee_exits ALTER COLUMN exit_id SET DEFAULT nextval('public.employee_exits_exit_id_seq'::regclass);


--
-- Name: employees employee_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.employees ALTER COLUMN employee_id SET DEFAULT nextval('public.employees_employee_id_seq'::regclass);


--
-- Name: expenses expense_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expenses ALTER COLUMN expense_id SET DEFAULT nextval('public.expenses_expense_id_seq'::regclass);


--
-- Name: financial_monthly financial_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.financial_monthly ALTER COLUMN financial_id SET DEFAULT nextval('public.financial_monthly_financial_id_seq'::regclass);


--
-- Name: hiring hiring_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.hiring ALTER COLUMN hiring_id SET DEFAULT nextval('public.hiring_hiring_id_seq'::regclass);


--
-- Name: infrastructure_monthly infrastructure_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.infrastructure_monthly ALTER COLUMN infrastructure_id SET DEFAULT nextval('public.infrastructure_monthly_infrastructure_id_seq'::regclass);


--
-- Name: marketing_campaigns campaign_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.marketing_campaigns ALTER COLUMN campaign_id SET DEFAULT nextval('public.marketing_campaigns_campaign_id_seq'::regclass);


--
-- Name: products product_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.products ALTER COLUMN product_id SET DEFAULT nextval('public.products_product_id_seq'::regclass);


--
-- Name: sales sale_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.sales ALTER COLUMN sale_id SET DEFAULT nextval('public.sales_sale_id_seq'::regclass);


--
-- Name: security_events security_event_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.security_events ALTER COLUMN security_event_id SET DEFAULT nextval('public.security_events_security_event_id_seq'::regclass);


--
-- Name: system_metrics metric_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.system_metrics ALTER COLUMN metric_id SET DEFAULT nextval('public.system_metrics_metric_id_seq'::regclass);


--
-- Name: technical_incidents incident_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.technical_incidents ALTER COLUMN incident_id SET DEFAULT nextval('public.technical_incidents_incident_id_seq'::regclass);


--
-- Name: company company_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.company
    ADD CONSTRAINT company_pkey PRIMARY KEY (company_id);


--
-- Name: customers customers_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.customers
    ADD CONSTRAINT customers_pkey PRIMARY KEY (customer_id);


--
-- Name: department_budgets department_budgets_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.department_budgets
    ADD CONSTRAINT department_budgets_pkey PRIMARY KEY (budget_id);


--
-- Name: employee_attendance employee_attendance_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.employee_attendance
    ADD CONSTRAINT employee_attendance_pkey PRIMARY KEY (attendance_id);


--
-- Name: employee_exits employee_exits_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.employee_exits
    ADD CONSTRAINT employee_exits_pkey PRIMARY KEY (exit_id);


--
-- Name: employees employees_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.employees
    ADD CONSTRAINT employees_pkey PRIMARY KEY (employee_id);


--
-- Name: expenses expenses_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.expenses
    ADD CONSTRAINT expenses_pkey PRIMARY KEY (expense_id);


--
-- Name: financial_monthly financial_monthly_month_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.financial_monthly
    ADD CONSTRAINT financial_monthly_month_key UNIQUE (month);


--
-- Name: financial_monthly financial_monthly_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.financial_monthly
    ADD CONSTRAINT financial_monthly_pkey PRIMARY KEY (financial_id);


--
-- Name: hiring hiring_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.hiring
    ADD CONSTRAINT hiring_pkey PRIMARY KEY (hiring_id);


--
-- Name: infrastructure_monthly infrastructure_monthly_month_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.infrastructure_monthly
    ADD CONSTRAINT infrastructure_monthly_month_key UNIQUE (month);


--
-- Name: infrastructure_monthly infrastructure_monthly_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.infrastructure_monthly
    ADD CONSTRAINT infrastructure_monthly_pkey PRIMARY KEY (infrastructure_id);


--
-- Name: marketing_campaigns marketing_campaigns_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.marketing_campaigns
    ADD CONSTRAINT marketing_campaigns_pkey PRIMARY KEY (campaign_id);


--
-- Name: products products_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.products
    ADD CONSTRAINT products_pkey PRIMARY KEY (product_id);


--
-- Name: products products_product_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.products
    ADD CONSTRAINT products_product_name_key UNIQUE (product_name);


--
-- Name: sales sales_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.sales
    ADD CONSTRAINT sales_pkey PRIMARY KEY (sale_id);


--
-- Name: security_events security_events_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.security_events
    ADD CONSTRAINT security_events_pkey PRIMARY KEY (security_event_id);


--
-- Name: system_metrics system_metrics_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.system_metrics
    ADD CONSTRAINT system_metrics_pkey PRIMARY KEY (metric_id);


--
-- Name: technical_incidents technical_incidents_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.technical_incidents
    ADD CONSTRAINT technical_incidents_pkey PRIMARY KEY (incident_id);


--
-- Name: idx_attendance_month; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_attendance_month ON public.employee_attendance USING btree (month);


--
-- Name: idx_campaign_dates; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_campaign_dates ON public.marketing_campaigns USING btree (start_date, end_date);


--
-- Name: idx_employee_department; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_employee_department ON public.employees USING btree (department);


--
-- Name: idx_employee_hire_date; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_employee_hire_date ON public.employees USING btree (hire_date);


--
-- Name: idx_exit_date; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_exit_date ON public.employee_exits USING btree (exit_date);


--
-- Name: idx_expense_date; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_expense_date ON public.expenses USING btree (expense_date);


--
-- Name: idx_financial_month; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_financial_month ON public.financial_monthly USING btree (month);


--
-- Name: idx_incident_date; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_incident_date ON public.technical_incidents USING btree (incident_date);


--
-- Name: idx_sales_date; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_sales_date ON public.sales USING btree (sale_date);


--
-- Name: idx_sales_product; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_sales_product ON public.sales USING btree (product_id);


--
-- Name: idx_security_date; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_security_date ON public.security_events USING btree (event_date);


--
-- Name: idx_system_metric_date; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_system_metric_date ON public.system_metrics USING btree (metric_date);


--
-- Name: employee_attendance employee_attendance_employee_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.employee_attendance
    ADD CONSTRAINT employee_attendance_employee_id_fkey FOREIGN KEY (employee_id) REFERENCES public.employees(employee_id);


--
-- Name: employee_exits employee_exits_employee_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.employee_exits
    ADD CONSTRAINT employee_exits_employee_id_fkey FOREIGN KEY (employee_id) REFERENCES public.employees(employee_id);


--
-- Name: hiring hiring_hired_employee_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.hiring
    ADD CONSTRAINT hiring_hired_employee_id_fkey FOREIGN KEY (hired_employee_id) REFERENCES public.employees(employee_id);


--
-- Name: marketing_campaigns marketing_campaigns_product_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.marketing_campaigns
    ADD CONSTRAINT marketing_campaigns_product_id_fkey FOREIGN KEY (product_id) REFERENCES public.products(product_id);


--
-- Name: sales sales_customer_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.sales
    ADD CONSTRAINT sales_customer_id_fkey FOREIGN KEY (customer_id) REFERENCES public.customers(customer_id);


--
-- Name: sales sales_product_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.sales
    ADD CONSTRAINT sales_product_id_fkey FOREIGN KEY (product_id) REFERENCES public.products(product_id);


--
-- PostgreSQL database dump complete
--

\unrestrict THTK44Jsb3WIuxCbmPDGfVNSyS5wL1aPaQt3fizRQjfgds8twcpqNZGMTOlZdrI

