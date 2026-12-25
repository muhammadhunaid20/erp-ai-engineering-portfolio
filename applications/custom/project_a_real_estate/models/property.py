from odoo import models, fields


class Property(models.Model):
    _name = "project.a.property"
    _description = "Project A Property"

    name = fields.Char(required=True)
    postcode = fields.Char()
    expected_price = fields.Float()
    bedrooms = fields.Integer()
    state = fields.Selection(
        [
            ("new", "New"),
            ("available", "Available"),
            ("sold", "Sold"),
        ],
        default="new",
        required=True,
    )
