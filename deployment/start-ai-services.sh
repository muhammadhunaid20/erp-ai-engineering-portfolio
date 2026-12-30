#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# Shared AI prerequisites are independent of any ERP installation.
docker network inspect ai_shared >/dev/null 2>&1 || docker network create ai_shared >/dev/null
docker volume inspect ollama_data >/dev/null 2>&1 || docker volume create ollama_data >/dev/null

# Reuse whichever running container already answers as "ollama" on the shared network,
# whatever its name, instead of starting a second service.
CONTAINER=""
for id in $(docker network inspect ai_shared --format '{{range $id, $c := .Containers}}{{$id}} {{end}}'); do
    if docker inspect "$id" --format '{{json (index .NetworkSettings.Networks "ai_shared").Aliases}}' | grep -q '"ollama"'; then
        CONTAINER="$(docker inspect "$id" --format '{{slice .Name 1}}')"
        break
    fi
done

if [ -n "$CONTAINER" ]; then
    echo "Reusing the running Ollama container: $CONTAINER"
elif docker inspect ollama >/dev/null 2>&1; then
    CONTAINER=ollama
    MOUNT="$(docker inspect ollama --format '{{range .Mounts}}{{if eq .Destination "/root/.ollama"}}{{.Name}}{{end}}{{end}}')"
    if [ "$MOUNT" != "ollama_data" ]; then
        echo "ERROR: A container named ollama exists but does not use the expected ollama_data volume."
        echo "It has been left untouched. Resolve the name/volume conflict manually."
        exit 1
    fi
    NETWORKS="$(docker inspect ollama --format '{{range $name, $config := .NetworkSettings.Networks}}{{$name}} {{end}}')"
    case " $NETWORKS " in
        *" ai_shared "*) ;;
        *) docker network connect ai_shared ollama ;;
    esac
    docker start ollama >/dev/null 2>&1 || true
else
    CONTAINER=ollama
    docker compose -f deployment/ai-services.compose.yaml up -d
fi

echo "Waiting for Ollama server..."
READY=0
for attempt in $(seq 1 60); do
    if docker exec "$CONTAINER" ollama list >/dev/null 2>&1; then
        READY=1
        break
    fi
    sleep 2
done

if [ "$READY" -ne 1 ]; then
    echo "ERROR: Ollama did not become ready."
    docker logs --tail=80 "$CONTAINER"
    exit 1
fi

# Model tags are mutable, so an installed model is kept unless a refresh is requested.
for model in qwen2.5:1.5b nomic-embed-text; do
    if [ "${AI_REFRESH_MODELS:-0}" != "1" ] && docker exec "$CONTAINER" ollama show "$model" >/dev/null 2>&1; then
        echo "Model already installed: $model"
    else
        docker exec "$CONTAINER" ollama pull "$model"
    fi
done

echo
echo "===== SHARED AI SERVICES ====="
docker exec "$CONTAINER" ollama list
docker network inspect ai_shared --format 'Network={{.Name}} Containers={{range $id,$c := .Containers}}{{$c.Name}} {{end}}'
