# Dependency direction and crate boundaries

## Dependency direction

The preferred direction, which the repository's established direction overrides unless that direction is demonstrably defective:

```text
domain
    <- application
    <- transport and infrastructure adapters
    <- bootstrap and binaries
```

Inner layers see domain and application types only. These belong to the adapters: transport frameworks such as Axum, SQLx and database row types, provider SDKs, storage clients, queue implementations, OpenTelemetry implementations, and concrete application bootstrap types.

An application service depends on narrow ports owned by the application or domain boundary. Concrete adapters implement those ports. Unrelated features stay independent of each other.

## Modules or crates

Modules give conceptual clarity. A crate earns its place by creating a meaningful boundary:

- sharing an application use case between server and worker binaries
- isolating heavy dependencies such as Axum, SQLx, provider clients, storage clients, or OpenTelemetry
- keeping frequently changed adapter code from invalidating stable core code
- enforcing dependency direction
- improving local incremental compilation
- improving `sccache` reuse in continuous integration
- supporting independent feature flags or platform requirements

A common structure:

```text
feature-core
    domain modules
    application modules
    ports
feature-http
    Axum routes, handlers, and data-transfer objects
feature-postgres
    SQLx persistence and transaction adapters
feature-provider
    external provider adaptation
```

Prefer modules within one `feature-core` crate when domain and application logic evolve together and stay lightweight.

Before introducing a new crate, state:

1. The dependency or recompilation boundary it creates.
2. The heavy dependency it isolates.
3. The binaries or features that reuse it.
4. Why a module in an existing crate is insufficient.

## Compile time

Optimise for local incremental compilation and high `sccache` reuse in continuous integration. Clean-build crate count is secondary.

Keep frequently changing adapter code at the leaves of the dependency graph. Keep widely depended-upon crates small, stable, light on framework dependencies, conservative in their public API, and free of volatile generated inputs.

Each of these costs every consumer of a crate, so weigh it before adding one: a large shared crate that attracts dependencies, public generics, a concrete adapter type reaching an application API, an optional feature that pulls a heavy dependency into unrelated crates, a build script or procedural macro in a frequently edited core crate.

Restructure crates for a stated architectural, reuse or incremental-compilation benefit.
