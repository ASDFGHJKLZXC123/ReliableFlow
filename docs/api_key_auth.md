# API Key Authentication

## Header

All protected endpoints require the `X-Api-Key` header:

```
X-Api-Key: rfk_<64 hex chars>
```

Example:

```
X-Api-Key: rfk_a3f2...e91c
```

## Key Format

Keys are generated as `rfk_` followed by 64 lowercase hex characters (32 random bytes encoded as hex).
The full raw key is returned **once** at creation time and is never stored or returned again.

## Storage

Only a SHA-256 hash of the key is stored in the `api_keys` table. The raw key cannot be recovered
from the database. If a key is lost, create a new one.

## 401 Cases

The API returns `401 Unauthorized` when:

- The `X-Api-Key` header is missing entirely.
- The key does not match any active key in the database (wrong value or never existed).
- The key has been revoked (`is_revoked = true` in `api_keys`).

## Revocation

Set `api_keys.is_revoked = true` to revoke a key. The next request using that key will receive 401.
There is no automatic expiry in Capstone 4; expiry is a future scope item.

## Raw Key Shown Once

When a key is created via `scripts/create_api_key.py` or `scripts/seed.py`, the raw key is printed
to stdout once. It is not stored anywhere and cannot be retrieved later. Treat it like a password.

## Why X-Api-Key and Not Authorization: Bearer

The original ReliableFlow workflow document specified `Authorization: Bearer rf_live_xxxxx` as the
intended header format. The implementation uses `X-Api-Key: rfk_...` instead. This decision was
made at Capstone 1 and documented there.

Reasons the `X-Api-Key` contract is kept:

1. All 8 auth tests, all route-layer tests, all examples, and all seed scripts use `X-Api-Key`.
   Changing the header would require updating every auth-dependent test with no functional gain.
2. The `rfk_` prefix is unambiguous and does not collide with JWT or OAuth Bearer tokens.
3. `Authorization: Bearer` is semantically associated with OAuth2 / JWT flows; a raw API key
   sent in `Bearer` is a common anti-pattern that confuses tooling.

An `Authorization: Bearer` alias is **not implemented in Capstone 4**. If it is added in a future
capstone, it will be introduced as an additional accepted alias alongside `X-Api-Key`, not as a
replacement, and will be explicitly scoped at that capstone's Pre-Build stage.
