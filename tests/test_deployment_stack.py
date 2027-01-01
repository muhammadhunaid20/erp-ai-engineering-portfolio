"""The development stack must be private by default and keep passwords out of argv."""
import re
from pathlib import Path

DEPLOYMENT = Path(__file__).resolve().parents[1] / "deployment"


def read(name):
    return (DEPLOYMENT / name).read_text(encoding="utf-8")


def test_odoo_is_published_on_loopback_and_images_accept_digests():
    compose = read("compose.yaml")
    assert '"${ODOO_BIND_ADDRESS:-127.0.0.1}:${ODOO_PORT:-8069}:8069"' in compose
    assert "image: ${ODOO_IMAGE:-odoo:20.0}" in compose
    assert "image: ${POSTGRES_IMAGE:-pgvector/pgvector:pg16}" in compose
    assert "image: ${OLLAMA_IMAGE:-ollama/ollama:latest}" in read("ai-services.compose.yaml")


def test_passwords_are_not_command_arguments():
    for name in ("provision-odoo-runtime-role.sh", "setup-odoo20-dev.sh"):
        script = read(name)
        assert not re.search(r"(?:-e|-v)\s+\w*(?:PASSWORD|pass)\w*=", script), name
        assert "umask 077" in script, name


def test_fresh_setup_refuses_an_existing_stack_before_starting_containers():
    script = read("setup-odoo20-dev.sh")
    check = script.index("ps --all --quiet")
    # Also before a new .env with other passwords, or a network, is created.
    assert check < script.index('> "$ENV_FILE"') < script.index("docker network create")
    assert check < script.index("dc up -d --wait db")
    for destructive in ("DROP DATABASE", "down --volumes", "volume rm"):
        assert destructive not in script


def test_bootstrap_reuses_a_running_ollama_service():
    script = read("start-ai-services.sh")
    assert script.index("Reusing the running Ollama container") < script.index("up -d")
