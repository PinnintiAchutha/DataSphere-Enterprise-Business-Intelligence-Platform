# Security Architecture

DataSphere implements defense-in-depth security with zero external identity or key-management dependencies:

- **Password Security**: `bcrypt` adaptive hashing with complexity enforcement (`PasswordHasher`) and automatic account lockout after repeated failed attempts.
- **Token Security**: HMAC-SHA256 signed access and refresh JWTs (`JWTManager`) with JTI revocation and `UserSession` tracking.
- **API Key Security**: Local service keys (`ds_live_*`) stored exclusively as SHA-256 hashes and verified via constant-time `hmac.compare_digest`.
- **RBAC**: 6 enterprise roles (`super_admin`, `org_admin`, `data_engineer`, `bi_analyst`, `executive`, `viewer`) enforced across 25 granular permissions.
- **Multi-Tenant Isolation**: Every domain query and repository enforces `tenant_id` scoping.
- **Input Sanitization**: Filename path-traversal stripping, SQL identifier regex validation, and DDL/DCL keyword rejection in BI expressions.
- **Field Encryption**: Fernet symmetric encryption (`FieldEncryptor`) for sensitive connection strings.
- **Rate Limiting & Audit**: Thread-safe `SlidingWindowRateLimiter` and immutable `AuditLog` trail.
