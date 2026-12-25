import ast
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
REQUIRED = [
    "README.md",
    "ai-platform/mcp/server.py",
    "ai-platform/mcp/Dockerfile",
    "deployment/ai-services.compose.yaml",
    "deployment/compose.yaml",
    "applications/odoo/ai_odoo20/__manifest__.py",
]


def test_required_files_exist():
    for path in REQUIRED:
        assert (ROOT / path).is_file(), path


def test_python_files_parse():
    for path in ROOT.rglob("*.py"):
        if ".git" in path.parts or "__pycache__" in path.parts or ".venv" in path.parts:
            continue
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def test_addon_manifest_is_valid():
    manifest = ast.literal_eval(
        (ROOT / "applications/odoo/ai_odoo20/__manifest__.py").read_text(encoding="utf-8")
    )
    assert manifest["name"]
