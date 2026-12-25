#!/usr/bin/env python3
"""Fast, dependency-free checks for repository portability contracts."""
from pathlib import Path
import ast
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    "applications/erpnext/ai_erpnext15/pyproject.toml",
    "applications/erpnext/ai_erpnext16/pyproject.toml",
    "applications/odoo/ai_odoo19/__manifest__.py",
    "applications/odoo/ai_odoo20/__manifest__.py",
    "ai-platform/mcp/Dockerfile",
    "ai-platform/mcp/.dockerignore",
    "ai-platform/mcp/requirements.txt",
    "ai-platform/mcp/requirements.lock",
    "ai-platform/mcp/migrations/001_knowledge_and_audit.sql",
    "deployment/ai-services.compose.yaml",
    "deployment/start-ai-services.sh",
]
STALE = [
    "infrastructure/templates/odoo/docker-compose.yml",
    "mcp-platform/",
    "mcp-platform\\",
]
errors = []

for item in REQUIRED:
    if not (ROOT / item).is_file():
        errors.append(f"Missing required file: {item}")

for rel in ("applications/odoo/ai_odoo19/__manifest__.py",
            "applications/odoo/ai_odoo20/__manifest__.py"):
    path = ROOT / rel
    if path.exists():
        try:
            ast.literal_eval(path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"Invalid Odoo manifest {rel}: {exc}")

for path in ROOT.rglob("*.xml"):
    if any(part in {".git", ".venv", "node_modules"} for part in path.parts):
        continue
    try:
        ET.parse(path)
    except Exception as exc:
        errors.append(f"Invalid XML {path.relative_to(ROOT)}: {exc}")

# The MCP image must install from a complete hash lock and run without root.
dockerfile = ROOT / "ai-platform/mcp/Dockerfile"
if dockerfile.exists():
    docker_text = dockerfile.read_text(encoding="utf-8")
    if "COPY requirements.lock ." not in docker_text:
        errors.append("MCP Dockerfile must copy requirements.lock.")
    if "--require-hashes -r requirements.lock" not in docker_text:
        errors.append("MCP Dockerfile must install dependencies with --require-hashes.")
    if "USER app" not in docker_text:
        errors.append("MCP Dockerfile must switch to the unprivileged 'app' user.")
    if "COPY --chown=app:app server.py knowledge.py ./" not in docker_text:
        errors.append("MCP application files must be owned by the unprivileged app user.")

lockfile = ROOT / "ai-platform/mcp/requirements.lock"
if lockfile.exists():
    lock_text = lockfile.read_text(encoding="utf-8")
    package_pins = re.findall(r"(?m)^([A-Za-z0-9_.-]+)==([^\\s]+) \\\\?$", lock_text)
    if not package_pins:
        # uv's generated format places a continuation marker after each pin.
        package_pins = re.findall(r"(?m)^([A-Za-z0-9_.-]+)==([^\\s]+) \\\\$", lock_text)
    if not package_pins or "--hash=sha256:" not in lock_text:
        errors.append("MCP lockfile must contain exact package pins and SHA-256 hashes.")
    if re.search(r"(?m)^[A-Za-z0-9_.-]+>=", lock_text):
        errors.append("MCP lockfile contains an unpinned lower-bound dependency.")

dockerignore = ROOT / "ai-platform/mcp/.dockerignore"
if dockerignore.exists():
    ignore_text = dockerignore.read_text(encoding="utf-8")
    for pattern in (".env", ".venv/", "__pycache__/", ".git/"):
        if pattern not in ignore_text:
            errors.append(f"MCP .dockerignore must exclude {pattern}")

active_docs = [
    ROOT / "Makefile",
    ROOT / "README.md",
    ROOT / "deployment/README.md",
    ROOT / "applications/odoo/ai_odoo20/README.md",
    ROOT / "ai-platform/mcp/README.md",
]
for path in active_docs:
    if path.exists():
        text = path.read_text(encoding="utf-8")
        for stale in STALE:
            if stale in text:
                errors.append(f"Stale path reference in {path.relative_to(ROOT)}: {stale}")

if errors:
    print("PORTABILITY CHECK FAILED")
    print("\\n".join(f"- {e}" for e in errors))
    sys.exit(1)

print(f"PORTABILITY CHECK PASSED: {len(REQUIRED)} required paths, Odoo manifests, XML files, MCP hash lock, image hardening and active documentation checked.")
print("This is a static repository check; it does not certify runtime compatibility with an ERP installation.")
