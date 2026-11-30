# Transactions, concurrency and idempotency

Design these guarantees before coding and prove them with tests. A pattern that passes a happy-path test can still fail on the first retry.

## Build the guarantee in

- Enforce uniqueness with a database constraint and a stable identifier.
- Persist jobs and events in the same transaction as the state change they belong to, through an outbox when a broker is involved.
- Make a concurrent duplicate request safe by construction.
- Keep avoidable network calls outside database transactions.

## Patterns that fail under retry or concurrency

- Read-before-write duplicate checks.
- Enqueue order treated as execution order.
- A queue publication followed by best-effort compensation.
- In-memory locking relied on for distributed correctness.
- Unstable identifiers such as titles or timestamps.
