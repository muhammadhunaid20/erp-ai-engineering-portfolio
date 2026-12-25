# ERP runtime validation

Repository unit tests and static checks do not prove that an addon installs or
runs inside its target ERP. This guide separates the lightweight checks from
framework-level runtime evidence.

## Disposable Odoo runtime test

Requirements: Docker Engine/Desktop with Compose v2 and enough memory for one
Odoo server plus PostgreSQL. The harness runs one Odoo version at a time,
uses an isolated temporary PostgreSQL data directory, exposes no host ports,
and removes its containers and volumes on exit.

From the repository root:

```bash
# Odoo 20: installs the addon and runs its Odoo framework tests.
bash ./scripts/test_odoo_runtime.sh

# Odoo 19: performs a clean addon installation and runs any addon tests.
ODOO_VERSION=19.0 ./scripts/test_odoo_runtime.sh
```

The first run downloads the selected official Odoo image. Subsequent runs reuse
the image layers. The harness mounts only the selected adapter read-only; it
does not mount, connect to, or modify the existing ERP deployment, database,
filestore, or shared Ollama services. It does not require Ollama because the
current Odoo 20 security tests do not call an LLM provider.

For an explicit adapter selection, `ODOO_VERSION` and `ODOO_ADDON` must match:
`19.0/ai_odoo19` or `20.0/ai_odoo20`. The runner rejects other combinations.

## What the harness proves

- The official Odoo version image starts against a fresh PostgreSQL database.
- The selected addon is discoverable and can be installed from its repository
  source directory.
- Odoo loads the addon manifest, Python models, security CSV and XML views.
- Odoo 20 executes its addon tests, including workspace owner isolation and
  the unconfigured-provider behavior.

Odoo 19 currently has no addon-specific framework test module, so its runtime
job is a clean-install smoke test, not a comprehensive security test.

## What it does not prove

- Upgrade from every prior addon version or rollback safety.
- Live provider connectivity or generated answers.
- Full record-rule, multi-company, field-level and cross-role authorization
  coverage for every business model.
- ERPNext 15/16 runtime installation or permission behavior.
- Production readiness or compatibility with every patch release / Enterprise
  extension.

## ERPNext runtime validation

ERPNext requires a matching Frappe/ERPNext bench and site. Do not install a
second permanent bench or replace an existing ERP platform just to test an
adapter. Before a release, use an isolated disposable bench/site matching the
exact ERPNext/Frappe major and patch versions, install the corresponding app,
run `bench --site <test-site> install-app <app>`, `bench --site <test-site>
migrate`, and the framework's app test runner. Record the exact image digest,
framework versions, install output and test results. This repository does not
yet automate that ERPNext runtime matrix.

## Test result reporting

Report each adapter independently as one of:

- **Static/package validated** — syntax, manifest/XML, distribution and package
  contents checked.
- **Runtime install validated** — installed successfully in the exact ERP
  major/version test image.
- **Framework tests passed** — adapter's ERP-native tests completed.
- **Security validated** — documented role/record-rule/field/company matrix
  passed with positive and negative test users.
- **Release validated** — upgrade, rollback, backup/restore and provider
  integration evidence recorded.

Never promote a lower level to a higher one based only on repository CI.
