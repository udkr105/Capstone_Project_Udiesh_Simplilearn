# NetPulse Security Assessment

## Baseline

Hands-on 9 begins after Hands-on 7. The baseline backend has 25 passing tests and a successful frontend build. The live database is backed up before authentication schema changes.

## Findings

| Area | Classification | Evidence |
|---|---|---|
| Authentication | Confirmed issue | Device and alert APIs did not require authenticated principals before Hands-on 9. |
| Authorization | Confirmed issue | No Admin/Viewer roles or write restrictions existed before Hands-on 9. |
| Validation | Already protected | Pydantic validates request fields and FastAPI returns 422. |
| SQL queries | Already protected | SQLAlchemy repository queries use parameter binding and structured expressions. |
| XSS | Already protected | React renders text and form values through React escaping; never uses unsafe HTML injection. |
| Error handling | Already protected | Domain errors use centralized 409/404 JSON responses; invalid validation uses 422. |
| Secrets | Requires review | JWT signing secret must be environment-managed and never hardcoded or committed. |
| Structured logging | Already protected | Structured logs avoid request bodies and redact configured sensitive fields. |
| CORS | Requires review | Add explicit localhost/127.0.0.1 frontend origins and required methods/headers. |

## Verified Controls

- Argon2 password verification is implemented in `app/security.py`; only hashed passwords are stored.
- HS256 access tokens include `sub`, `iat` and `exp`, use a fixed algorithm, and expire after 30 minutes.
- Active database users are required for every bearer-token lookup.
- Viewer and Admin roles are enforced in FastAPI dependencies; frontend role hiding is not authorization.
- Login failures use a generic 401 response and `WWW-Authenticate: Bearer`.
- CORS is restricted to localhost and 127.0.0.1 on port 5173.
- Responses include `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` and `Referrer-Policy: strict-origin-when-cross-origin`.

## Final Validation Status

- Implemented and isolated-test coverage includes valid login, viewer/admin roles, inactive users, malformed/tampered/expired tokens, security headers and CORS.
- The current verified backend test count is 35, with one pre-existing Starlette/httpx deprecation warning.
- The React build succeeds with login, in-memory auth state, role-gated writes and logout.
- Persistent demo users have not been seeded because local passwords are intentionally not stored in source or chat.
- Manual browser checks and final demo-user login/403 flows remain pending local `.env` setup.

## Remaining Limitations

- Local HTTP is not production transport security
- No MFA, refresh-token flow, revocation, password reset or production rate limiting
- Demo-user seeding uses local environment values only

## Planned Controls

- Argon2 password hashes only
- Short-lived HS256 JWT access tokens
- Database-backed active-user lookup
- Admin-only registration/status writes
- Viewer read-only access
- Generic login and token failures
- Security headers and explicit CORS origins
