# System Architecture

## 1. Purpose
This document describes the intended logical architecture of ImpactLens AI. It is a target architecture, not proof that every component has already been implemented.

## 2. Architecture layers
1. **Presentation layer:** React pages, forms, dashboards and report views.
2. **API layer:** FastAPI routes, request validation, authentication and authorization.
3. **Application layer:** research orchestration service, user services and report services.
4. **Agent layer:** LangGraph state graph and specialized agent nodes.
5. **Integration layer:** Gemini, Tavily and LangSmith adapters.
6. **Persistence layer:** MongoDB collections and LangGraph checkpointer storage.

## 3. Component responsibilities
| Component | Responsibility |
|---|---|
| React frontend | Collect user input and display permitted data |
| FastAPI | Expose APIs and validate requests |
| Auth/security | Verify passwords and JWTs |
| RBAC dependencies | Enforce role permissions |
| Research service | Start and manage research runs |
| LangGraph | Coordinate state and agent transitions |
| Gemini adapter | Encapsulate model calls |
| Tavily adapter | Encapsulate web search |
| Verifier | Assess evidence quality and gaps |
| MongoDB | Store users, research runs, reports and memory |
| LangSmith | Record traces when configured |

## 4. Logical architecture diagram
```mermaid
flowchart TB
    U[User: Admin / Analyst / Viewer] --> FE[React + Vite Frontend]
    FE -->|HTTPS + JWT| API[FastAPI API]
    API --> AUTH[Authentication]
    API --> RBAC[RBAC Authorization]
    RBAC --> SVC[Application Services]
    SVC --> LG[LangGraph Orchestrator]
    LG --> P[Planner]
    P --> R[Researcher]
    R --> V[Verifier]
    V --> A[Analyst]
    A --> REP[Reporter]
    R --> T[Tavily Search]
    P --> G[Gemini]
    V --> G
    A --> G
    REP --> G
    API --> DB[(MongoDB Atlas)]
    LG --> CP[(Graph Checkpointer)]
    SVC --> DB
    LG -. traces .-> LS[LangSmith]
```

## 5. Request lifecycle
1. Frontend sends a request to a FastAPI endpoint.
2. FastAPI validates the request schema.
3. Authentication dependency validates the bearer token.
4. RBAC dependency checks the user's role.
5. The application service starts the requested operation.
6. The graph executes and returns a structured result.
7. The service persists the run and report.
8. API returns a response; frontend renders it.

## 6. Suggested data boundaries
Keep integration-specific code behind adapters. Agent nodes should not independently create database clients or read raw environment variables. Configuration belongs in the settings layer; persistence belongs in repository/service modules.

## 7. Deployment topology
- Frontend: Vercel.
- Backend API: Render.
- Database: MongoDB Atlas.
- AI/search providers: external Gemini and Tavily APIs.
- Tracing: LangSmith, if enabled.

Production configuration must use HTTPS, restricted CORS, strong secrets, provider timeouts and appropriate database network access.

## 8. Reliability and security
- Set timeouts on external calls.
- Retry only transient failures, with a bounded attempt count.
- Never fabricate sources when search fails.
- Return a clear partial/failure status.
- Do not expose internal exception traces or secrets to clients.
- Enforce role permissions on backend routes.
- Add health/readiness checks that distinguish API health from database readiness.

## 9. Implementation note
Before calling this architecture complete, verify that each box maps to actual code, tests and configuration. Update the diagram if the implementation changes.
