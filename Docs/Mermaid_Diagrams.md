# Mermaid Diagrams

This file collects the main design diagrams for ImpactLens AI. Diagrams describe the intended system and must be updated when implementation changes.

## 1. System context
```mermaid
flowchart TB
    Admin[Admin] --> App[ImpactLens AI]
    Analyst[Analyst] --> App
    Viewer[Viewer] --> App
    App --> Mongo[(MongoDB Atlas)]
    App --> Gemini[Google Gemini]
    App --> Tavily[Tavily Search]
    App -. traces .-> LangSmith[LangSmith]
```

## 2. System architecture
```mermaid
flowchart TB
    FE[React + Vite] --> API[FastAPI]
    API --> AUTH[JWT Authentication]
    API --> RBAC[RBAC]
    API --> SERVICE[Application Services]
    SERVICE --> GRAPH[LangGraph]
    GRAPH --> PLANNER[Planner]
    PLANNER --> RESEARCHER[Researcher]
    RESEARCHER --> VERIFIER[Verifier]
    VERIFIER --> ANALYST[Analyst]
    ANALYST --> REPORTER[Reporter]
    RESEARCHER --> TAVILY[Tavily]
    GRAPH --> GEMINI[Gemini]
    API --> DB[(MongoDB)]
    GRAPH --> CHECKPOINT[(Graph Checkpointer)]
    GRAPH -. traces .-> LS[LangSmith]
```

## 3. Agent workflow
```mermaid
flowchart TD
    S([Start]) --> P[Planner]
    P --> R[Researcher]
    R --> V[Verifier]
    V --> D{Evidence sufficient?}
    D -->|No and retries remain| R
    D -->|Yes or retry limit reached| A[Analyst]
    A --> RP[Reporter]
    RP --> E([End])
```

## 4. Authentication and authorization
```mermaid
flowchart TD
    REQ[Protected request] --> TOKEN{Bearer token?}
    TOKEN -->|No| U401[401]
    TOKEN -->|Yes| VERIFY[Verify signature and expiry]
    VERIFY -->|Invalid| U401
    VERIFY -->|Valid| ROLE{Allowed role?}
    ROLE -->|No| U403[403]
    ROLE -->|Yes| RUN[Execute endpoint]
```

## 5. Research sequence
```mermaid
sequenceDiagram
    actor User
    participant UI as Frontend
    participant API as FastAPI
    participant LG as LangGraph
    participant DB as MongoDB
    User->>UI: Enter question
    UI->>API: Submit with JWT
    API->>API: Authenticate + authorize
    API->>LG: Invoke graph
    LG->>LG: Plan, research, verify, analyse, report
    LG->>DB: Save permitted result
    LG-->>API: Return status/report
    API-->>UI: Response
    UI-->>User: Display result
```

## 6. Deployment
```mermaid
flowchart LR
    Browser[User Browser] --> Vercel[Vercel Frontend]
    Vercel -->|HTTPS API calls| Render[Render FastAPI]
    Render --> Atlas[(MongoDB Atlas)]
    Render --> Gemini[Gemini]
    Render --> Tavily[Tavily]
    Render -. optional tracing .-> LS[LangSmith]
```
