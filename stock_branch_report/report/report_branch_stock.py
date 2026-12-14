from collections import defaultdict

from odoo import api, fields, models


class ReportBranchStock(models.AbstractModel):
    _name = "report.stock_branch_report.report_branch_stock"
    _description = "Stock by Branch Report"

    @api.model
    def _get_quantities(self, warehouses, categ_ids):
        """Return {product_id: {warehouse_id: on-hand quantity}}."""
        base_domain = [
            ("location_id.usage", "=", "internal"),
            ("product_id.detailed_type", "=", "product"),
        ]
        if categ_ids:
            base_domain.append(("product_id.categ_id", "child_of", categ_ids))

        quantities = defaultdict(dict)
        Quant = self.env["stock.quant"]
        for warehouse in warehouses:
            domain = base_domain + [
                ("location_id", "child_of", warehouse.view_location_id.id)
            ]
            groups = Quant.read_group(domain, ["quantity:sum"], ["product_id"], lazy=False)
            for group in groups:
                quantities[group["product_id"][0]][warehouse.id] = group["quantity"]
        return quantities

    @api.model
    def _get_report_values(self, docids, data=None):
        data = data or {}
        Warehouse = self.env["stock.warehouse"]
        warehouses = Warehouse.browse(data.get("warehouse_ids") or []).exists()
        if not warehouses:
            warehouses = Warehouse.search([("company_id", "=", self.env.company.id)])
        hide_zero = data.get("hide_zero", True)
        threshold = data.get("low_stock_threshold", 0.0)

        quantities = self._get_quantities(warehouses, data.get("categ_ids") or [])
        products = self.env["product.product"].browse(list(quantities)).sorted("display_name")

        rows = []
        warehouse_totals = dict.fromkeys(warehouses.ids, 0.0)
        for product in products:
            per_warehouse = [quantities[product.id].get(wh.id, 0.0) for wh in warehouses]
            total = sum(per_warehouse)
            if hide_zero and not any(per_warehouse):
                continue
            for wh, qty in zip(warehouses, per_warehouse):
                warehouse_totals[wh.id] += qty
            rows.append({
                "product": product,
                "quantities": per_warehouse,
                "total": total,
            })

        return {
            "doc_ids": docids,
            "doc_model": "stock.branch.report.wizard",
            "docs": self.env["stock.branch.report.wizard"].browse(docids),
            "company": self.env.company,
            "warehouses": warehouses,
            "rows": rows,
            "warehouse_totals": [warehouse_totals[wh.id] for wh in warehouses],
            "grand_total": sum(warehouse_totals.values()),
            "threshold": threshold,
            "print_date": fields.Datetime.context_timestamp(self, fields.Datetime.now()),
        }
