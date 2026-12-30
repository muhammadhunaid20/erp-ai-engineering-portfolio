"""Import the addon's pure-Python model helpers without an Odoo server."""
import importlib
import sys
import types
from pathlib import Path

MODELS = Path(__file__).resolve().parents[1] / "applications/odoo/ai_odoo20/models"
PACKAGE = "ai_odoo20_pure_models"


def load(name):
    if PACKAGE not in sys.modules:
        package = types.ModuleType(PACKAGE)
        package.__path__ = [str(MODELS)]
        sys.modules[PACKAGE] = package
    return importlib.import_module("%s.%s" % (PACKAGE, name))
