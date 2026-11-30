# API Documentation

## 1. Purpose
This document describes the API contract. The only concrete route confirmed in the reviewed code is `POST /api/auth/login`; dashboard and research routers exist as initial protected/placeholder routes. Confirm exact paths and response schemas directly from the current route files before treating any proposed endpoint below as implemented.

## 2. Base URL
Development target: `http://127.0.0.1:8000`  
Production URL: to be added after deployment.

Interactive API documentation is normally available at `/docs` when FastAPI's Swagger UI is enabled.

## 3. Authentication
### POST `/api/auth/login`
**Status:** Present in the reviewed backend.

Purpose: authenticate a user and issue a JWT.

Request example (confirm exact schema in `app/auth/schemas.py`):
```json
{
  "email": "analyst@impactlens.ai",
  "password": "YOUR_DEMO_PASSWORD"
}
```

Expected behavior:
- Find the account by normalized email.
- Verify the supplied password against the stored bcrypt hash.
- Issue a signed access token containing the user identity and role.
- Reject invalid credentials without disclosing whether the email or password was wrong.

Do not put real passwords or returned JWTs in documentation, screenshots or Git commits.

## 4. Authorization
Protected endpoints use a bearer token:
```http
Authorization: Bearer <access_token>
```

The backend must validate the token and enforce role permissions. Frontend route guards are supplementary and are not a security boundary.

## 5. Initial dashboard routes
The reviewed project contains Admin, Analyst and Viewer routers with role-protected placeholder routes. Their exact HTTP paths and methods must be copied from:
- `backend/app/routes/admin.py`
- `backend/app/routes/analyst.py`
- `backend/app/routes/viewer.py`
- `backend/app/routes/research.py`

Do not invent or document route paths based only on router filenames.

## 6. Planned research API contract
The following is a proposed contract, not a claim about the current implementation. Align it with the actual route code before implementation.

### POST `/api/research`
Purpose: submit a research task.

Proposed request:
```json
{
  "question": "What are the recent developments in renewable energy storage?",
  "thread_id": "optional-client-thread-id"
}
```

Proposed response:
```json
{
  "run_id": "generated-run-id",
  "thread_id": "thread-id",
  "status": "queued"
}
```

### GET `/api/research/{run_id}`
Purpose: retrieve run status and, when ready, the authorized report.

Proposed statuses: `queued`, `running`, `completed`, `partial`, `failed`.

## 7. Suggested HTTP status codes
| Status | Meaning |
|---|---|
| 200 | Successful read or operation |
| 201 | Resource created |
| 202 | Research accepted for asynchronous processing |
| 400 | Invalid request |
| 401 | Missing or invalid authentication |
| 403 | Authenticated user lacks permission |
| 404 | Resource not found or not visible to user |
| 422 | Request schema validation failed |
| 429 | Rate limit exceeded |
| 500 | Unexpected internal error |
| 502/503 | External provider unavailable |

## 8. API security requirements
- Require authentication on private endpoints.
- Enforce RBAC in backend dependencies.
- Validate request sizes and input.
- Apply timeouts and rate limits where appropriate.
- Never return password hashes, secrets or provider credentials.
- Avoid returning stack traces to clients.
- Scope research records to their owner/authorized roles.

## 9. How to verify actual routes
From the backend directory, start the API and open `/docs` in a browser. Also inspect the `@router` decorators in each route file. Update this document with exact method, path, request schema, response schema and permission after the endpoint is implemented and tested.
