# ERP adapter contract

Each adapter owns the platform-specific integration boundary. Shared domain
services must not import Frappe or Odoo modules.

## Required adapter responsibilities

- Identify platform and supported major version.
- Authenticate the active ERP user and resolve roles.
- Check record and field permissions using native ERP APIs.
- Expose narrowly scoped, read-only business-data methods.
- Register native UI, hooks, settings and migrations.
- Emit structured audit events without logging credentials or sensitive payloads.
- Provide health and compatibility checks.
- Package and uninstall without modifying standard ERP source files.

## Shared service boundary

The shared core should accept normalized, permission-filtered data contracts.
It must not connect directly to ERP databases or bypass ERP application APIs.

Initial domain contracts:

- `BusinessContext`: project key, platform, platform version, user reference,
  roles and request correlation ID.
- `EvidenceRecord`: source model/doctype, record reference, permitted fields,
  period and retrieval timestamp.
- `ReconciliationResult`: deterministic balances, difference, status,
  evidence references and explanation metadata.
- `AuditEvent`: actor, project, operation, timestamp, outcome and correlation ID.

## Adapter test gates

For every supported version, test clean installation, upgrade, uninstall,
permission-denied behavior, allowed read behavior, provider failure handling,
and a deterministic reconciliation fixture. A syntax-only package build is
not a substitute for these integration tests.
