---
name: zero-privilege-architecture
description: Zero Privilege Architecture. Use when designing or reviewing production infrastructure, deployment pipelines, privileged or break-glass access, runtime immutability, operational automation, or incident recovery.
---

# Zero Privilege Architecture

Eliminate the need for privileged production access through architecture rather than relying on trusted operators.

## Invariants

1. **Controlled change.** Every infrastructure or administrative mutation originates from a governed, automated process. No individual can unilaterally change production.
2. **Immutable and ephemeral.** Runtime components are replaceable instances of a declared desired state. Restore conformity through reconciliation or replacement rather than in-place repair.

Apply these invariants to workloads, hosting infrastructure, control planes, operational tooling and deployment infrastructure.

Distinguish infrastructure mutations from legitimate application state transitions. Business transactions and narrowly scoped reconciliation controllers remain necessary.

## Workflow

### 1. Discover the architecture

Inspect infrastructure definitions, deployment pipelines, identity policies, runtime permissions, operational procedures and recovery mechanisms.

Trace every production mutation path from initiating identity to affected resource, including indirect privilege escalation.

Identify trust boundaries, persistent state and external dependencies.

Completion: every discovered mutation path has an identified initiator, execution identity, authorisation boundary and target. Record inaccessible evidence as unknown.

### 2. Identify violations

Apply every applicable architectural control below.

For each violation, identify the underlying architectural cause, affected resources, exploitation or failure scenario, and evidence.

Prioritise eliminating the capability over restricting its use.

Completion: every applicable control is classified as verified, violated, unknown or not applicable, with supporting evidence.

### 3. Design the target state

Replace privileged operational workflows with declarative, automated capabilities.

Prefer removing privileges entirely before narrowing their scope, reducing their lifetime or adding compensating controls.

Preserve availability, recoverability, data integrity and operational capabilities.

Completion: every violation has a proposed architectural resolution or an explicitly justified exception.

### 4. Implement incrementally

When implementation is requested, migrate towards the target state in independently verifiable increments.

Establish and validate replacement capabilities before removing existing operational access.

Sequence migrations around dependencies, persistent state, compatibility and recovery requirements.

Route production changes through the governed deployment process. Treat the agent itself as an untrusted production operator.

Completion: each implemented increment has automated validation, a recovery mechanism and evidence of the resulting permissions.

### 5. Verify the invariants

Test both permitted operations and rejected mutation paths.

Verify that unauthorised identities cannot alter production, including through indirect privileges, pipeline manipulation, identity impersonation and policy modification.

Verify drift detection, replacement, recovery and emergency access.

Distinguish repository configuration from effective runtime state. A declared policy is not proof of enforcement.

Completion: every changed control has observable evidence or an explicitly documented verification gap.

## Architectural controls

### Controlled change

- Maintain version-controlled desired state.
- Require independent authorisation for production changes.
- Enforce separation of duties through technical controls.
- Bind approvals to the exact change being deployed.
- Route deployments, configuration changes, infrastructure changes and administrative data corrections through governed automation.
- Record provenance, approvals, execution identity and outcomes.
- Account for every alternative mutation interface.

A pull request requirement alone is insufficient if an individual can bypass it, modify the enforcement mechanism or substitute the approved artefact.

### Immutability

- Deploy reproducible, versioned artefacts.
- Pin dependencies and deployment artefacts to immutable identifiers.
- Replace compromised, outdated or drifting runtime components.
- Separate persistent data from disposable execution environments.
- Implement controlled reconciliation for dynamic configuration and infrastructure state.
- Make rollback and forward recovery explicit.
- Bound component lifetimes according to security and operational requirements.

Immutability applies to deployed code and administrative configuration, not legitimate business data.

### Identity and access

- Give humans read-only operational access where required.
- Give workloads unique, narrowly scoped identities.
- Prefer short-lived, automatically issued credentials.
- Restrict credentials to their intended audience, resource and operation.
- Scope observability access to authorised operational information.
- Isolate tenants, workloads and environments.
- Remove unused credentials, permissions and access interfaces.
- Keep production deployment authority outside interactive human and AI agent sessions.

Evaluate effective permissions, including impersonation, credential issuance, role delegation, secret access and the ability to modify authorisation policies.

### Deployment trust boundary

Treat the deployment system as a privileged control plane.

- Isolate build, approval and deployment responsibilities.
- Use isolated, ephemeral build environments.
- Verify artefact provenance and integrity.
- Enforce security policies independently of application code.
- Scope deployment identities to their intended environments and resources.
- Protect pipeline definitions, runners, registries, signing identities and approval mechanisms.
- Keep audit evidence outside the control of the identity performing the deployment.
- Include the deployment system itself in the threat model.

Moving privilege into an unrestricted pipeline relocates the problem rather than resolving it.

### Operational automation

Convert recurring privileged operations into narrowly scoped, auditable capabilities.

- Expose typed operational actions with validated inputs.
- Automate deployment, scaling, restart, certificate rotation, secret rotation, backup and recovery.
- Reconcile declared desired state continuously.
- Bound automated remediation by policy and blast radius.
- Require idempotency, concurrency protection and observable outcomes.
- Give each controller only the permissions its reconciliation responsibilities require.

Prefer expressing operational intent over exposing arbitrary command execution.

### Observability

Make production diagnosable without interactive runtime access.

- Export structured logs, metrics, traces and security events.
- Prefer outbound telemetry over privileged remote inspection.
- Collect sufficient diagnostic context at the source.
- Detect configuration drift and anomalous runtime behaviour.
- Protect telemetry integrity and confidentiality.
- Redact secrets and sensitive business data.
- Keep security and audit evidence independently accessible.

Diagnostic insufficiency is an architectural gap to resolve through instrumentation.

### Secrets and persistent data

- Issue and distribute secrets through workload identities and controlled secret-management mechanisms.
- Scope decryption authority to intended recipients.
- Automate credential rotation and revocation.
- Separate secret-management, deployment and application responsibilities.
- Protect backups through independent access boundaries.
- Verify restoration and data integrity.
- Route schema migrations and administrative data corrections through reviewed, auditable operations.

Preserve persistent data across runtime replacement. Treat destructive migrations as separately governed changes.

### Emergency access

Provide a tested break-glass mechanism for incidents that cannot be resolved through existing automation.

Emergency access requires:

- Explicit justification.
- Independent authorisation.
- Narrow resource and permission scope.
- Automatic expiry.
- Independently retained audit evidence.
- A defined containment and recovery procedure.

After emergency access, revoke temporary authority, rotate potentially exposed credentials and restore affected components from a verified desired state.

Validate persistent data integrity before declaring recovery.

### Supply chain

- Produce verifiable build provenance.
- Maintain software bills of materials.
- Scan dependencies and deployable artefacts.
- Verify signatures and attestations at deployment.
- Enforce admission policies outside the artefact producer's authority.
- Rebuild and redeploy affected components when vulnerabilities are discovered.

Establish trust from source revision through build execution to the running artefact.

## Decision heuristic

For every proposed privileged capability, evaluate in order:

1. Can architecture eliminate the capability?
2. Can declarative reconciliation replace it?
3. Can a governed deployment perform it?
4. Can a narrowly scoped controller perform it?
5. Does it require temporary emergency access?

Select the first viable option.

Document exceptions with their owner, justification, residual risk, compensating controls, expiry and removal criteria.

## Agent execution boundary

Apply Zero Privilege to the agent performing this work.

Use read-only discovery, repository changes and governed deployment workflows.

Do not bypass approval controls, grant yourself privileges, retrieve unnecessary production secrets or directly mutate production to demonstrate architectural compliance.

When blocked by an access boundary, identify the missing governed capability and report it as an architectural finding.

## Reporting

For architecture reviews, produce:

- Current architecture and trust boundaries.
- Violations with severity and supporting evidence.
- Target architecture.
- Prioritised remediation plan with dependencies.
- Verification gaps and architectural exceptions.

For implementation tasks, additionally report:

- Implemented changes.
- Validation results.
- Remaining mutation paths.
- Migration and recovery requirements.

Measure progress using eliminated mutation paths, reduced privilege, verified enforcement and recoverability rather than the number of security controls introduced.

Declare Zero Privilege compliance only on observed enforcement.

## References

- Thijs Ebbers and Diana Iordan, ING, "Zero Privilege Architectures", KubeCon Europe 2023: https://www.youtube.com/watch?v=CPh5RsSv8cI. This skill is an interpretation of that talk, not an official ING standard.
