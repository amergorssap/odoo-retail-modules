from collections import defaultdict
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_round


class PurchaseReorderSuggestion(models.TransientModel):
    _name = "purchase.reorder.suggestion"
    _description = "Purchase Reorder Suggestion"

    def _default_warehouse(self):
        return self.env["stock.warehouse"].search(
            [("company_id", "=", self.env.company.id)], limit=1
        )

    warehouse_id = fields.Many2one(
        "stock.warehouse", required=True, default=_default_warehouse
    )
    company_id = fields.Many2one(related="warehouse_id.company_id")
    sales_days = fields.Integer(
        "Sales Period (days)",
        default=30,
        required=True,
        help="Number of past days used to measure the average daily sales.",
    )
    coverage_days = fields.Integer(
        "Coverage (days)",
        default=15,
        required=True,
        help="Number of days of sales the new purchase should cover.",
    )
    categ_ids = fields.Many2many("product.category", string="Product Categories")
    vendor_id = fields.Many2one("res.partner", string="Vendor")
    line_ids = fields.One2many(
        "purchase.reorder.suggestion.line", "wizard_id", string="Suggestions"
    )

    @api.constrains("sales_days", "coverage_days")
    def _check_days(self):
        for wizard in self:
            if wizard.sales_days <= 0 or wizard.coverage_days <= 0:
                raise ValidationError(
                    _("Sales period and coverage must be greater than zero.")
                )

    @api.model
    def _compute_suggested_qty(self, avg_daily_sales, coverage_days, min_qty, forecast_qty):
        """Quantity needed to cover the coverage period plus the minimum stock.

        suggested = (average daily sales x coverage days) + minimum - forecast
        """
        return max(avg_daily_sales * coverage_days + min_qty - forecast_qty, 0.0)

    def _product_domain(self, field_prefix=""):
        """Category and vendor filters, prefixed for related models."""
        self.ensure_one()
        domain = []
        if self.categ_ids:
            domain.append((f"{field_prefix}categ_id", "child_of", self.categ_ids.ids))
        if self.vendor_id:
            domain.append((f"{field_prefix}seller_ids.partner_id", "=", self.vendor_id.id))
        return domain

    def _get_sold_quantities(self):
        """Return {product_id: quantity delivered to customers in the period}."""
        self.ensure_one()
        date_from = fields.Datetime.now() - timedelta(days=self.sales_days)
        domain = [
            ("state", "=", "done"),
            ("date", ">=", date_from),
            ("location_dest_id.usage", "=", "customer"),
            ("location_id", "child_of", self.warehouse_id.view_location_id.id),
            ("product_id.detailed_type", "=", "product"),
        ] + self._product_domain("product_id.")
        groups = self.env["stock.move"].read_group(
            domain, ["product_qty:sum"], ["product_id"], lazy=False
        )
        return {g["product_id"][0]: g["product_qty"] for g in groups}

    def _get_min_quantities(self):
        """Return {product_id: minimum quantity} from reordering rules."""
        self.ensure_one()
        orderpoints = self.env["stock.warehouse.orderpoint"].search(
            [("warehouse_id", "=", self.warehouse_id.id)]
            + self._product_domain("product_id.")
        )
        result = defaultdict(float)
        for orderpoint in orderpoints:
            result[orderpoint.product_id.id] += orderpoint.product_min_qty
        return result

    def _get_vendor(self, product):
        sellers = product.seller_ids.filtered(
            lambda s: (not s.company_id or s.company_id == self.company_id)
            and (not s.product_id or s.product_id == product)
        )
        if self.vendor_id:
            sellers = sellers.filtered(lambda s: s.partner_id == self.vendor_id)
        return sellers.sorted("sequence")[:1].partner_id

    def action_compute(self):
        self.ensure_one()
        sold = self._get_sold_quantities()
        min_quantities = self._get_min_quantities()
        product_ids = set(sold) | set(min_quantities)
        products = (
            self.env["product.product"]
            .with_context(warehouse=self.warehouse_id.id)
            .browse(sorted(product_ids))
        )

        commands = [(5, 0, 0)]
        for product in products:
            sold_qty = sold.get(product.id, 0.0)
            avg_daily_sales = sold_qty / self.sales_days
            min_qty = min_quantities.get(product.id, 0.0)
            forecast_qty = product.virtual_available
            suggested = self._compute_suggested_qty(
                avg_daily_sales, self.coverage_days, min_qty, forecast_qty
            )
            suggested = float_round(
                suggested,
                precision_rounding=product.uom_id.rounding,
                rounding_method="UP",
            )
            if suggested <= 0:
                continue
            commands.append(
                (0, 0, {
                    "product_id": product.id,
                    "sold_qty": sold_qty,
                    "avg_daily_sales": avg_daily_sales,
                    "qty_available": product.qty_available,
                    "incoming_qty": product.incoming_qty,
                    "forecast_qty": forecast_qty,
                    "min_qty": min_qty,
                    "suggested_qty": suggested,
                    "vendor_id": self._get_vendor(product).id,
                })
            )
        self.line_ids = commands

    def action_create_rfq(self):
        self.ensure_one()
        lines = self.line_ids.filtered(lambda l: l.to_order and l.suggested_qty > 0)
        if not lines:
            raise UserError(_("There are no lines selected to order."))
        missing_vendor = lines.filtered(lambda l: not l.vendor_id)
        if missing_vendor:
            raise UserError(
                _("Set a vendor for these products first:\n%s")
                % "\n".join(missing_vendor.product_id.mapped("display_name"))
            )

        lines_by_vendor = defaultdict(lambda: self.env["purchase.reorder.suggestion.line"])
        for line in lines:
            lines_by_vendor[line.vendor_id] |= line

        orders = self.env["purchase.order"]
        for vendor, vendor_lines in lines_by_vendor.items():
            orders |= self.env["purchase.order"].create({
                "partner_id": vendor.id,
                "company_id": self.company_id.id,
                "picking_type_id": self.warehouse_id.in_type_id.id,
                "origin": _("Reorder Suggestion"),
                "order_line": [
                    (0, 0, {
                        "product_id": line.product_id.id,
                        "product_qty": line.suggested_qty,
                        "product_uom": line.product_id.uom_id.id,
                    })
                    for line in vendor_lines
                ],
            })

        action = self.env["ir.actions.act_window"]._for_xml_id("purchase.purchase_rfq")
        if len(orders) == 1:
            action.update({"views": [(False, "form")], "res_id": orders.id})
        else:
            action["domain"] = [("id", "in", orders.ids)]
        return action


class PurchaseReorderSuggestionLine(models.TransientModel):
    _name = "purchase.reorder.suggestion.line"
    _description = "Purchase Reorder Suggestion Line"
    _order = "vendor_id, product_id"

    wizard_id = fields.Many2one(
        "purchase.reorder.suggestion", required=True, ondelete="cascade"
    )
    to_order = fields.Boolean("Order", default=True)
    product_id = fields.Many2one("product.product", required=True)
    uom_id = fields.Many2one(related="product_id.uom_id")
    sold_qty = fields.Float("Sold", digits="Product Unit of Measure")
    avg_daily_sales = fields.Float("Avg / Day", digits="Product Unit of Measure")
    qty_available = fields.Float("On Hand", digits="Product Unit of Measure")
    incoming_qty = fields.Float("Incoming", digits="Product Unit of Measure")
    forecast_qty = fields.Float("Forecast", digits="Product Unit of Measure")
    min_qty = fields.Float("Minimum", digits="Product Unit of Measure")
    suggested_qty = fields.Float("To Order", digits="Product Unit of Measure")
    vendor_id = fields.Many2one("res.partner", string="Vendor")
