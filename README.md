# HR & IT Helpdesk AI Agent

An AI-powered HR and IT helpdesk application designed to
answer company policy questions and retrieve authorized
employee information through text and voice interactions.

## Project status

Under development.

### Completed

- Project requirements and architecture.
- Python development environment.
- Six synthetic HR and IT policy documents.
- PostgreSQL database schema.
- Synthetic employee and leave balance records.
- Docker Compose database configuration.
- Restricted application database permissions.

### Upcoming

- RAG document ingestion and retrieval.
- MCP server and client integration.
- LangGraph agent orchestration.
- Input and output guardrails.
- Streamlit and voice interface.
- End-to-end evaluation.

## Planned features

- HR and IT policy retrieval using RAG.
- Source citations for policy answers.
- Employee-specific information retrieval through MCP.
- PostgreSQL integration.
- LangGraph-based agent orchestration.
- Prompt injection protection.
- Personally identifiable information filtering.
- HR and IT domain restrictions.
- Text and voice interactions.
- Optional mock support ticket creation.

## Technology stack

| Component | Technology |
|---|---|
| Language | Python 3.14 |
| Package management | uv |
| Agent framework | LangGraph |
| Language model | OpenAI |
| Embeddings | OpenAI Embeddings |
| Vector database | ChromaDB |
| Relational database | PostgreSQL |
| MCP server | FastMCP |
| MCP client | LangChain MCP Adapters |
| Database driver | Psycopg |
| User interface | Streamlit |
| Speech-to-text | OpenAI transcription |
| Text-to-speech | OpenAI TTS |
| Testing | pytest |
| Containerization | Docker Compose |

## Project architecture

```mermaid
flowchart TD
    A[Employee] --> B[Streamlit UI]

    B --> C[Text Input]
    B --> D[Voice Input]

    D --> E[Speech to Text]

    C --> F[Input Guardrails]
    E --> F

    F -->|Allowed| G[LangGraph Agent]
    F -->|Blocked| H[Safe Refusal]

    G --> I[RAG Tool]
    G --> J[MCP Client]

    I --> K[(ChromaDB)]
    J --> L[FastMCP Server]
    L --> M[(PostgreSQL)]

    K --> N[Response Generation]
    M -->|Records| L
    L -->|Authorized Result| J
    J -->|Tool Result| N

    N --> O[Output Guardrails]
    H --> O

    O --> P[Text Response]
    O --> Q[Text to Speech]
```

## Project structure

```text
.
├── src/
│   ├── agent/
│   ├── rag/
│   ├── mcp_server/
│   ├── guardrails/
│   └── voice/
├── data/
│   ├── policies/
│   ├── sql/
│   └── evaluation/
├── docs/
├── tests/
├── requirements.txt
└── requirements-dev.txt
```

Empty directories will appear in Git as their files are added.

## Development setup

### Prerequisites

- Python 3.14
- uv
- Git

Docker Compose and OpenAI API access will be required
for subsequent application features.

### Create a virtual environment

```powershell
uv venv --python 3.14 .venv
```

### Install development dependencies

```powershell
uv pip install --python .venv\Scripts\python.exe -r requirements-dev.txt
```

### Configure environment variables

Copy `.env.example` to `.env` and configure the required
credentials as features are introduced.

```powershell
Copy-Item .env.example .env
```

### Run tests

```powershell
.venv\Scripts\python.exe -m pytest -v
```

The current tests verify the Python version and project
package imports.

## Database setup

The application uses PostgreSQL 17 running through Docker
Compose.

### Prerequisites

- Docker Desktop or Docker Engine with Docker Compose.
- A configured `.env` file.

### Database configuration

Configure the following environment variables in `.env`.

```dotenv
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=helpdesk

POSTGRES_ADMIN_USER=helpdesk_admin
POSTGRES_ADMIN_PASSWORD=

POSTGRES_USER=helpdesk_app
POSTGRES_PASSWORD=
```

Configure separate passwords for the administrator and
application accounts before starting the database.

### Start PostgreSQL

```powershell
docker compose up -d db
```

### Check database health

```powershell
docker compose ps
```

### Connect to PostgreSQL

```powershell
docker compose exec db psql -U helpdesk_admin -d helpdesk
```

### Database initialization

The PostgreSQL container executes the following scripts
during first-time initialization.

| Script | Purpose |
|---|---|
| data/sql/schema.sql | Create tables and integrity constraints |
| data/sql/seed.sql | Insert synthetic employee data |
| data/sql/permissions.sql | Configure restricted application access |

The scripts run automatically when PostgreSQL initializes
an empty database volume.

Changes to initialization scripts are not automatically
applied to existing database volumes.

### Database structure

| Table | Purpose | Initial records |
|---|---|---:|
| employees | Synthetic employee information | 10 |
| leave_balances | Annual and sick leave records | 10 |

### Database security

The application uses two PostgreSQL roles.

- `helpdesk_admin` for initialization and administration.
- `helpdesk_app` for restricted application queries.

The application account can read employee identifiers,
departments and leave balances.

The application account cannot directly retrieve employee
names or email addresses, or modify employee leave records.

Employee-level access restrictions will be implemented
within the MCP server.

### Demonstration employee

The default demonstration employee is E102.

| Attribute | Expected value |
|---|---|
| Department | Data Science |
| Annual leave remaining | 8 days |
| Sick leave remaining | 6 days |

### Stop PostgreSQL

```powershell
docker compose stop db
```

Database records are persisted using a named Docker volume.

## Policy dataset

The project includes six fictional policy documents stored
in `data/policies/`.

| Document | Category |
|---|---|
| leave_policy.md | HR |
| remote_work_policy.md | HR |
| employee_benefits.md | HR |
| password_policy.md | IT |
| it_support_policy.md | IT |
| access_control_policy.md | IT |

The documents contain 49 Markdown sections and approximately
2,435 words.

The dataset is designed for section-based chunking and
source-grounded policy retrieval.

## Documentation

- [Software Requirements](docs/requirements.md)
- [High-Level Design](docs/hld.md)
- [Low-Level Design](docs/lld.md)

## Data and privacy

The application will use fictional company policies and
synthetic employee records.

The MVP uses simulated employee identities and is intended
for local demonstration.

Credentials and generated database files are excluded
from version control.