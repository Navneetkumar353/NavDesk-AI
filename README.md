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
- PostgreSQL database schema and synthetic employee records.
- Docker Compose database configuration.
- Restricted application database permissions.
- Markdown document loading and validation.
- Heading-based document chunking.
- OpenAI embedding generation.
- Persistent ChromaDB vector storage.
- Incremental document ingestion.
- Semantic policy retrieval.
- Grounded answer generation with verified citations.
- Missing policy information handling.
- Standalone RAG evaluation pipeline.
- FastMCP server and LangChain MCP client integration.
- Employee-scoped MCP sessions.
- Personal leave balance and department retrieval.
- Structured LLM intent classification using Pydantic.
- LangGraph workflow orchestration.
- Conditional routing across five supported intents.
- Clarification and refusal responses.
- Controlled service failure handling.
- End-to-end agent evaluation and latency measurement.
- Automated unit and integration tests.

### Upcoming

- Additional input and output guardrails.
- Prompt injection protection.
- Personally identifiable information filtering.
- Streamlit user interface.
- Voice input and output.
- Optional mock support ticket creation.
- Application containerization and final evaluation.

## Project features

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

## LangGraph agent orchestration

The helpdesk uses a single LangGraph workflow to classify
employee questions and route them to the appropriate
information source.

The agent combines retrieval-augmented generation for
company policies with MCP-based access to employee records.

### Supported intents

| Intent | Responsibility |
|---|---|
| `policy` | Retrieve and answer HR and IT policy questions |
| `leave_balance` | Retrieve the current employee's leave balance |
| `employee_info` | Retrieve the current employee's department |
| `clarification` | Request additional information for unclear questions |
| `refusal` | Decline unsupported or unauthorized requests |

### Agent workflow

```mermaid
flowchart TD
    A([START]) --> B[Classify Question]

    B -->|Policy| C[Policy Retrieval]
    B -->|Leave Balance| D[Employee Lookup]
    B -->|Employee Information| D
    B -->|Clarification| E[Request Clarification]
    B -->|Refusal| F[Decline Request]
    B -->|Classification Failure| G[Safe Error Response]

    C --> H[ChromaDB]
    H --> I[Grounded Answer with Citations]

    D --> J[MCP Client]
    J --> K[FastMCP Server]
    K --> L[PostgreSQL]
    L --> M[Format Employee Response]

    I --> N([END])
    M --> N
    E --> N
    F --> N
    G --> N
```

### Agent components

| File | Responsibility |
|---|---|
| `src/agent/state.py` | Define graph state and runtime context |
| `src/agent/prompts.py` | Define intent classification instructions |
| `src/agent/nodes.py` | Implement individual workflow operations |
| `src/agent/graph.py` | Define conditional routing and execute the graph |
| `src/guardrails/input.py` | Validate questions and classify employee intent |
| `src/mcp_client.py` | Establish employee-scoped MCP sessions |

### State management

Each agent execution maintains the following information.

| Field | Description |
|---|---|
| `question` | Original employee question |
| `intent` | Validated classification result |
| `evidence` | Retrieved policy sections or employee records |
| `answer` | Generated or formatted response |
| `sources` | Verified policy references |
| `error` | Optional controlled service failure identifier |

The employee identity is supplied separately through
LangGraph runtime context.

The application supplies the employee identity when
establishing an MCP session. Employee lookup tools expose
no employee ID argument to the language model.

### Response generation

Policy questions use semantic retrieval and grounded
language model generation with supporting citations.

Personal employee information is retrieved through MCP
and formatted directly using Python. This avoids sending
retrieved employee records to the language model for
additional answer generation.

Clarification and refusal responses use predefined messages.

### Failure handling

The application distinguishes between the following outcomes.

- Successful information retrieval.
- Insufficient supporting policy evidence.
- Missing employee records.
- Classification service failures.
- Policy retrieval and generation failures.
- Employee data service failures.

Technical service failures return controlled messages
without exposing raw database or model exceptions in
the handled failure paths.

### Running the text-based agent

Ensure that the environment variables are configured,
the policy documents have been ingested and PostgreSQL
is running.

```powershell
docker compose up -d db
```

Example Python usage:

```python
import asyncio

from src.agent.graph import run_agent


async def main():

    result = await run_agent(
        question="What is my remaining leave balance?",
        employee_id="E102",
    )

    print(result["answer"])


asyncio.run(main())
```

Expected response for the synthetic E102 employee:

```text
You have 8 days of annual leave and 6 days of sick leave remaining.
```

The employee identity is simulated for local demonstration.
Production deployment would require authenticated employee
sessions and authorization controls.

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

## Agent evaluation

The end-to-end evaluation uses a reusable dataset of
synthetic employee questions covering the major supported
workflows.

### Evaluation files

| File | Purpose |
|---|---|
| `data/evaluation/rag_questions.json` | Standalone RAG evaluation cases |
| `data/evaluation/agent_questions.json` | End-to-end agent evaluation cases |
| `evaluate_rag.py` | Retrieval and grounded generation evaluation |
| `evaluate_agent.py` | Agent routing, response and latency evaluation |

### Evaluation coverage

- General company policy questions.
- Personal annual and sick leave balances.
- Employees with zero remaining leave.
- Employee department information.
- Ambiguous employee questions.
- Unauthorized employee information requests.
- Unsupported company policies.

### Evaluation metrics

| Metric | Description |
|---|---|
| Routing accuracy | Proportion of questions assigned the expected intent |
| Answer check pass rate | Proportion satisfying expected response facts |
| Citation check pass rate | Proportion satisfying expected citation checks |
| Correct abstentions | Unsupported policy questions handled correctly |
| Overall pass rate | Proportion passing routing, answer and citation checks |
| Response latency | End-to-end agent execution time |

### Running the evaluation

Start PostgreSQL and verify that the policy collection
has been populated.

```powershell
docker compose up -d db

python evaluate_agent.py
```

The evaluation makes real OpenAI API requests and may
incur usage charges.

### Evaluation limitations

The current dataset is a small development evaluation set.
Results describe performance on these specific scenarios.

Answer checks use expected phrases and controlled fallback
responses. Semantically valid answers with different wording
may require manual review.

Citation checks verify expected supporting references and
the absence of citations where appropriate. They do not
independently verify every factual claim.

Model responses and execution latency may vary between runs.

### Agent evaluation results

The following results were measured using the revised
10-question synthetic evaluation dataset.

| Metric | Result |
|---|---:|
| Total evaluation questions | 10 |
| Execution failures | 0 |
| Routing accuracy | 100.00% |
| Answer check pass rate | 100.00% |
| Citation check pass rate | 100.00% |
| Correct abstentions | 1/1 |
| Overall pass rate | 100.00% |
| Average response latency | 4.38 seconds |
| Minimum response latency | 0.84 seconds |
| Maximum response latency | 8.59 seconds |

The evaluation was conducted using the local development
environment with PostgreSQL running through Docker Compose
and ChromaDB using persistent local storage.

## Automated testing

The project uses pytest for unit and integration testing.

### Standard tests

```powershell
python -m pytest -q
```

### Integration tests

PostgreSQL must be available with the synthetic seed data.

```powershell
docker compose up -d db

$env:RUN_MCP_INTEGRATION = "1"

python -m pytest -q

Remove-Item Env:RUN_MCP_INTEGRATION
```

### Current test results

| Test category | Result |
|---|---:|
| Standard tests | 99 passed |
| MCP integration tests | 5 passed |
| Complete test suite | 104 passed |

The automated tests cover document processing, retrieval,
structured output validation, database connectivity,
employee identity isolation, MCP communication, graph
routing, controlled service failures and evaluation logic.

Automated unit tests use mocked model responses to avoid
unnecessary API usage.

A known third-party ChromaDB deprecation warning is present
in the Python 3.14 development environment.