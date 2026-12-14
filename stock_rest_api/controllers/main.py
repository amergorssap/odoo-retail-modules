import json
import logging

from odoo import fields, http
from odoo.exceptions import AccessError
from odoo.http import Response, request

_logger = logging.getLogger(__name__)

MAX_LIMIT = 500


class StockApiController(http.Controller):

    # ---------------------------------------------------------------- helpers
    def _json(self, data, status=200):
        return Response(
            json.dumps(data, default=str),
            status=status,
            content_type="application/json; charset=utf-8",
        )

    def _error(self, message, status):
        return self._json({"error": message}, status=status)

    def _authenticate(self):
        """Return an environment running as the key's user, or None."""
        key = request.httprequest.headers.get("X-API-Key")
        api_key = request.env["stock.api.key"].sudo()._authenticate(key)
        if not api_key:
            return None
        api_key.write({"last_used": fields.Datetime.now()})
        return request.env(user=api_key.user_id.id, su=False)

    def _get_warehouse(self, env, code):
        if not code:
            return env["stock.warehouse"]
        return env["stock.warehouse"].search([("code", "=", code)], limit=1)

    def _serialize(self, product):
        return {
            "id": product.id,
            "name": product.display_name,
            "default_code": product.default_code or None,
            "barcode": product.barcode or None,
            "uom": product.uom_id.name,
            "list_price": product.lst_price,
            "qty_available": product.qty_available,
            "free_qty": product.free_qty,
            "incoming_qty": product.incoming_qty,
            "outgoing_qty": product.outgoing_qty,
        }

    # ----------------------------------------------------------------- routes
    @http.route("/api/v1/stock", type="http", auth="public", methods=["GET"], csrf=False)
    def stock_list(self, warehouse=None, limit=100, offset=0, **kwargs):
        """List storable products with stock, optionally for one warehouse.

        Query parameters: warehouse (code), limit (max 500), offset.
        """
        env = self._authenticate()
        if env is None:
            return self._error("Invalid or missing API key", 401)
        try:
            limit = max(1, min(int(limit), MAX_LIMIT))
            offset = max(0, int(offset))
        except ValueError:
            return self._error("limit and offset must be integers", 400)

        try:
            wh = self._get_warehouse(env, warehouse)
            if warehouse and not wh:
                return self._error(f"Warehouse '{warehouse}' not found", 404)
            Product = env["product.product"].with_context(warehouse=wh.id or False)
            domain = [("detailed_type", "=", "product")]
            total = Product.search_count(domain)
            products = Product.search(domain, limit=limit, offset=offset, order="id")
            return self._json({
                "warehouse": wh.code or None,
                "count": total,
                "limit": limit,
                "offset": offset,
                "items": [self._serialize(p) for p in products],
            })
        except AccessError:
            return self._error("The API user has no access to inventory", 403)

    @http.route(
        "/api/v1/stock/<string:code>", type="http", auth="public", methods=["GET"], csrf=False
    )
    def stock_by_code(self, code, warehouse=None, **kwargs):
        """Return one product found by barcode or internal reference."""
        env = self._authenticate()
        if env is None:
            return self._error("Invalid or missing API key", 401)
        try:
            wh = self._get_warehouse(env, warehouse)
            if warehouse and not wh:
                return self._error(f"Warehouse '{warehouse}' not found", 404)
            product = env["product.product"].with_context(warehouse=wh.id or False).search(
                ["|", ("barcode", "=", code), ("default_code", "=", code)], limit=1
            )
            if not product:
                return self._error(f"Product '{code}' not found", 404)
            data = self._serialize(product)
            data["warehouse"] = wh.code or None
            return self._json(data)
        except AccessError:
            return self._error("The API user has no access to inventory", 403)
