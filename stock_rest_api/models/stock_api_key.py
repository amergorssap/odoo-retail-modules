import hashlib
import secrets

from odoo import _, api, fields, models


class StockApiKey(models.Model):
    _name = "stock.api.key"
    _description = "Stock API Key"
    _order = "name"

    name = fields.Char(required=True, help="Which system uses this key, e.g. POS or website.")
    user_id = fields.Many2one(
        "res.users",
        string="Run As User",
        required=True,
        default=lambda self: self.env.user,
        help="API requests run with this user's access rights. "
        "Use a dedicated user with read-only Inventory access.",
    )
    active = fields.Boolean(default=True)
    key_hash = fields.Char(readonly=True, copy=False, index=True)
    key_prefix = fields.Char("Key Starts With", readonly=True, copy=False)
    last_used = fields.Datetime(readonly=True, copy=False)

    _sql_constraints = [
        ("key_hash_unique", "unique(key_hash)", "API key hash must be unique."),
    ]

    @api.model
    def _hash_key(self, key):
        return hashlib.sha256(key.encode()).hexdigest()

    def _generate_key(self):
        """Create a new key, store only its hash and return the plain key."""
        self.ensure_one()
        key = secrets.token_urlsafe(32)
        self.write({"key_hash": self._hash_key(key), "key_prefix": key[:6]})
        return key

    def action_generate_key(self):
        key = self._generate_key()
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Copy your API key now"),
                "message": _("%s\n\nIt will not be shown again.") % key,
                "type": "warning",
                "sticky": True,
            },
        }

    @api.model
    def _authenticate(self, key):
        """Return the active key record matching ``key``, or an empty recordset."""
        if not key:
            return self.browse()
        return self.sudo().search(
            [("key_hash", "=", self._hash_key(key)), ("active", "=", True)], limit=1
        )
