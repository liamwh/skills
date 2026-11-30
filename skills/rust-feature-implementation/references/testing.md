# Testing at each boundary

Mirror the repository's testing style, and test each responsibility once, at the boundary that owns it.

## Domain tests

Invariants, value-object validation, policy decisions, state transitions.

## Application tests

Use-case orchestration, typed outcomes, idempotency, transaction behaviour, dependency interactions, partial failures, background-work intent. Assert on durable state or meaningful outcomes rather than on the order of mock calls.

## Adapter tests

Conversion of external input, validation, construction of the command or query, mapping of results, delegation to the application boundary. Handlers and workers test conversion and delegation; orchestration is tested once, at the application boundary.

## Integration tests

Real persistence mappings, database constraints, transactions, job or outbox durability, provider adapter contracts where practical, end-to-end registration and discoverability.

## User-interface tests

User-visible behaviour and request integration, following the existing frontend test strategy.
