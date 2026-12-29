from odoo.tools import config

from . import models
from . import controllers

# Regression tests import odoo.tests and must only load in test-enabled runs.
if config["test_enable"]:
    from . import tests
