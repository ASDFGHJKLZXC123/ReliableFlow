# ReliableFlow API Examples

## Capstone 0 — Foundation Health Checks

These are the only endpoints implemented in Capstone 0. All other endpoints (jobs, auth, webhooks) are future milestones.

### Liveness probe

```bash
curl -s http://localhost:8000/health/live
# {"status":"ok"}
```

### Readiness probe (backing services up)

```bash
curl -s http://localhost:8000/health/ready
# {"status":"ok","dependencies":{"postgres":"ok","redis":"ok"}}
```

### Readiness probe (backing services down)

When postgres or redis cannot be reached, the endpoint returns HTTP 503:

```bash
curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/health/ready
# 503

curl -s http://localhost:8000/health/ready
# {"status":"degraded","dependencies":{"postgres":"error: ...","redis":"ok"}}
```

## Proof commands

```bash
# 1. validate compose file syntax
docker compose config

# 2. dry-run make targets (no execution)
make -n test
make -n lint
make -n dev

# 3. run tests (no live services required — all mocked)
make test

# 4. run linter
make lint

# 5. start only backing services, then hit health endpoints
docker compose up -d postgres redis
make dev &          # runs on :8000
curl http://localhost:8000/health/live
curl http://localhost:8000/health/ready
```
