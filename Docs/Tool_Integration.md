# External Tool Integration

## 1. Purpose
This document describes how ImpactLens AI will connect to Gemini, Tavily and LangSmith.

## 2. Google Gemini
**Purpose:** language-model reasoning, planning, evidence assessment, analysis and report drafting.

Expected configuration:
- `GOOGLE_API_KEY`
- selected model name
- request timeout and generation settings

Implementation guidance:
- Keep provider calls behind a service/adapter.
- Use structured output where possible.
- Validate model output before using it in graph state.
- Handle rate limits, timeouts and malformed output.
- Never expose the API key to the frontend or commit it.

## 3. Tavily
**Purpose:** external web search for research evidence.

Expected configuration:
- `TAVILY_API_KEY`
- search depth and result limits
- timeout and retry policy

Preserve source metadata such as title, URL, snippet/content supplied by the provider and retrieval timestamp. Do not create citations for sources that were not actually returned or inspected.

## 4. LangSmith
**Purpose:** tracing and debugging of LangChain/LangGraph execution.

Expected configuration:
- `LANGSMITH_TRACING`
- `LANGSMITH_API_KEY`
- `LANGSMITH_PROJECT`

Enable tracing only when configured and permitted. Avoid including secrets or unnecessary personal information in trace metadata.

## 5. Integration architecture
```mermaid
flowchart LR
    AG[Agent Nodes] --> AD[Provider Adapters]
    AD --> GM[Gemini API]
    AD --> TV[Tavily API]
    AG -. execution traces .-> LS[LangSmith]
    CFG[Application Settings] --> AD
    CFG --> LS
```

## 6. Failure handling
| Failure | Handling |
|---|---|
| Invalid API key | Fail clearly; do not retry indefinitely |
| Rate limit | Bounded retry/backoff if appropriate |
| Network timeout | Bounded retry for transient failures |
| Empty search results | Mark evidence unavailable/insufficient |
| Invalid model output | Validate, optionally retry, otherwise fail safely |
| Provider outage | Return partial/failed status; never fabricate evidence |

## 7. Local development
Use `.env` for local secrets and `.env.example` for placeholders only. Confirm required settings at startup without printing their values.

## 8. Verification checklist
- Provider key is read from environment.
- Key is never sent to browser code.
- Provider call has a timeout.
- Success and failure paths are tested.
- Source metadata is retained.
- Missing configuration produces a clear, safe error.
- LangSmith traces appear when tracing is enabled.

## 9. Status
Configuration fields exist in the current settings layer. Runtime Gemini, Tavily and LangSmith calls must be implemented and tested before marking integrations complete.
