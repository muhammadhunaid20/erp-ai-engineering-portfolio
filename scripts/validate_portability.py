#!/usr/bin/env python3
"""Fast, dependency-free checks for repository portability contracts."""
from pathlib import Path
import ast
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    "applications/erpnext/ai_erpnext15/pyproject.toml",
    "applications/erpnext/ai_erpnext16/pyproject.toml",
    "applications/odoo/ai_odoo19/__manifest__.py",
    "applications/odoo/ai_odoo20/__manifest__.py",
    "ai-platform/mcp/Dockerfile",
    "ai-platform/mcp/requirements.txt",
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
    print("\n".join(f"- {e}" for e in errors))
    sys.exit(1)

print(f"PORTABILITY CHECK PASSED: {len(REQUIRED)} required paths, Odoo manifests, XML files and active documentation checked.")
print("This is a static repository check; it does not certify runtime compatibility with an ERP installation.")
