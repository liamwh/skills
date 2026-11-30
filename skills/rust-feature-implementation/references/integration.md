# Integration points

A feature is complete when every entrypoint it serves reaches it in production. Trace the reference slice through each item below before creating files.

## One workflow, several entrypoints

Several adapters may trigger one business behaviour:

```text
HTTP upload ─┐
webhook ─────┼─> Import application service
worker ──────┘
```

The adapters stay separate entrypoints while the shared use case is implemented once. Keep these distinct from each other:

- provider-specific adaptation
- transport-specific validation
- shared application orchestration
- core domain rules
- infrastructure implementation

## Extension-point checklist

Locate every integration point the feature needs:

- routes, handlers, controllers, RPC definitions, CLI commands, or worker consumers
- request and response types
- authentication, authorisation, and tenant resolution
- application service registration
- repository and external-system ports
- concrete persistence, queue, storage, and provider adapters
- database schema, indexes, constraints, and migrations
- transaction manager or unit-of-work abstractions
- background jobs, outbox messages, schedulers, projectors, or event handlers
- configuration and secrets
- feature flags
- dependency-construction or bootstrap code
- frontend loaders, actions, pages, components, and client hooks
- test fixtures, factories, mocks, generated code, and local-development setup

Search for tests and helper code that mirror production wiring; they show what production construction requires.
