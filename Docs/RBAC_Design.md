# Role-Based Access Control (RBAC) Design

## 1. Purpose
RBAC restricts application operations according to the authenticated user's assigned role.

## 2. Roles
- `admin`: platform administration.
- `analyst`: research execution and analysis.
- `viewer`: restricted read-only access.

Role values must be validated against this allow-list. Do not accept arbitrary role strings from public user registration.

## 3. Permission matrix
This is the proposed target policy; reconcile it with mentor requirements and the implemented route dependencies.

| Capability | Admin | Analyst | Viewer |
|---|---:|---:|---:|
| Access admin dashboard | Yes | No | No |
| Access analyst dashboard | Yes | Yes | No |
| Access viewer dashboard | Yes | Yes | Yes |
| Submit research | Optional/admin policy | Yes | No |
| View own authorized reports | Yes | Yes | Yes, if shared/permitted |
| Manage users/roles | Yes | No | No |
| Change system settings | Yes | No | No |
| View system audit information | Yes | No | No |

A `403 Forbidden` response is expected when an authenticated user lacks permission. A `401 Unauthorized` response is expected when authentication is missing or invalid.

## 4. Authorization flow
```mermaid
flowchart TD
    A[Incoming protected request] --> B{JWT present?}
    B -->|No| U[401 Unauthorized]
    B -->|Yes| C[Validate signature and expiry]
    C -->|Invalid| U
    C -->|Valid| D[Load identity and role]
    D --> E{Role allowed?}
    E -->|No| F[403 Forbidden]
    E -->|Yes| G[Execute endpoint]
```

## 5. Security rules
1. Authenticate before authorization.
2. Read role from trusted server-side identity/token claims, not from an untrusted request body.
3. Validate allowed role values.
4. Protect every sensitive API route with a backend dependency.
5. Check resource ownership or sharing permissions in addition to role.
6. Do not rely on hiding frontend buttons.
7. Avoid leaking whether a protected resource exists when access is denied.
8. Record security-relevant administrative actions without logging credentials or tokens.

## 6. Required test matrix
For each protected endpoint, test Admin, Analyst, Viewer and unauthenticated access.

Expected dashboard matrix based on the intended policy:
| Identity | Admin route | Analyst route | Viewer route |
|---|---:|---:|---:|
| Admin | 200 | 200 | 200 |
| Analyst | 403 | 200 | 200 |
| Viewer | 403 | 403 | 200 |
| No token | 401 | 401 | 401 |

The exact expected codes should match the final endpoint contract.

## 7. Current implementation note
The reviewed code contains a reusable `require_roles(*allowed_roles)` dependency and role-specific routers. Admin login and JWT issuance were manually verified. The complete endpoint-by-endpoint matrix has not yet been confirmed; automated tests are required.
