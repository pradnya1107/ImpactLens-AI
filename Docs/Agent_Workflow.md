# Agent Workflow

## 1. Overview
This document defines the intended execution sequence for one research run.

## 2. Workflow stages
1. **Request validation:** Validate question length, required fields and user access.
2. **Initialize state:** Create a workflow state and thread identifier.
3. **Planning:** Generate research sub-questions and search strategy.
4. **Research:** Execute search queries and collect source metadata.
5. **Verification:** Assess evidence coverage, relevance and contradictions.
6. **Conditional routing:** If evidence gaps are recoverable and retry budget remains, return to research. Otherwise proceed with limitations recorded.
7. **Analysis:** Synthesize verified findings.
8. **Reporting:** Create a structured report with source references and limitations.
9. **Persistence:** Save run metadata, report and permitted memory.
10. **Response:** Return run status and report data to the authorized client.

## 3. Sequence diagram
```mermaid
sequenceDiagram
    actor User
    participant UI as React UI
    participant API as FastAPI
    participant Graph as LangGraph
    participant Search as Tavily
    participant LLM as Gemini
    participant DB as MongoDB

    User->>UI: Submit research question
    UI->>API: POST research request + JWT
    API->>API: Authenticate and authorize
    API->>Graph: Start graph with state/thread
    Graph->>LLM: Plan research
    LLM-->>Graph: Research plan
    Graph->>Search: Execute search queries
    Search-->>Graph: Search results
    Graph->>LLM: Assess evidence
    LLM-->>Graph: Verification notes
    Graph->>LLM: Analyse findings
    LLM-->>Graph: Analysis
    Graph->>LLM: Generate report
    LLM-->>Graph: Report
    Graph->>DB: Persist run/report/memory
    Graph-->>API: Result and status
    API-->>UI: Research response
    UI-->>User: Display report
```

## 4. Conditional routing
The verifier should produce structured fields such as:
- `evidence_sufficient`
- `missing_topics`
- `conflicting_claims`
- `retry_reason`

A routing function checks the retry counter and evidence status. The retry count must have a maximum. On exhaustion, the graph continues only if the product policy permits a partial report; the report must clearly state the evidence gaps.

## 5. State lifecycle
```mermaid
stateDiagram-v2
    [*] --> Initialized
    Initialized --> Planning
    Planning --> Researching
    Researching --> Verifying
    Verifying --> Researching: Retry allowed
    Verifying --> Analysing: Sufficient or retry exhausted
    Analysing --> Reporting
    Reporting --> Completed
    Planning --> Failed: Unrecoverable error
    Researching --> Partial: Search unavailable
    Verifying --> Partial: Evidence insufficient
    Reporting --> Failed: Report generation failed
    Completed --> [*]
    Partial --> [*]
    Failed --> [*]
```

## 6. Error and fallback policy
- Use explicit connection and request timeouts.
- Retry only transient errors (for example, temporary rate limits or network failures), with bounded exponential backoff.
- Do not retry invalid credentials or malformed requests indefinitely.
- If Tavily is unavailable, do not invent search results or citations.
- If Gemini is unavailable, return a clear failed/partial status rather than pretending the report was generated.
- Preserve safe error codes and correlation identifiers; do not expose secrets or stack traces.

## 7. Idempotency and persistence
Assign each run a unique identifier. Consider an idempotency key for client retries so a repeated HTTP request does not unintentionally create duplicate runs. Persist status transitions so the UI can distinguish queued, running, completed, partial and failed runs.

## 8. Testing scenarios
- Normal successful run.
- Empty or invalid question.
- Search returns no results.
- Search provider timeout.
- Model rate limit.
- Verifier requests one retry.
- Retry budget exhausted.
- Database persistence failure.
- User attempts a role-forbidden request.
