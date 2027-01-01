# ERP runtime validation

Repository unit tests and static checks do not prove that an addon installs or
runs inside its target ERP. This guide separates the lightweight checks from
framework-level runtime evidence.

## Disposable Odoo runtime test

Requirements: Docker Engine/Desktop with Compose v2, Python 3, Git, and enough memory for
one Odoo server plus PostgreSQL. From the repository root:

```bash
bash ./scripts/test_odoo_runtime.sh

# Also test the upgrade from the version on develop
MILESTONE1_BASE_SHA="$(git rev-parse origin/develop)" bash ./scripts/test_odoo_runtime.sh
```

The harness accepts AI Odoo 20 only and exits before using Docker for any other version. It
generates its own Compose project name, keeps PostgreSQL in memory, and publishes one port,
on loopback, chosen by Docker. It can therefore run beside an existing Odoo. On exit it
removes only its own containers and volumes. It does not mount or connect to an existing
ERP database or filestore, and it starts no model server.

The browser step installs a pinned Playwright into a temporary environment. Its system
libraries are installed automatically only in CI; elsewhere run
`playwright install-deps chromium` once.

## What the harness proves

- The addon installs, upgrades from the given revision without losing a record,
  uninstalls, and reinstalls on Odoo 20 Community.
- A backup taken before the upgrade restores into a separate database.
- The addon's framework tests pass, including HTTP routes, ownership, company switching,
  field and record rules, credential handling, and diagnostics on real stock moves.
- The knowledge migration can be applied again without losing documents, and the runbook's
  embedding-dimension change works.
- Row-level security holds for the restricted MCP role, and the real MCP tools enforce
  their bounds and audit every decision.
- A non-admin user can use the assistant on the home page, a list, a form and two reports.

## What it does not prove

- Quality of generated answers. That needs [the live evaluation](../../ai-platform/evaluations/README.md).
- Live OpenAI or Anthropic connectivity.
- Permissions of real users in a real deployment.
- Odoo Enterprise, other ERP versions, or production readiness.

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
