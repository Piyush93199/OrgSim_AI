# OrgSim AI

### Multi-Agent Organizational Simulation Platform

OrgSim AI is a locally hosted AI-powered organizational
decision-support platform that coordinates specialized
agents to analyze business scenarios using structured
company evidence.

## Features

- 16 organizational AI agents across 9 departments
- Central Orchestrator with dynamic agent selection
- Hierarchical delegation and supervisory review
- PostgreSQL-backed evidence retrieval
- Read-only database access
- Dynamic Ollama model selection
- Workflow-level model locking
- Evidence validation and fallback reporting
- Interactive Streamlit dashboard
- Workflow audit trail and session-based replay
- Automated testing and Excel result export

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend implementation |
| Streamlit | User interface |
| PostgreSQL | Organizational database |
| Ollama | Local language model inference |
| Qwen 3.5 9B | Primary evaluated model |
| Psycopg2 | Database connectivity |
| Pandas | Data processing |
| OpenPyXL | Test result export |

## Architecture

```mermaid
flowchart TD
    A[Business User] --> B[Streamlit Interface]
    B --> C[Central Orchestrator]
    C --> D[Organizational Agents]
    D --> E[Ollama LLM]
    D --> F[Read-only Database Tools]
    F --> G[(PostgreSQL)]
    D --> H[Supervisor Review]
    H --> I[Final Report Synthesis]
    I --> J[Evidence Validation]
    J --> K[Management Report]
```

## Prerequisites

- Python
- PostgreSQL
- Ollama
- A compatible locally installed language model

The development environment used Python 3.14
and PostgreSQL 18.

## Installation

Clone the repository:

```bash
git clone https://github.com/Piyush93199/OrgSim_AI
cd OrgSim_AI
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

On Linux or macOS:

```bash
source venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## Database Setup

Create an empty PostgreSQL database named `orgsim`.

Restore the database schema:

```bash
psql -U postgres -d orgsim -f sql/schema.sql
```

If the approved synthetic dataset is included, restore it:

```bash
psql -U postgres -d orgsim -f sql/seed_data.sql
```

Otherwise, populate the schema with compatible synthetic
organizational records before running business analyses.

Copy `.env.example` to `.env` and configure your local
PostgreSQL credentials.

Never commit `.env` or real database credentials.

For deployment, use a dedicated PostgreSQL account with
read-only permissions rather than a superuser account.

## Model Setup

Install Ollama and pull the recommended model:

```bash
ollama pull qwen3.5:9b
```

Verify model availability:

```bash
ollama list
python model_config.py
```

OrgSim AI supports automatic model detection and manual
selection through its Settings page.

## Run the Application

```bash
python -m streamlit run app.py
```

Open http://localhost:8501 in your browser.

## Example Queries

- Should we launch a new smartwatch?
- Analyze product sales and marketing effectiveness.
- Evaluate employee workload and departmental budgets.
- Identify cybersecurity and infrastructure risks.
- Evaluate the impact of a hypothetical budget reduction.

## Testing

Run the automated unit and integration tests:

```bash
python -m unittest discover -s tests -v
```

PostgreSQL and Ollama should be available when running
integration-dependent tests.

Run the selected business evaluation scenarios:

```bash
python run_orgsim_test_suite.py --model qwen3.5:9b --test TC01 TC03 TC04 TC08 TC12 TC16 TC18 TC19 TC24 TC30
```

The business evaluation includes ten selected test cases
and twelve workflow executions, including repeated runs.

Execution success does not establish factual accuracy.
Generated recommendations require independent review.

## Project Structure

```text
OrgSim_AI/
├── app.py
├── agents.py
├── company_agents.py
├── company_orchestrator.py
├── database.py
├── database_explorer_service.py
├── evidence_validation.py
├── hierarchy_delegation.py
├── main_dataset_tools.py
├── manager.py
├── model_config.py
├── organization.py
├── state.py
├── tools.py
├── run_orgsim_test_suite.py
├── config/
├── ui/
├── tests/
├── sql/
└── requirements.txt
```

## Deep Learning

OrgSim AI uses pretrained large language models for
inference, dynamic routing, specialist analysis and
management report synthesis.

The project does not claim to train a custom neural
network or language model from scratch.

## Limitations

- AI-generated conclusions require human verification.
- Analysis depends on available database evidence.
- Model responses may vary between executions.
- Workflow history is session-based.
- Local inference requires sufficient hardware resources.
- The platform provides advisory decision support,
  not autonomous business approvals.

## Future Scope

- Persistent workflow storage
- Improved deterministic numerical validation
- Expanded organizational datasets
- Comparative language model benchmarking
- Human approval workflows
- Improved predictive simulation

## Authors

- Piyush Chaubey
- Sanskar Agarwal

Developed as a BCA Artificial Intelligence and Machine
Learning minor project at the School of Computer Science,
UPES.

## License

Released under the MIT License.
See the LICENSE file for details.
