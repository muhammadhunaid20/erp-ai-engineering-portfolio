# AI Odoo 20 operations runbook

Commands run from the repository root against the optional development stack in
`deployment/compose.yaml`. They were executed as written on a disposable copy of
that stack on 2026-12-30. For a separately managed Odoo, use the same order with
that deployment's own tools and change process.

```bash
umask 077
dc() { docker compose --env-file "${DEPLOYMENT_ENV_FILE:-deployment/.env}" -f deployment/compose.yaml "$@"; }
```

## Fresh machine

Needs Git, Bash, curl, OpenSSL, Docker Engine and Docker Compose v2.

```bash
git clone https://github.com/muhammadhunaid20/erp-ai-engineering-portfolio.git
cd erp-ai-engineering-portfolio
./deployment/start-ai-services.sh   # reuses a running Ollama, otherwise starts one
./deployment/setup-odoo20-dev.sh    # new database, restricted login, addon, web service
```

The setup script generates `deployment/.env` and prints where the administrator
password is. It stops without changing anything if this Compose project already has
containers. If it fails part-way, inspect the project before removing anything.

Then open **Settings > AI Odoo 20**, choose Ollama, model `qwen2.5:1.5b` and endpoint
`http://ollama:11434`, and use **Test Connection**.

## Back up

A usable backup is the database, the filestore and the code revision together. The
database contains the provider API key in plain text, so treat every backup as a secret
and store it outside the repository.

```bash
B="$HOME/odoo20-backup-$(date +%Y%m%d-%H%M%S)"; mkdir -p "$B"
dc stop web
dc exec -T db pg_dump -U odoo -Fc odoo20_ai_test > "$B/database.dump"
dc run --rm --no-deps -T --entrypoint tar web -C /var/lib/odoo -czf - filestore/odoo20_ai_test > "$B/filestore.tgz"
git rev-parse HEAD > "$B/code-revision.txt"
(cd "$B" && sha256sum database.dump filestore.tgz code-revision.txt > SHA256SUMS)
dc up -d web
```

## Test a restore

Restore beside the live database, never over it. On a new server first create the roles
`ai_odoo_app` and `ai_rag_owner`: PostgreSQL dumps do not contain roles.

```bash
(cd "$B" && sha256sum -c SHA256SUMS)
dc exec -T db psql -U odoo -d postgres -c "CREATE DATABASE odoo20_restore_test"
dc exec -T db pg_restore --exit-on-error -U odoo -d odoo20_restore_test < "$B/database.dump"
dc exec -T db psql -U odoo -d postgres -c "GRANT CONNECT, TEMPORARY ON DATABASE odoo20_restore_test TO ai_odoo_app"
dc run --rm --no-deps -T --entrypoint sh web -c 'mkdir -p /var/lib/odoo/filestore/odoo20_restore_test && tar -C /var/lib/odoo/filestore/odoo20_restore_test --strip-components=2 -xzf -' < "$B/filestore.tgz"
```

Check that you can sign in, that an attachment opens, and that both RAG tables still
belong to `ai_rag_owner` with forced row-level security:

```bash
dc exec -T db psql -U odoo -d odoo20_restore_test -c "SELECT relname, pg_get_userbyid(relowner), relforcerowsecurity FROM pg_class WHERE relname IN ('ai_knowledge_chunks', 'ai_tool_audit')"
```

A restored copy still contains real scheduled actions and mail servers. Disable them
before starting a web service on it.

## Upgrade the addon

1. Back up as above.
2. Update the code to the reviewed commit.
3. Upgrade, then start the service:

```bash
dc stop web
dc run --rm --no-deps web odoo -d odoo20_ai_test -u ai_odoo20 --stop-after-init
dc up -d web
```

Version 20.0.1.14.0 binds the stored provider key to its provider and endpoint; the upgrade
does this for an existing key. Text chunks now keep their line breaks. Documents that contain
lists or headings should be ingested again, so that each item is checked as its own statement.

Upgrading to 20.0.1.13.0 moves the provider key out of `ir.config_parameter` into a
model that no user can read over RPC, and deletes the old parameter.

## Roll back

Rolling back means restoring the backup **and** checking out the revision in
`code-revision.txt`. Odoo has no down-migrations.

If only the code is rolled back from 20.0.1.13.0, the older version cannot find the
moved provider key: an administrator must enter it again, and that version again
exposes the key to administrators. Prefer the full restore.

## Change the embedding model

Vectors from different models are not comparable, even at the same dimension. Every
chunk must be embedded again, so keep the source documents. Back up first, rehearse on a
restored copy, and keep Odoo stopped until re-ingestion finishes.

**Same dimension (768):** delete the project's chunks, set the model in both places
(`ai_odoo20.embedding_model` in Odoo, `EMBEDDING_MODEL` for MCP), and ingest again.

**Different dimension:** also change `EMBEDDING_DIMENSIONS` in
`applications/odoo/ai_odoo20/models/knowledge_rag.py` and in the MCP environment, and
`VECTOR(768)` in `ai-platform/mcp/migrations/001_knowledge_and_audit.sql`. Then run the
statements below. **They delete every stored chunk of every project.** pgvector's HNSW
index accepts at most 2000 dimensions for `vector`.

```bash
dc exec -T db psql -U odoo -d odoo20_ai_test -v ON_ERROR_STOP=1 -v dimensions=1024 <<'SQL'
BEGIN;
SET ROLE ai_rag_owner;
DROP INDEX ai_knowledge_embedding_hnsw_idx;
TRUNCATE ai_knowledge_chunks;
ALTER TABLE ai_knowledge_chunks ALTER COLUMN embedding TYPE vector(:dimensions);
CREATE INDEX ai_knowledge_embedding_hnsw_idx ON ai_knowledge_chunks USING hnsw (embedding vector_cosine_ops);
COMMIT;
SQL
```

Until the code, model and column agree, retrieval fails closed: the addon rejects
vectors of the wrong size.

## Pin images for a release

Image tags and Ollama model tags are mutable. The defaults follow the tags for
convenience; a release should set digests in `deployment/.env` (`ODOO_IMAGE`,
`POSTGRES_IMAGE`) and in the environment of `start-ai-services.sh` (`OLLAMA_IMAGE`).

```bash
docker image inspect odoo:20.0 pgvector/pgvector:pg16 ollama/ollama --format '{{join .RepoDigests " "}}'
```

References resolved on the validation machine on 2026-12-30:

| Reference | Resolved to |
|---|---|
| `odoo:20.0` | `odoo@sha256:6db78f0b6876775dca62bd693b847e589b0c6b9c49ff5dea3a805c0f614d0655` |
| `pgvector/pgvector:pg16` | `pgvector/pgvector@sha256:e6d8e5e37ceb25639628e11ca011b90ff6f2b7beb9c2698b2575f3b0038a4c30` |
| `ollama/ollama:latest` | `ollama/ollama@sha256:d77166071334b4e4f1047054cbf9492e444b2d34dcd4b4dea571ef3aeeed896d` |
| `qwen2.5:1.5b` | model ID `65ec06548149` |
| `nomic-embed-text:latest` | model ID `0a109f422b47` |

The `odoo:20.0` tag has already moved: CI resolved it to
`odoo@sha256:839a056252415d56c130ac520c2fdb0cca2d851ad6c9d5f5eccce94f047aa5be` on 2026-12-31.

`start-ai-services.sh` keeps installed models; set `AI_REFRESH_MODELS=1` to pull again.
Playwright and Chromium are used only by the browser acceptance test. They are not
runtime dependencies of the addon.
