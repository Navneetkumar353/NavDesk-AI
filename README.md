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
- Markdown document loading and validation.
- Heading-based document chunking.
- OpenAI embedding generation.
- Persistent ChromaDB vector storage.
- Incremental document ingestion.
- Semantic policy retrieval.
- Grounded answer generation with source citations.
- Missing information handling.
- Standalone RAG evaluation pipeline.

### Upcoming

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

## Retrieval-Augmented Generation (RAG)

The application uses a persistent vector knowledge base
to answer HR and IT policy questions with source citations.

### RAG architecture

```mermaid
flowchart TD
    A[Markdown Policy Documents] --> B[Document Loading]
    B --> C[Heading-Based Chunking]
    C --> D[OpenAI Embeddings]
    D --> E[(ChromaDB)]

    F[Employee Question] --> G[Query Embedding]
    G --> H[Semantic Similarity Search]
    E --> H

    H --> I[Top 3 Policy Sections]
    I --> J[Grounded Answer Generation]
    J --> K[Answer and Source Citations]
```

### Implementation details

| Component | Configuration |
|---|---|
| Policy documents | 6 |
| Policy sections | 49 |
| Chunking strategy | Markdown section headings |
| Chunk overlap | None |
| Embedding model | text-embedding-3-small |
| Embedding dimensions | 1536 |
| Vector database | ChromaDB |
| Collection | company_policies |
| Distance metric | Cosine |
| Retrieval Top-K | 3 |
| Generation model | gpt-5.4-mini |
| Response validation | Pydantic structured outputs |

### Configure OpenAI

Set the following values in the local `.env` file.

```dotenv
OPENAI_API_KEY=
OPENAI_MODEL=gpt-5.4-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
CHROMA_PATH=./.chroma
```

An OpenAI API key with available API billing is required
for live embedding generation and answer generation.

### Ingest policy documents

Run from the project root using the configured Python environment.

```powershell
python -m src.rag.ingest
```

The ingestion pipeline:

1. Loads the Markdown policy documents.
2. Splits documents using section headings.
3. Generates stable chunk identifiers.
4. Attaches source metadata.
5. Generates embeddings for new or modified chunks.
6. Stores the records in ChromaDB.
7. Removes obsolete policy chunks.

Unchanged records reuse their existing embeddings.

Generated vector database files are excluded from Git.

### Ask a policy question

```python
from src.rag.generation import answer_policy_question

result = answer_policy_question(
    "How many vacation days do employees get?"
)

print(result)
```

Example response:

```json
{
    "answer": "Full-time employees are entitled to 20 working days of paid annual leave per calendar year.",
    "sources": [
        {
            "source": "leave_policy.md",
            "section": "Annual Leave"
        }
    ]
}
```

### Missing information handling

The model is instructed to use only retrieved policy evidence.

When supporting information is unavailable, the application
returns a predefined fallback response without citations.

### RAG evaluation

Run the standalone evaluation using:

```powershell
python evaluate_rag.py
```

The evaluation dataset is stored in:

```text
data/evaluation/rag_questions.json
```

The evaluation measures:

- Hit Rate@1
- Hit Rate@3
- Mean Reciprocal Rank@3
- Expected citation hit rate
- Correct abstention count

Generated answers are also reviewed manually for factual
correctness, completeness and support from cited sources.

The evaluation uses a small, predefined development dataset.

### RAG evaluation results

The standalone RAG pipeline was evaluated using six predefined
development questions, including five answerable questions
and one question intentionally excluded from the policy dataset.

| Metric | Result |
|---|---:|
| Total questions | 6 |
| Answerable questions | 5 |
| Unanswerable questions | 1 |
| Hit Rate@1 | 100% |
| Hit Rate@3 | 100% |
| MRR@3 | 1.0000 |
| Expected citation hit rate | 100% |
| Correct abstentions | 1/1 |

Retrieval metrics are calculated over answerable questions
using one expected primary policy section per question.

All six generated responses satisfied the predefined criteria
during manual review.

These results represent a small, controlled development
dataset. Broader evaluation would be required to establish
performance on unseen questions.

### Retrieval observations

| Question topic | Top retrieved section | Cosine similarity |
|---|---|---:|
| Vacation entitlement | Annual Leave | 0.5370 |
| Remote work | Work From Home Allowance | 0.6267 |
| Password reset | Password Reset Procedure | 0.6852 |
| VPN access | VPN Access Request Procedure | 0.7146 |
| Professional certifications | Professional Development Allowance | 0.4666 |
| International relocation | Professional Development Allowance | 0.4123 |

The certification question retrieved the correct supporting
section with a similarity score of 0.4666.

A fixed similarity threshold of 0.50 would have incorrectly
rejected this supported question.

The implementation therefore uses evidence-based answer
generation and validates returned source references.

### Incremental ingestion results

The ingestion pipeline was evaluated by modifying one section
of the remote work policy and repeating ingestion.

| Scenario | Embedded | Reused | Stored |
|---|---:|---:|---:|
| Initial ingestion | 49 | 0 | 49 |
| One modified section | 1 | 48 | 49 |
| Repeated unchanged ingestion | 0 | 49 | 49 |

The modified document required one new embedding, while
97.96% of existing embeddings were reused.

### Data quality improvement

Initial evaluation revealed that the remote work answer
correctly identified the weekly allowance but omitted
the manager approval requirement.

The approval condition was originally located in a separate
policy section.

The relevant document section was revised to make it
independently understandable.

After incremental ingestion, the generated answer included
the weekly allowance, approval requirement, business
conditions and advance notice period.

The observed improvement in answer completeness occurred
despite a small decrease in cosine similarity, highlighting
the importance of evaluating both retrieval and generation.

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

The policy dataset contains 49 structured Markdown sections
covering HR and IT topics.

Each section retains its original document title, filename,
section heading and department category for retrieval and
source attribution.

The dataset is designed for section-based chunking and
source-grounded policy retrieval.

## Employee data access through MCP

The application uses the Model Context Protocol (MCP) to
retrieve structured employee information from PostgreSQL.

The MCP server is implemented using FastMCP and communicates
with the application through STDIO using LangChain MCP Adapters.

### Available tools

| Tool | Purpose |
|---|---|
| `get_employee_info()` | Retrieve the current employee's department |
| `get_leave_balance()` | Retrieve remaining annual and sick leave |

### Architecture

```text
Application
    |
LangChain MCP Client
    |
STDIO
    |
FastMCP Server
    |
Psycopg
    |
PostgreSQL
```

### Employee identity and access control

- Employee identity is established by the application.
- Each MCP session receives its own employee identity.
- Employee IDs are excluded from model-controlled tool arguments.
- Database queries use parameterized SQL.
- PostgreSQL access uses a restricted application role.
- Tools return only the required employee information.
- Database failures return sanitized error messages.

Employee authentication is simulated using synthetic
employee identities for local demonstration.

### Running tests

Run the standard test suite using the configured Python
environment.

```powershell
python -m pytest -q
```

MCP integration tests require a running PostgreSQL container
with the synthetic seed data.

```powershell
docker compose up -d db
$env:RUN_MCP_INTEGRATION = "1"
python -m pytest tests/test_mcp_integration.py -v
Remove-Item Env:RUN_MCP_INTEGRATION
```

Integration tests cover employee lookups, session isolation,
attempted employee overrides, missing employee identities
and database unavailability.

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