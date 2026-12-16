# HR & IT Helpdesk AI Agent

An AI-powered HR and IT helpdesk application designed to
answer company policy questions and retrieve authorized
employee information through text and voice interactions.

## Project status

Under development.

The initial architecture, database design, project structure
and Python testing environment have been prepared.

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