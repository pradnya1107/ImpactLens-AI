# Implementation Plan

## 1. Delivery approach
Build and verify the application in small, independently reviewable features. Do not start the next feature until the current feature passes its checks and its changes are committed through the agreed Git workflow.

## 2. Phases and exit criteria

### Phase 0 — Repository and secret safety
Tasks:
- Rotate any credential exposed in `.env.example`.
- Update local `backend/.env` privately.
- Replace sample credentials with placeholders.
- Add root `.gitignore`.
- Verify `.env` is ignored.
- Inspect staged files before any commit.

Exit criteria: no real credentials in tracked/staged files; MongoDB ping succeeds using the rotated credential.

### Phase 1 — Safe repository baseline
Tasks:
- Confirm branch and remote.
- Review files and ignore rules.
- Create a safe initial baseline on `dev` because the reviewed remote was empty/unborn.
- Push baseline only after inspecting the staged diff.

Exit criteria: `dev` exists on remote and contains no secrets.

### Phase 2 — Backend configuration and security
Tasks:
- Remove weak production defaults.
- Validate required settings.
- Separate development and production configuration.
- Improve database readiness behavior.
- Validate role values and token expiry.

Exit criteria: configuration/security tests pass.

### Phase 3 — Authentication and RBAC
Tasks:
- Verify all demo accounts.
- Test valid/invalid login.
- Test missing, invalid and expired JWTs.
- Test Admin, Analyst and Viewer permission matrix.

Exit criteria: automated tests cover all protected routes.

### Phase 4 — Automated testing
Tasks:
- Configure pytest.
- Create isolated test settings and database strategy.
- Use FastAPI TestClient or HTTPX.
- Test auth, RBAC, validation and error handling.

Exit criteria: tests run consistently without depending on production data.

### Phase 5 — LangGraph core
Tasks:
- Define typed graph state.
- Implement Planner, Researcher, Verifier, Analyst and Reporter nodes.
- Add edges and conditional routing.
- Compile and invoke graph with a test/fake provider first.

Exit criteria: deterministic workflow test proves the intended node order and state transitions.

### Phase 6 — Gemini and Tavily
Tasks:
- Add provider adapters.
- Configure timeouts.
- Validate structured model output.
- Preserve source metadata.
- Add integration tests using mocks; use live provider tests separately.

Exit criteria: successful and failure paths verified.

### Phase 7 — Retry and fallback
Tasks:
- Define retryable errors.
- Add bounded retries and backoff.
- Add partial/failed states.
- Prevent fabricated sources.

Exit criteria: timeout, rate-limit, empty-result and retry-exhaustion tests pass.

### Phase 8 — Memory
Tasks:
- Add thread-scoped checkpointer.
- Add MongoDB long-term memory repository/service.
- Enforce ownership checks.
- Define retention/deletion rules.

Exit criteria: resume, persistence and cross-user isolation tests pass.

### Phase 9 — LangSmith
Tasks:
- Configure tracing safely.
- Verify graph traces and project naming.
- Avoid sensitive metadata.

Exit criteria: a test/demo run is visible in LangSmith when enabled.

### Phase 10 — Frontend
Tasks:
- Initialize React/Vite/Tailwind.
- Implement login.
- Implement role-specific navigation/dashboards.
- Implement research form, progress and report views.
- Add frontend validation and error states.

Exit criteria: frontend build succeeds and each role sees permitted UI.

### Phase 11 — API integration
Tasks:
- Connect frontend to backend.
- Configure API base URL.
- Handle token storage safely and expiry.
- Verify CORS and error handling.

Exit criteria: end-to-end login and research workflow work locally.

### Phase 12 — Documentation
Tasks:
- Keep architecture and workflow diagrams synchronized with code.
- Document exact API routes/schemas.
- Add setup, environment, test and troubleshooting instructions.
- Add demo script and limitations.

Exit criteria: a new developer can set up and run the project from README.

### Phase 13 — CI/CD
Tasks:
- Add backend workflow: install, lint if configured, pytest.
- Add frontend workflow: install, build and tests if configured.
- Store deployment secrets in GitHub Actions secrets, not repository files.

Exit criteria: workflows pass on pull requests to `dev`.

### Phase 14 — Deployment
Tasks:
- Deploy API to Render.
- Deploy frontend to Vercel.
- Configure production environment variables and CORS.
- Verify database access and provider integrations.

Exit criteria: production smoke tests pass.

### Phase 15 — Final demo
Demonstrate:
1. Admin, Analyst and Viewer login.
2. Role-protected endpoint behavior, including Viewer receiving 403 for forbidden admin access.
3. Research question submission.
4. Five-agent workflow and graph trace.
5. Source evidence and verification limitations.
6. Short-term and long-term memory.
7. Automated test and CI results.
8. Architecture and Mermaid diagrams.

## 3. Git workflow
Use one feature branch per logical feature:
1. Start from an updated `dev`.
2. Create a feature branch.
3. Implement one bounded feature.
4. Run relevant tests.
5. Review `git diff` and `git status`.
6. Commit with a conventional commit message.
7. Push the feature branch.
8. Open a Pull Request into `dev`.
9. Review checks and merge.
10. Update local `dev` before starting the next feature.

Example branch names:
- `fix/secure-backend-config`
- `feature/auth-rbac-tests`
- `feature/langgraph-workflow`
- `feature/ai-provider-integration`
- `feature/agent-retry`
- `feature/research-memory`
- `feature/langsmith-tracing`
- `feature/react-frontend`
- `feature/frontend-api-integration`
- `docs/project-documentation`
- `ci/github-actions`
- `deploy/production`

The initial baseline commit on an empty repository is a setup exception, not a feature branch.

## 4. Definition of done
A feature is done only when:
- implementation exists;
- relevant tests pass;
- failure cases are considered;
- secrets are not exposed;
- documentation is updated;
- diff is reviewed;
- commit and PR are complete.

## 5. Risk register
| Risk | Mitigation |
|---|---|
| Exposed credentials | Rotate immediately; use placeholders and ignore files |
| LLM hallucinations | Evidence checks, citations and explicit limitations |
| Provider outage | Bounded retries and partial/failed status |
| Cross-user memory leakage | Ownership checks and isolation tests |
| Unstable dependencies | Pin and periodically update dependencies |
| Deployment configuration drift | Document environment variables and smoke-test |
| Incomplete RBAC | Automated role matrix tests |
