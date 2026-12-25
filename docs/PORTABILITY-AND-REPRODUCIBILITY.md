# Portability and reproducibility

## Product boundary

This repository contains AI adapters and supporting AI services, not ERP platforms.
It does not distribute Odoo or ERPNext source code and does not require a fresh
standard ERP installation. Install the adapter matching the major version of
an ERP that is already installed and managed independently.

| Adapter | Required existing platform |
|---|---|
| `applications/erpnext/ai_erpnext15` | ERPNext 15 / Frappe 15 |
| `applications/erpnext/ai_erpnext16` | ERPNext 16 / Frappe 16 |
| `applications/odoo/ai_odoo19` | Odoo 19 |
| `applications/odoo/ai_odoo20` | Odoo 20 |

An adapter must never replace the ERP executable, database, filestore, authentication,
or business data. The optional Odoo Compose file is a disposable integration
harness, not an installation prerequisite.

## Fresh clone: repository checks

Requirements: Git, Python 3.12, and (for AI service checks) Docker Engine with
Compose v2.

```bash
git clone https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio.git
cd erp-ai-engineering-portfolio
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
python scripts/validate_portability.py
python -m pytest
```

The root `pyproject.toml` limits pytest discovery to the repository's
`tests/` suite. ERP addon tests that require Odoo or Frappe must run inside
their corresponding framework test environment; they are not imported by
ordinary repository pytest.

Equivalent Make targets:

```bash
make install
make check-python
make test
make check-ai-config
```

## Install an adapter into an existing ERP

### Odoo

1. Use the matching Odoo major-version addon directory.
2. Add the adapter's parent directory to the existing Odoo `addons_path`.
3. Mount or copy only the adapter into the existing deployment.
4. Restart the existing Odoo service and update the Apps list.
5. Install the addon from the Odoo Apps interface.
6. Configure the provider endpoint from the ERP backend's network context.

Do not replace the existing Odoo image, Compose project, database, volumes,
or filestore. Follow the adapter README for its exact version and limitations.

### ERPNext

1. Use the matching ERPNext/Frappe major-version app.
2. Add the app to the existing bench's `apps/` directory.
3. Install it into the existing bench environment and target site as documented
   in that adapter's README.
4. Run the documented migration/build steps and restart using the existing
   deployment's process manager.

Do not provision a second ERPNext bench or site solely to install the adapter.

## Optional shared AI infrastructure

The shared Ollama service is independent of ERP applications:

```bash
./deployment/start-ai-services.sh
docker exec ollama ollama list
```

It creates/reuses one Docker network (`ai_shared`) and one persistent volume
(`ollama_data`). Attach only the existing ERP backend service to the network
using that environment's normal change process. The service hostname is
`http://ollama:11434` from containers on that network.

For cloud providers, use the adapter's supported secret configuration instead.
Never commit local environment files, API keys, database dumps, filestores,
or model data.

## Reproducibility contract

- Python repository test dependency is pinned in `requirements-dev.txt`.
- CI uses Python 3.12 and installs the same test requirements.
- pytest discovery is scoped to `tests/`; framework-specific tests run in
  their framework environments.
- Compose and Docker build inputs are kept in version control.
- Runtime secrets and business data remain outside the repository.
- Ollama model weights are stored in a persistent Docker volume, not Git.
- ERP adapter compatibility is tied to the exact major version in each README.

For archival/release-grade reproducibility, release automation should additionally
record immutable container image digests, resolved model manifest digests,
Python lockfiles for each deployable service, and exact ERP/Frappe patch versions.
A mutable upstream model tag or container tag alone is not an immutable artifact.

## Validation limits

Passing repository CI proves only the static checks, unit tests, Compose
configuration validation, and MCP image build defined by the workflow. It does
not prove clean install/upgrade on all four ERP versions, live provider inference,
record-rule isolation, multi-company security, backups, or production readiness.
Those require disposable instances of each exact supported ERP version and
explicit integration/security test evidence.
