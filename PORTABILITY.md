# Portability and reproducibility contract

## Product scope

This repository contains custom AI applications, platform adapters and shared engineering services. It does not distribute or provision standard ERP products. ERP adapters are installed into compatible, already-existing host installations. The optional Odoo Compose stack is only a disposable integration-test host.

## Reproducible local Python tests

Use Python 3.12 and an isolated virtual environment:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

The root pytest configuration deliberately limits default discovery to tests/ because framework addon tests require the corresponding host application's runtime. Those tests must run inside a matching host image/runtime, not against the workstation's global Python.

## Shared AI runtime

Run deployment/start-ai-services.sh to create/reuse the ai_shared Docker network and ollama_data volume, start one Ollama instance, wait for readiness and pull the development models. Application containers that need inference must join ai_shared and use http://ollama:11434. Do not create one Ollama instance per adapter.

Model tags are mutable upstream references. A fully repeatable release must record the resolved model digest and container image digests used during validation.

## Existing host integration

Mount the relevant adapter directory directly into the existing application runtime. Do not copy adapters into a second maintained source tree. Configure database/provider endpoints explicitly for the target environment. Never assume Docker service names resolve outside a shared Docker network.

## Runtime data and secrets

.env files, database contents, filestores and downloaded model weights are local runtime state, not source artifacts. Start from the matching .env.example, replace all placeholders, and never commit secrets or private data. Named volumes survive container recreation but are not backups; export and test restores separately.

## Validation levels

A passing Python test suite validates only the tests it executes. Compose config validation validates configuration syntax, not service health. A successful image build validates packaging, not runtime authorization. Each adapter requires an installation, upgrade, functional and permission-isolation test against its declared exact host version and edition before it can be called reproducible or production-ready.

## Known limitations

The repository currently contains mutable container/model tags and version-ranged runtime dependencies. Until image digests, dependency lockfiles and exact host build matrices are committed and tested, the project can target portable setup but cannot claim bit-for-bit reproducibility across machines.
