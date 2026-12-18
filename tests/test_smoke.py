import ast
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
REQUIRED = [
    "README.md",
    "mcp-platform/server.py",
    "mcp-platform/Dockerfile",
    "infrastructure/templates/odoo/docker-compose.yml",
    "applications/odoo/ai_odoo20/__manifest__.py",
]


def test_required_files_exist():
    for f in REQUIRED:
        assert (ROOT / f).exists(), f


def test_python_files_parse():
    for p in ROOT.rglob("*.py"):
        if ".git" in p.parts or "__pycache__" in p.parts:
            continue
        ast.parse(p.read_text(encoding="utf-8"), filename=str(p))


def test_addon_manifest_is_valid():
    manifest = ast.literal_eval(
        (ROOT / "applications/odoo/ai_odoo20/__manifest__.py").read_text(encoding="utf-8")
    )
    assert manifest["name"]
