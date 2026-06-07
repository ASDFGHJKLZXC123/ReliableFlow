# ReliableFlow Build Workflow

## Project

**ReliableFlow — Reliable Background Job Queue & Webhook Delivery Platform**

## Purpose

ReliableFlow is a production-style backend project focused on reliable background jobs, webhook delivery, retry handling, idempotency, dead-letter recovery, testing, Docker Compose, CI/CD, and backend debugging.

This workflow is designed to build the project from scratch or rebuild it cleanly as a portfolio-ready backend system.

---

# Recommended Workflow

Use a **capstone-based build-and-revise workflow**, not a rigid one-pass building plan.

The project should follow this pattern:

```text
Plan → Build → Test → Demo → Review → Revise → Lock → Move On
```

Each capstone should produce a runnable checkpoint. Do not wait until the end to test, document, or demo the project.

---

# Why Build-and-Revise Fits This Project

ReliableFlow is backend-heavy and production-style. You will discover design issues while building:

- job state transition problems
- retry/backoff edge cases
- idempotency bugs
- database locking issues
- webhook timeout/failure behavior
- Docker Compose environment problems
- CI/CD and migration issues
- API response clarity issues

A fixed plan is useful as a north star, but each capstone should end with a revision checkpoint before moving forward.

The goal is not:

```text
I followed the original plan exactly.
```

The goal is:

```text
I built a reliable backend system in controlled releases, tested each major workflow, documented debugging decisions, revised the design when evidence showed problems, and shipped a production-style portfolio project.
```

---

# What Should Stay Fixed

Keep these fixed from the beginning:

```text
Project purpose:
Reliable background jobs + webhook delivery

Main stack:
FastAPI + PostgreSQL + Redis + Docker Compose + pytest + GitHub Actions

Main portfolio proof:
API design, worker processing, retries, idempotency, webhook delivery, tests, logs, docs
```

---

# What Can Be Revised

You can revise these after each capstone:

```text
Database fields
API response shape
Retry timing
Worker implementation details
Dashboard scope
Which advanced features to postpone
README structure
Demo workflow
```

---

# What Should Not Be Revised Too Often

Avoid changing these after Capstone 2:

```text
Main architecture
Primary database choice
Main backend framework
Core job status model
Project name
README story
```

Changing these too late will waste time and may break earlier work.

---

# Capstone Overview

```text
Capstone 0: Scope + repo foundation
Capstone 1: Job API + database
Capstone 2: Worker + retry system
Capstone 3: Webhook delivery
Capstone 4: Idempotency + tenant/security
Capstone 5: Scheduler + dead-letter replay
Capstone 6: Testing + observability + CI/CD
Capstone 7: Optional admin dashboard + final portfolio polish
```

---

# Capstone 0 — Scope, Repo, and Architecture Foundation

## Goal

Create a clean project foundation before writing too much business logic.

## Build Tasks

```text
[ ] Create clean GitHub repo
[ ] Add README skeleton
[ ] Add FastAPI app structure
[ ] Add PostgreSQL and Redis through Docker Compose
[ ] Add uv / pyproject.toml
[ ] Add Ruff
[ ] Add pytest
[ ] Add .env.example
[ ] Add basic /health/live endpoint
[ ] Add architecture diagram draft
```

## Suggested Folder Structure

```text
reliableflow/
  app/
    api/
    core/
    db/
    models/
    schemas/
    services/
    workers/
    scheduler/
    observability/
  tests/
    unit/
    integration/
    e2e/
  docs/
  alembic/
  docker-compose.yml
  Dockerfile
  pyproject.toml
  README.md
  .env.example
```

## Revise Gate

Before moving on, check:

```text
Can I start the project with one command?
Is the folder structure understandable?
Can I run tests?
Can another developer understand the README setup?
```

## Deliverable

```text
v0.1-foundation
```

---

# Capstone 1 — Job API and Database Model

## Goal

Build the first useful vertical slice: users can create jobs and check job status.

## Build Tasks

```text
[ ] Add Alembic migrations
[ ] Create jobs table
[ ] Create job_attempts table
[ ] Add Pydantic request/response schemas
[ ] Add POST /api/v1/jobs
[ ] Add GET /api/v1/jobs
[ ] Add GET /api/v1/jobs/{job_id}
[ ] Add basic job status enum
[ ] Add validation for job_type and payload
[ ] Add seed demo data
```

## Core Job Statuses

```text
pending
running
succeeded
failed
dead_letter
canceled
```

## Tests to Add

```text
[ ] test_create_job_success
[ ] test_create_job_invalid_payload
[ ] test_list_jobs
[ ] test_get_job_by_id
[ ] test_get_missing_job_returns_404
```

## Revise Gate

Check:

```text
Is the job model too simple or too complex?
Are job statuses clear?
Are API responses easy to read?
Does Swagger/OpenAPI look clean?
```

## Deliverable

```text
v0.2-job-api
```

---

# Capstone 2 — Worker Service and Retry System

## Goal

Build the main backend engineering proof: background workers claim and process jobs.

## Build Tasks

```text
[ ] Add worker process entrypoint
[ ] Implement job claiming logic
[ ] Implement job state transitions
[ ] Add job attempt records
[ ] Add retry/backoff logic
[ ] Add failed → pending retry behavior
[ ] Add failed → dead_letter behavior
[ ] Add stuck job recovery
[ ] Add worker logs
```

## Worker Flow

```text
Find pending job
Claim job
Mark running
Process job
Mark succeeded or failed
Retry if possible
Move to dead_letter if max attempts reached
Record attempt history
```

## Tests to Add

```text
[ ] test_worker_claims_pending_job
[ ] test_worker_marks_job_succeeded
[ ] test_worker_records_attempt
[ ] test_worker_retries_failed_job
[ ] test_worker_moves_job_to_dead_letter
[ ] test_invalid_status_transition_fails
[ ] test_stuck_running_job_is_recovered
```

## Revision Rule

This is the first major architecture checkpoint.

After this capstone, do not casually redesign the job state machine. Only revise it for serious problems.

## Revise Gate

Check:

```text
Can two workers run safely?
Can a failed job retry?
Can I explain the retry logic in an interview?
Can I show attempt history for debugging?
```

## Deliverable

```text
v0.3-worker-retry
```

---

# Capstone 3 — Webhook Delivery System

## Goal

Turn the job queue into a real platform by adding webhook delivery.

## Build Tasks

```text
[ ] Create webhook_endpoints table
[ ] Create webhook_deliveries table
[ ] Create webhook_delivery_attempts table
[ ] Add endpoint CRUD APIs
[ ] Add delivery creation after job completion
[ ] Add HTTP delivery with httpx
[ ] Add HMAC SHA-256 signing
[ ] Add mock webhook receiver
[ ] Add retry behavior for failed webhooks
[ ] Add delivery attempt history
```

## Webhook Behavior

```text
2xx response → succeeded
400/401/403/404 → permanent failure
408/429/5xx/timeout/network error → retry
max attempts reached → dead_letter
```

## Tests to Add

```text
[ ] test_create_webhook_endpoint
[ ] test_send_successful_webhook
[ ] test_webhook_signature_is_valid
[ ] test_webhook_500_retries
[ ] test_webhook_400_does_not_retry_forever
[ ] test_delivery_attempt_history_is_saved
[ ] test_dead_letter_webhook_after_max_attempts
```

## Revise Gate

Check:

```text
Is the webhook payload stable?
Are headers clear?
Can the mock receiver verify signatures?
Can I replay or inspect failed deliveries?
```

## Deliverable

```text
v0.4-webhook-delivery
```

---

# Capstone 4 — Idempotency, API Keys, and Tenant Isolation

## Goal

Make the project look like a SaaS backend, not just a local queue demo.

## Build Tasks

```text
[ ] Add workspaces table
[ ] Add api_keys table
[ ] Add API-key authentication
[ ] Store only hashed API keys
[ ] Add workspace_id to major tables
[ ] Add tenant filtering to all queries
[ ] Add idempotency key support
[ ] Add unique workspace_id + idempotency_key constraint
[ ] Add audit_events table
[ ] Add rate-limit placeholder or simple Redis rate limit
```

## API Key Behavior

```text
Authorization: Bearer rf_live_xxxxx
```

Never store raw API keys. Show the raw key only once, then store a hash.

## Idempotency Behavior

If the same workspace sends the same `Idempotency-Key`, return the original job instead of creating a duplicate.

## Tests to Add

```text
[ ] test_api_key_required
[ ] test_invalid_api_key_rejected
[ ] test_api_key_authenticates_workspace
[ ] test_workspace_cannot_see_other_workspace_jobs
[ ] test_duplicate_idempotency_key_returns_same_job
[ ] test_idempotency_is_safe_under_concurrent_requests
```

## Revise Gate

Check:

```text
Is every query tenant-safe?
Are secrets hidden from logs?
Does idempotency work under repeated requests?
Can I explain why idempotency matters?
```

## Deliverable

```text
v0.5-saas-hardening
```

---

# Capstone 5 — Scheduler and Dead-Letter Replay

## Goal

Add productivity automation and recovery workflows.

## Build Tasks

```text
[ ] Create scheduled_jobs table
[ ] Add schedule CRUD APIs
[ ] Add scheduler service
[ ] Support recurring job creation
[ ] Add duplicate-prevention for scheduled runs
[ ] Add dead-letter job replay endpoint
[ ] Add dead-letter webhook replay endpoint
[ ] Add audit log for replay actions
```

## Scheduler Examples

```text
Daily failed webhook summary
Weekly client report generation
Hourly retry report
Nightly cleanup job
```

## APIs

```text
POST /api/v1/schedules
GET /api/v1/schedules
PATCH /api/v1/schedules/{schedule_id}
DELETE /api/v1/schedules/{schedule_id}

GET /api/v1/dead-letter/jobs
POST /api/v1/dead-letter/jobs/{job_id}/replay

GET /api/v1/dead-letter/webhooks
POST /api/v1/dead-letter/webhooks/{delivery_id}/replay
```

## Tests to Add

```text
[ ] test_scheduler_creates_due_job
[ ] test_scheduler_does_not_duplicate_job_after_restart
[ ] test_dead_letter_job_replay
[ ] test_dead_letter_webhook_replay
[ ] test_replay_writes_audit_event
```

## Revise Gate

Check:

```text
Does the scheduler duplicate jobs?
Can failed work be recovered manually?
Are replay actions logged?
Is this useful for a real business/admin user?
```

## Deliverable

```text
v0.6-scheduler-replay
```

---

# Capstone 6 — Testing, Observability, Docker, and CI/CD

## Goal

Make the project portfolio-ready.

## Build Tasks

```text
[ ] Add structured JSON logs
[ ] Add request_id to every request
[ ] Add job_id and delivery_id to logs
[ ] Add /health/live and /health/ready
[ ] Add metrics summary endpoint
[ ] Add Dockerfile
[ ] Complete Docker Compose with api, worker, scheduler, postgres, redis, mock-receiver
[ ] Add GitHub Actions workflow
[ ] Add migration check in CI
[ ] Add test coverage report
[ ] Add debugging notes
```

## CI Should Run

```text
Ruff lint
Format check
pytest
Database migration check
Docker build
```

## Tests to Strengthen

```text
[ ] test_two_workers_do_not_process_same_job
[ ] test_expired_lock_recovery
[ ] test_webhook_timeout_retry
[ ] test_tenant_isolation_all_major_endpoints
[ ] test_full_e2e_job_to_webhook_flow
```

## Debugging Docs to Write

```text
docs/debugging/duplicate-webhook-delivery.md
docs/debugging/stuck-running-job.md
docs/debugging/tenant-isolation-bug.md
```

Each should include:

```text
Symptom
Root cause
Fix
Test added
Lesson learned
```

## Revise Gate

Check:

```text
Can the entire project run with Docker Compose?
Do tests pass in CI?
Can I debug failed jobs from logs?
Can a recruiter understand the project from the README?
```

## Deliverable

```text
v0.7-production-ready-backend
```

---

# Capstone 7 — Optional Admin Dashboard and Final Portfolio Polish

## Goal

Add visual proof and make the project easy to demo.

This capstone is optional because ReliableFlow is mainly a backend project. A simple dashboard helps recruiters understand the project faster.

## Build Tasks

```text
[ ] Add React/Vite or Next.js admin UI
[ ] Add queue overview page
[ ] Add jobs list page
[ ] Add job detail page
[ ] Add webhook endpoints page
[ ] Add delivery attempts page
[ ] Add dead-letter replay page
[ ] Add dashboard screenshots
[ ] Add short demo video or GIF
[ ] Finalize README
```

## Dashboard Pages

```text
Queue Overview
Jobs
Job Detail
Webhook Endpoints
Deliveries
Dead Letter Queue
Schedules
```

## Tests to Add

```text
[ ] dashboard loads
[ ] job list renders
[ ] job detail shows attempt history
[ ] replay button calls API
```

## Revise Gate

Check:

```text
Does the dashboard make the backend easier to understand?
Is the UI simple and clean?
Does it distract from the backend focus?
```

## Deliverable

```text
v1.0-portfolio-release
```

---

# Work Distribution Inside Each Capstone

For every capstone, split work into four buckets.

## 1. Core Build

This is the main feature work.

Examples:

```text
API endpoints
Database models
Worker logic
Webhook sending
Scheduler logic
Authentication
```

## 2. Proof Work

This proves the feature works.

Examples:

```text
Unit tests
Integration tests
E2E test
Demo curl command
Swagger screenshot
Seed data
```

## 3. Revision Work

This fixes what you learned while building.

Examples:

```text
Rename confusing fields
Simplify API response
Fix bad state transition
Add missing index
Improve error message
Clean logs
```

## 4. Portfolio Work

This makes the project presentable.

Examples:

```text
README section
Architecture diagram update
Debugging note
Resume bullet draft
Demo screenshot
Known limitations section
```

Do not leave all documentation and testing until the end. That is how projects become unfinished.

---

# Recommended Weekly Rhythm

Use this rhythm for each capstone.

## Day 1 — Plan

```text
Choose the capstone goal
Create GitHub issues
Define done criteria
Decide what is out of scope
```

## Days 2–4 — Build

```text
Implement core feature
Commit often
Keep features small
Avoid adding unrelated ideas
```

## Day 5 — Test

```text
Write unit tests
Write integration tests
Run Docker Compose
Try failure cases
```

## Day 6 — Revise

```text
Fix bugs
Simplify confusing code
Improve logs
Update schema if needed
Clean README section
```

## Day 7 — Release Checkpoint

```text
Tag version
Write short changelog
Record demo commands
Move unfinished ideas to backlog
Start next capstone
```

---

# Branch and Commit Workflow

## Branches

```text
main
  stable portfolio-ready code

dev
  current integrated work

feature/*
  one feature or one issue
```

## Example Branches

```text
feature/job-api
feature/worker-retry
feature/webhook-signing
feature/api-key-auth
feature/scheduler
feature/ci-pipeline
```

## Commit Examples

```text
feat: add job creation endpoint
test: cover invalid job payload
fix: prevent duplicate idempotency jobs
docs: add worker architecture diagram
chore: add docker compose health checks
```

---

# Issue Board Structure

Use this board:

```text
Backlog
Current Capstone
In Progress
Testing
Revision
Done
Future / Not Now
```

The most important column is:

```text
Future / Not Now
```

That column protects you from scope creep.

## Put These in Future / Not Now

```text
Complex dashboard charts
Real email provider
Real payment provider
Kubernetes
Multi-region deployment
Advanced OpenTelemetry setup
Complex role-permission UI
```

---

# Revision Rules

## Good Reasons to Revise

```text
A test reveals a real bug
The API is confusing
The database model blocks the next capstone
A security issue appears
A feature is too big and should be split
The README no longer matches the project
```

## Bad Reasons to Revise

```text
You saw a new framework and want to switch
You want to redesign everything because the code is not perfect
You want to add a dashboard before the backend works
You want to add Kubernetes before Docker Compose works
You want to polish CSS before the main workflow works
```

## Best Revision Rule

At the end of every capstone, classify revisions:

```text
Must fix now
Can fix later
Cut from scope
Move to future version
```

Only “must fix now” should block the next capstone.

---

# Final Recommended Build Order

Build in this exact order:

```text
1. Foundation
2. Job API
3. Worker + retry
4. Webhook delivery
5. Idempotency + tenant security
6. Scheduler + dead-letter replay
7. Testing + logs + Docker + CI
8. Optional dashboard + final README
```

Do not start with the dashboard.

Do not start with OpenTelemetry.

Do not start with cloud deployment.

Do not start with too many job types.

Start with one strong vertical flow:

```text
Create job → worker processes job → webhook is delivered → failure retries → final status is visible
```

That single flow is the heart of the project.

---

# Work Distribution Table

| Capstone | Build | Test | Revise | Docs/Portfolio |
|---|---:|---:|---:|---:|
| 0. Foundation | 60% | 15% | 15% | 10% |
| 1. Job API | 65% | 20% | 10% | 5% |
| 2. Worker + retry | 60% | 25% | 10% | 5% |
| 3. Webhook delivery | 60% | 25% | 10% | 5% |
| 4. Idempotency + security | 55% | 25% | 15% | 5% |
| 5. Scheduler + replay | 60% | 20% | 15% | 5% |
| 6. Testing + CI + logs | 35% | 35% | 15% | 15% |
| 7. Dashboard + portfolio | 45% | 15% | 15% | 25% |

The biggest testing effort should be in:

```text
Worker + retry
Webhook delivery
Idempotency/security
CI/observability
```

Those are the parts that make the project look production-level.

---

# Minimum Resume-Ready Version

The project is resume-ready when it has:

```text
FastAPI backend
PostgreSQL database
Redis support
Docker Compose
Job creation API
Worker service
Retry/backoff logic
Dead-letter queue
Webhook endpoint registration
Signed webhook delivery
API-key authentication
Idempotency keys
Tenant isolation
Structured logs
Health checks
GitHub Actions CI
30+ meaningful tests
Strong README
```

---

# Optional Polished Version

The polished version should have:

```text
Scheduler service
Admin dashboard
50+ tests
Debugging writeups
Architecture diagram
Demo video/GIF
Cloud deployment
```

---

# README Section: Build Method

You can include this section in your project README.

```md
## Build Method

ReliableFlow was built using a capstone-based build-and-revise workflow. Each capstone delivered a runnable vertical slice, followed by testing, review, revision, and documentation before moving to the next stage.

The project was split into:

1. Foundation and local environment
2. Job API and database model
3. Worker and retry system
4. Webhook delivery
5. Idempotency and tenant security
6. Scheduler and dead-letter replay
7. Observability, testing, Docker, and CI/CD
8. Portfolio dashboard and final documentation

This workflow helped control scope while still allowing architecture and API improvements when tests, debugging, or demo usage revealed issues.
```

---

# Resume Bullets After Completion

```text
ReliableFlow — Python, FastAPI, PostgreSQL, Redis, Docker, pytest, GitHub Actions
• Built a production-style background job and webhook delivery platform with API-key authentication, tenant isolation, idempotency keys, retry/backoff logic, scheduled jobs, and dead-letter replay workflows.
• Implemented database-backed worker coordination, delivery attempt history, signed webhook payloads, structured JSON logs, health checks, and Docker Compose services for API, worker, scheduler, PostgreSQL, Redis, and mock receiver.
• Added 30+ unit, integration, concurrency, and E2E tests covering job state transitions, duplicate request handling, worker retries, webhook failures, tenant isolation, and replay behavior, with CI checks through GitHub Actions.
```

---

# Best Final Recommendation

Build ReliableFlow with a **capstone-based build-and-revise workflow**.

Use the original building plan as the north star, but revise after each capstone based on tests, bugs, API clarity, and demo quality.

The strongest project outcome is:

```text
A reliable backend platform built in controlled releases, with tested worker processing, retry-safe webhook delivery, idempotency, tenant isolation, Docker Compose, CI/CD, debugging notes, and a clear README.
```
