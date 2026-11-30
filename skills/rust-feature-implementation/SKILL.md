---
name: rust-feature-implementation
description: Implement end-to-end Rust features by discovering, evaluating, and following established architectural patterns. Use when adding or extending use cases, workflows, bounded contexts, or integrations.
---

# Rust feature implementation

Implement a feature end to end by following the repository's own established architecture. Its mature features are architectural evidence: reproduce their intentional conventions and leave their defects out of the new slice.

A feature is a use case, workflow, bounded context or integration that crosses architectural boundaries.

## Terms

A **slice** is one cohesive use case carried through every boundary it needs. It is more than a folder holding one copy of each horizontal layer. A **bounded context** is the larger semantic boundary that groups related slices. A request to create one is implemented as its first slices, and it prescribes no crate layout of its own.

A feature is **large** when it changes persistent state, crosses a process or provider boundary, or adds a crate or a bounded context. Every other feature is **small**.

## Workflow

### 1. Scope the feature

State the requested behaviour in one sentence and classify the feature as small or large.

Scale discovery, planning, abstraction and verification to that size. A small feature answers each later step in one or two lines. Every layer, port, trait, crate, event and transaction abstraction in the new slice traces to a requirement or an established convention of the repository.

Completion: the behaviour and its size are each stated in one line.

### 2. Find the reference slice

Choose the closest mature feature by behaviour. A shared directory name counts for nothing. Match on what matters for the request:

- command or query
- synchronous or asynchronous processing
- transactional requirements
- idempotency and duplicate delivery
- ownership and authorisation
- external providers
- persistence lifecycle
- background processing
- user-visible behaviour

Prefer a feature that is in active use, tested and consistent with current conventions.

When nothing matches, the feature is greenfield: derive it from the recorded architectural decisions, the established dependency boundaries, and the simplest design that meets the requirements. A near-miss feature informs conventions only, never structure.

Completion: one or two reference slices are named with the behaviours they share, or the feature is declared greenfield with the decisions and boundaries it follows.

### 3. Separate conventions from defects

Read the reference slice end to end and sort what it does into conventions to reproduce and defects to leave out. Inspect it for:

- business logic in handlers, controllers, workers or persistence adapters
- the same use-case orchestration duplicated across entrypoints
- arbitrary strings where typed domain values belong
- infrastructure types in domain or application APIs
- read-before-write duplicate checks
- non-atomic database and queue operations
- job ordering implied by enqueue order alone
- service-locator-style application state
- generic abstractions without a use
- broad shared crates that force widespread recompilation
- obsolete compatibility paths
- weak or missing tests

When sources disagree, follow them in this order:

1. Explicit project requirements and recorded architectural decisions.
2. Security, correctness and business invariants.
3. Established intentional architectural conventions.
4. Mature, tested reference implementations.
5. Recency, as the last tie-breaker.

Completion: every convention to reproduce and every defect to leave out is listed, and each disagreement between references is resolved by the order above.

### 4. Trace the integration points

List every place the feature must be wired in to be reachable in production. Follow the reference slice to its last registration point; its tests and helper code often mirror production wiring. Load [references/integration.md](references/integration.md) when the feature adds or changes an entrypoint, a registration, a persisted schema, a job, configuration or a user interface.

Completion: every integration point the reference slice has is present in the new slice or recorded as deliberately absent.

### 5. Design the boundary

Give the slice one cohesive capability. Entry points that trigger the same business behaviour call one application use case. Define it as a narrow typed command or query built from domain and application values, so that invalid states are hard to represent, provider provenance, ownership and tenancy are explicit, the idempotency identity is stable, and the outcome and errors are typed. Provider payloads, HTTP types, database rows and queue schemas stay in the adapters.

Dependencies point inward: domain, then application, then transport and infrastructure adapters, then bootstrap and binaries.

Modules are the default. A crate exists to create a real dependency, reuse or incremental-compilation boundary. Load [references/architecture.md](references/architecture.md) when adding a crate or a port, or when the reference's dependency direction is unclear.

Completion: the use-case input and output types are named, the dependency direction is stated, and each new crate has a stated boundary and the reason a module is insufficient.

### 6. State the guarantees

For each state change, decide before coding:

- what must commit atomically
- which external operations run before or after the transaction
- how retries are handled
- what identifies a duplicate request
- which database constraint enforces uniqueness
- whether jobs or events are persisted transactionally
- whether an outbox is required
- what happens after a partial failure
- whether concurrent duplicate requests are safe

Load [references/consistency.md](references/consistency.md) when the feature writes to persistent state, publishes to a queue, calls an external provider or handles retries.

Completion: each question is answered for every state change, or the feature is recorded as changing no state.

### 7. Present the plan

A small feature's plan names the reference slice, the boundaries it touches and the validation commands.

A large feature's plan adds:

- why the reference is relevant
- the reference defects being left out
- the use-case boundary
- the domain and application types
- the transaction and idempotency strategy
- module and crate placement
- dependency direction
- extension and registration points
- tests to add or update
- obsolete code to remove

Completion: the plan carries every item for the feature's size. Present it, then continue straight to implementation.

### 8. Implement

Follow the repository's conventions for naming, module and crate layout, constructors and visibility, error types, dependency injection, configuration, transactions, tracing, metrics, test doubles, fixtures, migrations, generated code, and registration and bootstrap.

Business rules live in domain or application code. Transport, persistence, provider, queue and user-interface concerns live at the edges.

When a contract or persisted schema changes, update every boundary that participates. Remove the implementations the new slice replaces; a fallback path stays only with a documented compatibility requirement.

Completion: every integration point from step 4 is wired and every replaced implementation is removed.

### 9. Test and verify

Test each responsibility once, at the boundary that owns it, mirroring the repository's testing style. Load [references/testing.md](references/testing.md) when writing a boundary's tests for the first time or choosing between a unit and an integration test.

Run every check the repository applies to the touched boundaries: formatting, unit tests, integration tests, frontend tests, migration validation, generated-code validation, lint with warnings denied, architecture or dependency checks, and the repository's CI commands.

Confirm that:

- the feature is reachable through each intended entrypoint
- production dependency construction includes it
- transaction and idempotency behaviour are correct
- background work is durably initiated
- provider and transport details stay in their adapters
- no duplicated orchestration remains
- each new crate has a stated benefit
- unrelated features do not depend on the new adapters

Completion: each applicable check ran and passed, and each property above is confirmed or recorded as a verification gap.

### 10. Report

Report these lines, all of them for a large feature and the ones that apply for a small feature:

- the reference slice or slices followed, or the greenfield derivation
- the reference defects left out
- entrypoints
- the application use-case location
- the domain and policy location
- persistence and external adapters
- the transaction and idempotency approach
- registration and bootstrap points
- the user-visible surface
- tests and validation commands run
- unresolved architectural limitations

Claim completion only when every required check has run and passed.
