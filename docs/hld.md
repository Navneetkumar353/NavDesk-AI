# High-Level Design

## HR & IT Helpdesk AI Agent

**Version:** 1.0  
**Date:** 16 December 2026

---

## 1. Overview

The HR & IT Helpdesk AI Agent provides a conversational
interface for employees to access company policies and
authorized employee-specific information.

The application uses a single LangGraph agent to coordinate
policy retrieval, employee data access and response generation.

Both text and voice interactions share the same agent
workflow and guardrails.

## 2. System architecture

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
    G -->|Ambiguous| U[Clarification]

    I --> K[(ChromaDB)]

    L[HR and IT Policies] --> M[Document Ingestion]
    M --> K

    J --> N[FastMCP Server]
    N --> O[(PostgreSQL)]

    K -->|Policy Evidence| P[Response Generation]
    O -->|Records| N
    N -->|Authorized Result| J
    J -->|Tool Result| P

    P --> Q[Output Guardrails]
    H --> Q
    U --> Q

    Q --> R[Text Response]
    Q --> S[Text to Speech]

    R --> T[Employee]
    S --> T
```

## 3. System components

| Component | Technology | Responsibility |
|---|---|---|
| User interface | Streamlit | Chat and voice interaction |
| Speech-to-text | OpenAI Whisper | Audio transcription |
| Input guardrails | Python, Regex, LLM | Input validation and classification |
| Agent | LangGraph | Intent routing and tool execution |
| Language model | OpenAI | Language understanding and generation |
| RAG pipeline | Python, OpenAI Embeddings | Policy retrieval |
| Vector database | ChromaDB | Store and retrieve document embeddings |
| MCP client | LangChain MCP Adapters | Connect the agent to MCP tools |
| MCP server | FastMCP | Expose authorized employee tools |
| Database driver | Psycopg | PostgreSQL connectivity |
| Relational database | PostgreSQL | Store structured employee data |
| Output guardrails | Python, Regex | Sensitive information filtering |
| Text-to-speech | OpenAI TTS | Audio response generation |

## 4. Data architecture

### 4.1 Unstructured data

Six fictional HR and IT policy documents are stored
as Markdown files.

Documents are divided into meaningful sections,
converted into embeddings and stored in ChromaDB.

Each section retains its source filename and heading
for citation generation.

### 4.2 Structured data

PostgreSQL stores synthetic employee information.

Required tables:

- employees
- leave_balances

Optional table:

- tickets

Employee information is accessed through restricted
MCP tools.

## 5. Application workflows

### 5.1 Document ingestion

1. Load HR and IT policy documents.
2. Split documents into meaningful sections.
3. Attach source metadata.
4. Generate document embeddings.
5. Store embeddings and content in ChromaDB.

Ingestion runs when documents are added or updated.

### 5.2 Policy retrieval

1. Receive an employee question.
2. Validate the input.
3. Identify the policy retrieval intent.
4. Generate the query embedding.
5. Retrieve relevant policy sections.
6. Generate an answer using retrieved evidence.
7. Attach verified source citations.
8. Apply output guardrails.
9. Display the final response.

If supporting information is unavailable, the agent
acknowledges the missing information.

### 5.3 Employee information retrieval

1. Receive an employee question.
2. Validate the input.
3. Identify the employee information intent.
4. Select the appropriate MCP tool.
5. Validate the current employee identity.
6. Execute a parameterized database query.
7. Return the authorized result.
8. Format the response.
9. Apply output guardrails.
10. Display the final response.

### 5.4 Voice interaction

1. Record employee audio.
2. Convert audio into text.
3. Process the transcript through the shared agent workflow.
4. Apply output guardrails.
5. Convert the filtered response into speech.
6. Display the text and provide audio playback.

### 5.5 Ticket creation (Optional)

1. Identify a support ticket request.
2. Collect the issue description.
3. Display a proposed ticket summary.
4. Request explicit confirmation.
5. Execute the create_ticket MCP tool.
6. Save the ticket in PostgreSQL.
7. Return the ticket identifier.

## 6. Security architecture

The application uses layered security controls.

### Input layer

- Validate input length and content.
- Detect prompt injection attempts.
- Restrict requests to supported HR and IT topics.

### Agent layer

- Restrict available tools.
- Treat retrieved documents as untrusted evidence.
- Avoid generating unsupported answers.

### Database layer

- Enforce employee access restrictions in the MCP server.
- Obtain employee identity from the application session.
- Prevent the LLM from selecting another employee identity.
- Use parameterized SQL queries.
- Apply least-privilege database permissions.

### Output layer

- Retrieve only required data.
- Filter sensitive information from responses.
- Apply filtering before audio generation.

## 7. Error handling

| Scenario | Expected behaviour |
|---|---|
| Missing policy information | Acknowledge unavailable information |
| Database unavailable | Display a temporary service error |
| Unauthorized employee request | Deny access |
| Prompt injection | Return a safe refusal |
| Unrelated question | Explain the supported domain |
| Ambiguous question | Request clarification |
| Transcription failure | Request another recording |
| Speech generation failure | Display the text response |

## 8. Deployment architecture

The application runs locally using Docker Compose.

Planned services:

- Application service
- PostgreSQL service

The application service contains:

- Streamlit
- LangGraph agent
- RAG pipeline
- MCP client
- FastMCP server subprocess
- Guardrails
- Voice processing

FastMCP communicates with the client using standard
input and output (stdio).

ChromaDB uses persistent local storage.

PostgreSQL uses a persistent Docker volume.

OpenAI APIs provide language model inference,
embeddings, speech-to-text and text-to-speech.

API credentials are managed through environment variables.

## 9. Architectural decisions

| Decision | Reason |
|---|---|
| Single agent | Simple orchestration and debugging |
| LangGraph | Explicit workflow and tool routing |
| ChromaDB | Lightweight semantic retrieval |
| PostgreSQL | Accurate structured data retrieval |
| MCP | Standardized tool communication |
| Streamlit | Rapid Python-based UI development |
| Shared voice and text workflow | Consistent guardrail enforcement |
| Synthetic data | Privacy and predictable evaluation |
| Docker Compose | Reproducible local deployment |
| API-based models | Avoid local model hosting requirements |

## 10. Limitations

- Employee identities are simulated.
- The application requires internet connectivity for AI APIs.
- The dataset is intentionally small.
- Voice interaction uses recording and playback.
- Guardrails reduce risk but cannot guarantee complete protection.
- The application is designed for local demonstration.