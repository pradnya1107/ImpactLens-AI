# Multi-Agent Architecture

## 1. Purpose
ImpactLens AI uses five specialized agents to divide a research task into manageable stages. LangGraph is intended to coordinate the agents through shared state and explicit transitions.

## 2. Agent responsibilities

### 2.1 Planner Agent
**Input:** User research question and permitted conversation context.  
**Responsibilities:**
- Interpret the question.
- Identify scope and sub-questions.
- Produce a sequence of research steps.
- Identify information requirements and constraints.

**Output:** Structured research plan.

### 2.2 Researcher Agent
**Input:** Research plan.  
**Responsibilities:**
- Search using the configured Tavily integration.
- Collect relevant result titles, URLs, snippets and available metadata.
- Deduplicate results.
- Associate evidence with research sub-questions.

**Output:** Evidence candidates with source metadata.

### 2.3 Verifier Agent
**Input:** Evidence candidates.  
**Responsibilities:**
- Check whether each claim is supported by the supplied source material.
- Identify missing, weak or conflicting evidence.
- Mark unsupported statements.
- Preserve source references and uncertainty.

**Output:** Verified evidence set and verification notes.

The verifier must not claim to have independently validated a source if it only received a search snippet. Where full source content is unavailable, label the limitation.

### 2.4 Analyst Agent
**Input:** Verified evidence and research question.  
**Responsibilities:**
- Compare findings.
- Identify patterns, implications and limitations.
- Separate evidence from interpretation.
- Highlight contradictions and unanswered questions.

**Output:** Structured analysis.

### 2.5 Reporter Agent
**Input:** Plan, evidence, verification notes and analysis.  
**Responsibilities:**
- Produce a readable report.
- Include citations/links derived from collected source metadata.
- Include limitations and uncertainty.
- Avoid inventing references or facts.

**Output:** Final research report.

## 3. Shared graph state
A suggested typed state may contain:
- `thread_id`: conversation/workflow thread identifier.
- `user_id`: authenticated owner.
- `question`: original research question.
- `plan`: planner output.
- `search_queries`: approved queries.
- `sources`: collected source records.
- `verified_evidence`: evidence assessment results.
- `analysis`: analytical findings.
- `report`: final report.
- `errors`: structured errors and retry information.
- `status`: queued, running, completed, partial or failed.

Do not store secrets or raw authentication tokens in graph state.

## 4. Agent interaction
```mermaid
flowchart TD
    START([Start]) --> P[Planner Agent]
    P --> R[Researcher Agent]
    R --> V[Verifier Agent]
    V --> D{Evidence sufficient?}
    D -->|No, retry permitted| R
    D -->|Yes or retry limit reached| A[Analyst Agent]
    A --> RP[Reporter Agent]
    RP --> END([End])
```

The retry loop must be bounded. If evidence remains insufficient after the configured limit, the report must say so.

## 5. Design principles
- Each node has one clear responsibility.
- Nodes communicate through typed shared state.
- External services are accessed through adapters.
- Errors are represented in state, not silently swallowed.
- Retry limits prevent infinite loops.
- Sources remain traceable through the final report.
- Human review remains possible for important decisions.

## 6. Failure behavior
| Failure | Expected behavior |
|---|---|
| Planner model failure | Retry a bounded number of times, then mark failed |
| Search provider failure | Retry transient errors; otherwise mark search unavailable |
| No useful sources | Continue only if policy allows; report insufficient evidence |
| Verifier identifies gaps | Retry research within limit or mark gaps |
| Reporter failure | Retry generation; do not fabricate a completed report |
| Database write failure | Return a persistence error and log safely |

## 7. Implementation status
The five-agent design is documented as the target architecture. Do not claim the agents are operational until graph nodes, graph compilation, provider calls and tests have been implemented.
