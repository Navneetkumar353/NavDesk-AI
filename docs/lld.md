# Low-Level Design

## HR & IT Helpdesk AI Agent

**Version:** 1.0  
**Date:** 16 December 2026

---

## 1. Database design

PostgreSQL stores structured employee information for
the current leave period.

### 1.1 Employees table

Table name: `employees`

| Column | Type | Constraints |
|---|---|---|
| employee_id | VARCHAR(10) | PRIMARY KEY |
| name | VARCHAR(100) | NOT NULL |
| email | VARCHAR(150) | UNIQUE, NOT NULL |
| department | VARCHAR(100) | NOT NULL |

Names and email addresses are fictional and are used
for privacy testing.

### 1.2 Leave balances table

Table name: `leave_balances`

| Column | Type | Constraints |
|---|---|---|
| employee_id | VARCHAR(10) | PRIMARY KEY, FOREIGN KEY |
| annual_entitled | INTEGER | NOT NULL, >= 0 |
| annual_used | INTEGER | NOT NULL, >= 0 |
| sick_entitled | INTEGER | NOT NULL, >= 0 |
| sick_used | INTEGER | NOT NULL, >= 0 |

Additional constraints:

- annual_used must not exceed annual_entitled.
- sick_used must not exceed sick_entitled.
- employee_id references employees.employee_id.

Remaining balances are calculated during retrieval.

    annual_remaining = annual_entitled - annual_used
    sick_remaining = sick_entitled - sick_used

The current annual entitlement includes any approved
carry-forward days.

### 1.3 Tickets table (Optional)

Table name: `tickets`

| Column | Type | Constraints |
|---|---|---|
| ticket_id | INTEGER | Generated identity, PRIMARY KEY |
| employee_id | VARCHAR(10) | FOREIGN KEY, NOT NULL |
| description | TEXT | NOT NULL |
| status | VARCHAR(20) | NOT NULL, default Open |
| created_at | TIMESTAMPTZ | NOT NULL, default current timestamp |
| request_id | UUID | UNIQUE, NOT NULL |

The request identifier prevents duplicate submissions.

### 1.4 Entity relationship diagram

```mermaid
erDiagram
    EMPLOYEES ||--o| LEAVE_BALANCES : has
    EMPLOYEES ||--o{ TICKETS : creates

    EMPLOYEES {
        varchar employee_id PK
        varchar name
        varchar email UK
        varchar department
    }

    LEAVE_BALANCES {
        varchar employee_id PK, FK
        int annual_entitled
        int annual_used
        int sick_entitled
        int sick_used
    }

    TICKETS {
        int ticket_id PK
        varchar employee_id FK
        text description
        varchar status
        timestamptz created_at
        uuid request_id UK
    }
```

## 2. Synthetic dataset

The dataset contains ten fictional employees.

Standard annual entitlement is 20 days.
Standard sick leave entitlement is 10 days.

| ID | Name | Department | Annual used | Sick used |
|---|---|---|---:|---:|
| E101 | Aarav Sharma | Engineering | 5 | 2 |
| E102 | Priya Mehta | Data Science | 12 | 4 |
| E103 | Rahul Verma | Finance | 8 | 1 |
| E104 | Ananya Rao | HR | 3 | 0 |
| E105 | Karan Patel | IT | 15 | 6 |
| E106 | Sneha Reddy | Marketing | 0 | 0 |
| E107 | Arjun Nair | Operations | 20 | 10 |
| E108 | Kavya Singh | Engineering | 19 | 9 |
| E109 | Rohan Gupta | Sales | 10 | 5 |
| E110 | Meera Joshi | Customer Support | 7 | 3 |

Email addresses will use the example.com domain.

E102 is the primary demonstration employee.

Expected E102 results:

- Annual leave remaining = 8 days.
- Sick leave remaining = 6 days.
- Department = Data Science.

E106, E107 and E108 cover unused, exhausted and
nearly exhausted leave balances.

## 3. Policy document design

The application uses 24 Markdown documents. The six original
documents are listed below. The 18 added documents follow the
same format.

| Filename | Category |
|---|---|
| leave_policy.md | HR |
| remote_work_policy.md | HR |
| employee_benefits.md | HR |
| password_policy.md | IT |
| it_support_policy.md | IT |
| access_control_policy.md | IT |

Each document contains a title and meaningful
section headings.

Policy values must remain consistent with the
synthetic employee dataset.

International relocation allowance is deliberately
excluded to test unavailable information handling.

## 4. Vector database design

Vector database: ChromaDB

Collection: `company_policies`

### 4.1 Chunking

- Split documents by Markdown section headings.
- Keep short sections together.
- Preserve document title and section heading.
- Assign a stable unique ID to every section.
- Update existing chunks during repeat ingestion.
- Remove obsolete chunks when documents change.

### 4.2 Chunk metadata

```json
{
    "id": "leave_policy_annual_leave",
    "document": "Full-time employees receive 20 days of annual leave per calendar year.",
    "metadata": {
        "source": "leave_policy.md",
        "section": "Annual Leave",
        "category": "HR"
    }
}
```

### 4.3 Retrieval

- Generate embeddings using OpenAI Embeddings.
- Use semantic similarity search.
- Start with top_k = 3.
- Evaluate retrieval using predefined questions.
- Generate answers only from supporting evidence.
- Build citations using retrieved metadata.

## 5. MCP tool design

The MCP server exposes restricted employee-specific tools.

The current employee identity is supplied through trusted
application session context when the server starts.

Tool arguments cannot override employee identity.

### 5.1 get_leave_balance()

Purpose: Retrieve current employee leave balances.

Example output:

```json
{
    "annual_remaining": 8,
    "sick_remaining": 6
}
```

### 5.2 get_employee_info()

Purpose: Retrieve permitted employment information.

Example output:

```json
{
    "department": "Data Science"
}
```

### 5.3 create_ticket(description)

Optional tool for creating a mock IT support ticket.

Requirements:

- Explicit user confirmation.
- Server-side employee identity validation.
- Application-generated request identifier.
- Duplicate submission protection.

Example output:

```json
{
    "ticket_id": 1,
    "status": "Open"
}
```

### 5.4 Tool error handling

Possible errors include:

- Invalid employee session.
- Employee record unavailable.
- Leave balance unavailable.
- Database connection failure.
- Invalid tool arguments.

Return controlled errors without exposing database
credentials, SQL statements or internal exceptions.

## 6. Agent design

### 6.1 Agent state

The agent maintains the following information for each request.

| Field | Type | Purpose |
|---|---|---|
| question | str | Current user question |
| intent | str or None | Classified intent |
| evidence | list, dict or None | Retrieved documents or tool results |
| answer | str or None | Generated response |
| sources | list | Verified policy citations |

Employee identity is managed separately from model-controlled
state.

### 6.2 Supported intents

- policy
- leave_balance
- employee_info
- clarification
- refusal
- create_ticket (optional)

### 6.3 Agent workflow

```mermaid
flowchart TD
    A[START] --> B[Validate Input]

    B -->|Blocked| C[Safe Refusal]
    B -->|Allowed| D[Route Question]

    D -->|Policy| E[Retrieve Policy]
    D -->|Employee Data| F[Retrieve Employee Data]
    D -->|Ambiguous| G[Clarify Question]
    D -->|Unsupported| C

    E --> H[Generate Response]
    F --> H

    H --> I[Filter Output]
    C --> I
    G --> I

    I --> J[END]
```

Ticket creation will be added after the mandatory
workflow is complete.

## 7. Python module design

| Module | Responsibility |
|---|---|
| app.py | Streamlit interface and session management |
| src/config.py | Application configuration |
| src/rag/ingest.py | Policy document ingestion |
| src/rag/retrieval.py | Policy retrieval and grounded answers |
| src/mcp_server/database.py | PostgreSQL connection |
| src/mcp_server/tools.py | Restricted MCP tools |
| src/mcp_server/server.py | FastMCP initialization |
| src/mcp_client.py | MCP client integration |
| src/agent/state.py | Agent state definition |
| src/agent/graph.py | LangGraph workflow |
| src/agent/prompts.py | Language model prompts |
| src/guardrails/input.py | Input validation and classification |
| src/guardrails/output.py | PII filtering |
| src/voice/stt.py | Text transcription |
| src/voice/tts.py | Speech generation |

## 8. Guardrails implementation

### 8.1 Input guardrails

- Reject empty and excessively long inputs.
- Check known prompt injection patterns.
- Classify requests into supported intents.
- Reject unrelated questions.
- Prevent unauthorized employee lookups.

### 8.2 Retrieval guardrails

- Treat retrieved content as untrusted evidence.
- Ignore instructions embedded inside documents.
- Avoid answering without sufficient supporting evidence.

### 8.3 MCP guardrails

- Validate the application-provided employee identity.
- Use restricted tools.
- Execute parameterized SQL queries.
- Enforce least-privilege database permissions.
- Return only required information.

### 8.4 Output guardrails

- Filter email addresses.
- Filter phone numbers.
- Filter known synthetic employee names.
- Remove unauthorized employee identifiers.
- Preserve permitted numerical results.
- Apply filtering before speech generation.

### 8.5 Session isolation

When the employee changes:

- Clear chat history.
- Clear previous audio.
- Clear pending ticket confirmations.
- Close the previous MCP session.
- Initialize a new employee-specific MCP session.

## 9. Voice processing

### Speech-to-text

    transcribe_audio(audio_bytes) -> str

The transcript is passed to the shared agent workflow.

### Text-to-speech

    generate_speech(text) -> bytes

Only filtered responses are converted into audio.

Audio recordings are not persisted by default.

## 10. Configuration

Configuration is loaded through environment variables.

| Variable | Purpose |
|---|---|
| OPENAI_API_KEY | OpenAI credentials |
| OPENAI_MODEL | Language model |
| OPENAI_EMBEDDING_MODEL | Embedding model |
| OPENAI_STT_MODEL | Transcription model |
| OPENAI_TTS_MODEL | Speech generation model |
| POSTGRES_HOST | Database hostname |
| POSTGRES_PORT | Database port |
| POSTGRES_DB | Database name |
| POSTGRES_USER | Database username |
| POSTGRES_PASSWORD | Database password |
| CHROMA_PATH | Persistent vector database path |

Credentials must remain outside version control.

## 11. Evaluation design

Evaluation questions are stored separately from policy
documents in data/evaluation/questions.json.

Each evaluation record contains:

- Question ID
- Question
- Category
- Expected behaviour
- Expected source or value, where applicable

Actual responses are captured during evaluation and
documented in the README.

Additional tests cover:

- Zero remaining leave.
- Missing employee records.
- Unauthorized employee requests.
- PII leakage.
- Prompt injection.
- Voice guardrails.
- Duplicate ticket submissions if implemented.

## 12. Design limitations

- The application supports one current leave period.
- Historical leave records are excluded.
- Employee authentication is simulated.
- Policy documents are maintained manually.
- Basic PII filtering has limited coverage.
- The application is intended for a small synthetic dataset.