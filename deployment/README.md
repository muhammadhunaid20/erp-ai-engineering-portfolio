# Optional shared AI services

This directory deploys reusable AI infrastructure. It does **not** install Odoo, ERPNext, or any other standard ERP platform.

ERP adapters in `applications/` are installed into an existing, separately managed ERP environment. You may use an existing AI provider instead of deploying the local services described here.

## Requirements

- Git
- Docker Engine and Docker Compose v2
- Bash (for the bootstrap script)
- Disk space for the Ollama image and model weights

## Start one shared Ollama service

From the repository root:

```bash
./deployment/start-ai-services.sh
```

The script creates/reuses the `ai_shared` Docker network and `ollama_data` named volume, starts one Ollama container, waits for its API to become ready, and pulls:

- `qwen2.5:1.5b` — development chat model
- `nomic-embed-text` — embeddings model

Model downloads are stored in the Docker volume, not in Git. Re-running the script reuses the volume and already-downloaded model layers.

The default endpoint for containers attached to `ai_shared` is `http://ollama:11434`. The endpoint must be reachable from the ERP backend, not merely from a browser. For an existing ERP deployment, attach only its backend service to the shared network using your deployment's normal change process. Do not create a second Ollama instance for each ERP adapter.

## Existing ERP installation

1. Confirm the installed ERP major version.
2. Follow the matching adapter README under `applications/erpnext/` or `applications/odoo/`.
3. Mount, copy, or install only the adapter directory into the existing platform's supported addon/app path.
4. Restart/reload the existing ERP using its normal operational procedure.
5. Configure the provider endpoint in the ERP adapter's settings.
6. Test with a non-production account and database.

The optional development Compose file at `deployment/compose.yaml` is a disposable Odoo 20 integration harness only. It is not required to install the addon into an existing Odoo deployment and must not be used to replace or modify an existing production stack.

## Verify shared AI services

```bash
docker compose -f deployment/ai-services.compose.yaml ps
docker exec ollama ollama list
docker network inspect ai_shared
```

From an attached backend container, verify that `http://ollama:11434/api/tags` is reachable. Test real inference and user-level ERP permissions separately.

## Configuration and secrets

- The local Ollama service does not require an API key by default.
- Cloud-provider credentials belong in the ERP adapter's supported secret configuration, not in source control.
- Keep local `.env` files, credentials, database dumps, filestores and private business data out of Git.
- Do not expose Ollama's unauthenticated API directly to the public internet.

## Reproducibility boundaries

The default Ollama image reference is `ollama/ollama:latest`, which is mutable and is chosen for convenient development setup, not immutable reproduction. Set `OLLAMA_IMAGE` in the deployment environment to a verified version tag or, preferably for a release, an immutable digest such as `ollama/ollama@sha256:<verified-digest>`. Do not copy an example digest: resolve and record the digest actually tested on the target architecture.

The optional Odoo integration Compose file also uses compatibility tags (`odoo:20.0` and `pgvector/pgvector:pg16`), not immutable image digests. For a release test, record the resolved image digests and platform architecture. Dependabot monitors declared Docker image references and GitHub Actions/Python dependencies; review updates and run CI before merging.

Model tags identify the model versions requested from Ollama but are not, by themselves, a cryptographic pin. For strict archival reproducibility, record the resolved model manifest digest, model configuration and embedding dimensions used by a release. Docker volumes and model weights are machine-local runtime artifacts and are intentionally not copied through Git.
