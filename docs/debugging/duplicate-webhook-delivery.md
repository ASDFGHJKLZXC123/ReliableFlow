# Duplicate Webhook Delivery

## Symptom

A webhook endpoint received the same event payload twice when the delivery worker
retried after a transient network timeout. The receiver processed the action twice,
resulting in duplicate records in the downstream system.

## Root cause

The delivery worker retries on any exception, including cases where the HTTP request
reached the remote host but the connection dropped before the 200 response arrived.
Webhook delivery is inherently at-least-once: the sender cannot know whether the
receiver processed the request before the connection failed, so it must retry.
Receivers that are not idempotent will process the action more than once.

## Fix

The outbound request in `app/services/webhook_delivery_service.py` includes the
`X-ReliableFlow-Delivery-Id` header (the UUID primary key of the `webhook_deliveries`
row) on every attempt.  Because the same `delivery.id` is used for all retry attempts
of the same logical delivery, the receiver can use this stable value as an idempotency
key to detect and discard duplicate calls.

## Test added

`tests/test_webhooks.py` — `test_deliver_webhook_logs_delivery_id_and_job_id` asserts
that the structured log record for a completed delivery carries both `delivery_id` and
`job_id`, confirming the delivery ID is tracked end-to-end.

## Lesson learned

Webhook delivery is inherently at-least-once.  Propagate a stable delivery ID as a
header so receivers can deduplicate without coupling to the sender's retry schedule.
Document the at-least-once guarantee in the API contract so callers know to implement
idempotent handlers from the start.
