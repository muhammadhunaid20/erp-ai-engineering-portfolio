#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# Create shared Docker prerequisites if missing.
docker network inspect ai_shared >/dev/null 2>&1 || docker network create ai_shared
docker volume inspect ollama_data >/dev/null 2>&1 || docker volume create ollama_data

# Safely replace an existing Ollama container only if it uses our expected volume.
if docker inspect ollama >/dev/null 2>&1; then
    MOUNT="$(docker inspect ollama --format \
      '{{range .Mounts}}{{if eq .Destination "/root/.ollama"}}{{.Name}}{{end}}{{end}}')"

    if [ "$MOUNT" != "ollama_data" ]; then
        echo "ERROR: Existing Ollama container does not use ollama_data."
        echo "No changes made to that container."
        exit 1
    fi

    docker rm -f ollama
fi

docker compose -f deployment/ai-services.compose.yaml up -d

# Reconnect to existing ERPNext networks when those stacks are present.
for network in erpnext15_default erpnext16_default; do
    if docker network inspect "$network" >/dev/null 2>&1; then
        docker network connect "$network" ollama 2>/dev/null || true
    fi
done

# Wait for Ollama API to become ready before downloading models.
echo "Waiting for Ollama server..."
READY=0
for attempt in $(seq 1 60); do
    if docker exec ollama ollama list >/dev/null 2>&1; then
        READY=1
        break
    fi
    sleep 2
done

if [ "$READY" -ne 1 ]; then
    echo "ERROR: Ollama did not become ready."
    docker logs --tail=80 ollama
    exit 1
fi

# Download required models; existing models are reused.
docker exec ollama ollama pull qwen2.5:1.5b
docker exec ollama ollama pull nomic-embed-text

echo
echo "===== SHARED AI SERVICES ====="
docker exec ollama ollama list
docker network inspect ai_shared --format \
  'Network={{.Name}} Containers={{range $id,$c := .Containers}}{{$c.Name}} {{end}}'
