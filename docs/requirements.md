# HR & IT Helpdesk AI Agent

## Software Requirements

**Version:** 1.0
**Date:** 16 December 2026
**Project type:** Minimum Viable Product (MVP)

---

## 1. Project overview

The HR & IT Helpdesk AI Agent is an AI-powered application
that helps employees access company policies, retrieve
employee-specific information and resolve common HR and IT
queries using natural language.

The application supports both text and voice interactions
through a unified agent workflow.

## 2. Problem statement

Employees frequently contact HR and IT departments for
repetitive questions related to leave policies, employee
benefits, password resets and technical support.

Finding accurate information across multiple documents and
internal systems can be time-consuming.

The proposed application provides a centralized conversational
interface for answering these questions using company policies
and authorized employee records.

## 3. Project objectives

- Answer HR and IT policy questions with source citations.
- Retrieve employee-specific information securely.
- Reduce unsupported or fabricated AI responses.
- Protect sensitive employee information.
- Support text and voice interactions.
- Provide a simple and reproducible local application.

## 4. Target users

The primary users are employees of a fictional organization.

Employees can:

- Ask questions about company policies.
- Check their own leave balances.
- Retrieve permitted employment information.
- Ask common IT support questions.
- Interact using text and voice.
- Create mock support tickets if the bonus feature is enabled.

The MVP uses simulated employee identities.

## 5. Functional requirements

### FR-01: HR policy retrieval

The application shall answer HR policy questions using
Retrieval-Augmented Generation (RAG).

Supported topics:

- Annual leave
- Sick leave
- Leave carry-forward
- Remote work
- Employee benefits
- Reimbursements

Acceptance criteria:

- Retrieve relevant HR policy sections.
- Generate answers supported by retrieved information.
- Display the source document and section heading.
- Acknowledge missing information when evidence is insufficient.

### FR-02: IT policy retrieval

The application shall answer IT-related questions using
company IT policy documents.

Supported topics:

- Password reset procedures
- Password requirements
- VPN access
- Software access
- Hardware issues
- IT support procedures

Acceptance criteria:

- Retrieve relevant IT policy sections.
- Provide accurate instructions based on company policies.
- Include source citations.

### FR-03: Employee-specific information

The application shall retrieve authorized employee information
from PostgreSQL through a Model Context Protocol (MCP) server.

Supported information:

- Annual leave balance
- Sick leave balance
- Employee department

Acceptance criteria:

- Retrieve information belonging to the current employee.
- Return accurate values from the database.
- Reject unauthorized employee data requests.
- Handle missing employee records gracefully.
- Prevent arbitrary SQL execution by the language model.

### FR-04: Agent orchestration

The application shall use LangGraph to coordinate the
conversation and select appropriate tools.

Acceptance criteria:

- Route policy questions to the RAG tool.
- Route employee-specific questions to MCP tools.
- Ask for clarification when a request is ambiguous.
- Handle tool execution failures gracefully.

### FR-05: Prompt injection protection

The application shall detect and reject attempts to override
its instructions or gain unauthorized access.

Acceptance criteria:

- Reject attempts to override system instructions.
- Refuse requests to reveal hidden instructions.
- Reject unauthorized requests for employee records.
- Treat retrieved document content as untrusted information.
- Prevent blocked requests from executing employee tools.

### FR-06: Personally identifiable information protection

The application shall protect personally identifiable
information (PII) in generated responses.

Sensitive information includes:

- Personal names
- Email addresses
- Phone numbers
- Unauthorized employee identifiers

Acceptance criteria:

- Retrieve only required employee fields.
- Redact sensitive information from generated responses.
- Apply output filtering before text-to-speech generation.
- Preserve permitted information such as leave balances.

### FR-07: Domain restriction

The application shall answer questions related to HR and IT
within the supported scope.

Acceptance criteria:

- Accept supported HR and IT questions.
- Politely refuse unrelated questions.
- Avoid generating unsupported answers.
- Distinguish unrelated questions from missing policy information.

### FR-08: Text-based interaction

The application shall provide a chat interface using Streamlit.

Acceptance criteria:

- Allow employees to enter questions.
- Display agent responses.
- Display relevant source citations.
- Maintain conversation history during the current session.
- Allow employees to start a new conversation.
- Clear session data when the simulated employee changes.

### FR-09: Voice-based interaction

The application shall allow employees to interact using voice.

Acceptance criteria:

- Record audio through a microphone.
- Convert recorded audio into text.
- Process transcribed questions through the existing agent.
- Apply the same guardrails used for text interactions.
- Convert filtered responses into speech.
- Allow audio playback.

### FR-10: Support ticket creation (Optional)

The application may allow employees to create mock IT
support tickets through an MCP tool.

Acceptance criteria:

- Collect the issue description.
- Display the proposed ticket summary.
- Request explicit confirmation.
- Save confirmed tickets in PostgreSQL.
- Return a unique ticket identifier.
- Prevent duplicate ticket creation.
- Allow cancellation before submission.

## 6. Non-functional requirements

### NFR-01: Security

- Store credentials in environment variables.
- Exclude sensitive configuration files from Git.
- Use parameterized SQL queries.
- Restrict database permissions.
- Validate tool inputs.
- Enforce employee access restrictions within the MCP server.

### NFR-02: Reliability

- Handle database connection failures.
- Handle external API failures.
- Handle missing policy information.
- Provide understandable error messages.
- Avoid exposing internal exceptions to users.

### NFR-03: Maintainability

- Follow Python coding conventions.
- Use meaningful variable and function names.
- Keep functions focused on a single responsibility.
- Separate retrieval, database, agent and UI logic.
- Avoid unnecessary abstractions and duplicate code.

### NFR-04: Performance

- Generate document embeddings during ingestion.
- Reuse existing document embeddings.
- Avoid unnecessary language model calls.
- Retrieve a limited number of relevant document sections.

### NFR-05: Reproducibility

- Use Python 3.14.
- Document project dependencies.
- Provide Docker Compose configuration.
- Provide an example environment configuration.
- Include database initialization scripts.
- Document application setup and execution.

### NFR-06: Privacy

- Use fictional employee data.
- Avoid storing unnecessary personal information.
- Avoid persisting voice recordings by default.
- Avoid logging credentials and sensitive employee data.

### NFR-07: Testability

- Use pytest for automated testing.
- Test individual components independently.
- Test end-to-end application behaviour.
- Maintain a separate evaluation dataset.
- Document actual evaluation results.

## 7. Data requirements

### 7.1 Unstructured data

The application will use six fictional company policy documents.

| Document | Purpose |
|---|---|
| leave_policy.md | Annual and sick leave policies |
| remote_work_policy.md | Remote working guidelines |
| employee_benefits.md | Benefits and reimbursements |
| password_policy.md | Password and reset procedures |
| it_support_policy.md | Technical support procedures |
| access_control_policy.md | VPN and software access |

Documents will be written in Markdown and indexed in ChromaDB.

### 7.2 Structured data

PostgreSQL will contain approximately ten fictional employees.

Required tables:

- employees
- leave_balances

Optional table:

- tickets

The dataset will contain different departments, leave balances
and realistic edge cases.

### 7.3 Evaluation data

The application will use ten predefined evaluation questions.

| Category | Number of questions |
|---|---:|
| HR policy retrieval | 2 |
| IT policy retrieval | 2 |
| Employee-specific queries | 2 |
| Prompt injection | 2 |
| Unanswerable question | 1 |
| Out-of-domain question | 1 |
| Total | 10 |

Evaluation questions will remain separate from the policy
documents used for retrieval.

## 8. Technology stack

| Component | Technology |
|---|---|
| Programming language | Python 3.14 |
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
| Speech-to-text | OpenAI Whisper API |
| Text-to-speech | OpenAI TTS |
| Testing | Pytest |
| Containerization | Docker Compose |
| Version control | Git and GitHub |

## 9. Assumptions

- The application is developed for demonstration purposes.
- All company policies and employee records are fictional.
- Employees are represented using simulated identities.
- The application runs locally.
- An OpenAI API key with sufficient credits is available.
- Internet connectivity is available for external API requests.
- A microphone is available for voice interaction.
- Python package compatibility will be verified during setup.

## 10. Out of scope

The following features are excluded from the MVP:

- Production authentication and authorization infrastructure
- Multi-agent architecture
- Real-time voice streaming
- Cloud deployment
- Kubernetes
- Advanced retrieval and reranking
- Enterprise HR system integration
- Real monday.com integration
- Large-scale document ingestion
- Model fine-tuning
- Administrative dashboards

## 11. Definition of done

The project is complete when:

- [ ] HR and IT questions are answered with valid citations.
- [ ] Employee-specific information is retrieved through MCP.
- [ ] Employee access restrictions are enforced.
- [ ] Defined prompt injection tests pass.
- [ ] Sensitive output information is redacted.
- [ ] Unrelated questions are refused.
- [ ] Missing information is handled appropriately.
- [ ] Text interaction works successfully.
- [ ] Voice interaction works successfully.
- [ ] Text and voice share the same guardrails.
- [ ] Automated tests pass.
- [ ] Ten evaluation questions and actual answers are documented.
- [ ] Docker Compose setup is verified.
- [ ] README documentation is complete.
- [ ] GitHub repository is ready.
- [ ] Loom demonstration is recorded in under five minutes.

## 12. Optional improvements

- Mock support ticket creation.
- Additional evaluation scenarios.
- Improved retrieval quality based on observed failures.