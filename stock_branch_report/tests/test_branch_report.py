from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestBranchReport(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.wh_main = cls.env.ref("stock.warehouse0")
        cls.wh_branch = cls.env["stock.warehouse"].create({
            "name": "Branch Test",
            "code": "BRT",
        })
        cls.category = cls.env["product.category"].create({"name": "Report Test"})
        cls.product = cls.env["product.product"].create({
            "name": "Report Test Product",
            "detailed_type": "product",
            "categ_id": cls.category.id,
        })
        Quant = cls.env["stock.quant"]
        Quant._update_available_quantity(cls.product, cls.wh_main.lot_stock_id, 10)
        Quant._update_available_quantity(cls.product, cls.wh_branch.lot_stock_id, 4)

    def _wizard(self, **values):
        vals = {
            "warehouse_ids": [(6, 0, [self.wh_main.id, self.wh_branch.id])],
            "categ_ids": [(6, 0, self.category.ids)],
        }
        vals.update(values)
        return self.env["stock.branch.report.wizard"].create(vals)

    def test_report_values(self):
        wizard = self._wizard()
        values = self.env["report.stock_branch_report.report_branch_stock"]._get_report_values(
            wizard.ids, data=wizard._get_report_data()
        )
        self.assertEqual(len(values["rows"]), 1)
        row = values["rows"][0]
        self.assertEqual(row["product"], self.product)
        self.assertEqual(row["quantities"], [10.0, 4.0])
        self.assertEqual(row["total"], 14.0)
        self.assertEqual(values["grand_total"], 14.0)

    def test_report_renders(self):
        wizard = self._wizard(low_stock_threshold=5)
        html, _report_type = self.env["ir.actions.report"]._render_qweb_html(
            "stock_branch_report.report_branch_stock",
            wizard.ids,
            data=wizard._get_report_data(),
        )
        self.assertIn(b"Report Test Product", html)
        self.assertIn(b"BRT", html)
