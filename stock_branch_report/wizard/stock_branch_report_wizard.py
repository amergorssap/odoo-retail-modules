from odoo import fields, models


class StockBranchReportWizard(models.TransientModel):
    _name = "stock.branch.report.wizard"
    _description = "Stock by Branch Report Wizard"

    def _default_warehouses(self):
        return self.env["stock.warehouse"].search(
            [("company_id", "=", self.env.company.id)]
        )

    warehouse_ids = fields.Many2many(
        "stock.warehouse", string="Warehouses / Branches", default=_default_warehouses
    )
    categ_ids = fields.Many2many("product.category", string="Product Categories")
    hide_zero = fields.Boolean("Hide Products With No Stock", default=True)
    low_stock_threshold = fields.Float(
        "Low Stock Threshold",
        default=0.0,
        help="Quantities at or below this value are highlighted in red.",
    )

    def _get_report_data(self):
        self.ensure_one()
        return {
            "warehouse_ids": self.warehouse_ids.ids,
            "categ_ids": self.categ_ids.ids,
            "hide_zero": self.hide_zero,
            "low_stock_threshold": self.low_stock_threshold,
        }

    def action_print(self):
        self.ensure_one()
        return self.env.ref("stock_branch_report.action_report_branch_stock").report_action(
            self, data=self._get_report_data()
        )
