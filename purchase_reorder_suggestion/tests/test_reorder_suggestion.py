from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestReorderSuggestion(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.warehouse = cls.env.ref("stock.warehouse0")
        cls.vendor = cls.env["res.partner"].create({"name": "Test Vendor"})
        cls.product = cls.env["product.product"].create({
            "name": "Test Rice 5kg",
            "detailed_type": "product",
            "seller_ids": [(0, 0, {"partner_id": cls.vendor.id, "price": 20.0})],
        })
        cls.customer_location = cls.env.ref("stock.stock_location_customers")

        # 35 units in stock, then 30 delivered to a customer -> 5 left.
        cls.env["stock.quant"]._update_available_quantity(
            cls.product, cls.warehouse.lot_stock_id, 35
        )
        move = cls.env["stock.move"].create({
            "name": "Test delivery",
            "product_id": cls.product.id,
            "product_uom": cls.product.uom_id.id,
            "product_uom_qty": 30,
            "location_id": cls.warehouse.lot_stock_id.id,
            "location_dest_id": cls.customer_location.id,
        })
        move._action_confirm()
        move._action_assign()
        move.quantity_done = 30
        move._action_done()

    def test_formula(self):
        wizard = self.env["purchase.reorder.suggestion"]
        self.assertEqual(wizard._compute_suggested_qty(2.0, 10, 5.0, 10.0), 15.0)
        self.assertEqual(wizard._compute_suggested_qty(1.0, 10, 0.0, 50.0), 0.0)

    def test_compute_and_create_rfq(self):
        wizard = self.env["purchase.reorder.suggestion"].create({
            "warehouse_id": self.warehouse.id,
            "sales_days": 30,
            "coverage_days": 15,
        })
        wizard.action_compute()
        line = wizard.line_ids.filtered(lambda l: l.product_id == self.product)
        self.assertEqual(len(line), 1)
        # 30 sold over 30 days = 1/day; 15 days coverage = 15; forecast 5 -> 10
        self.assertAlmostEqual(line.avg_daily_sales, 1.0)
        self.assertAlmostEqual(line.suggested_qty, 10.0)
        self.assertEqual(line.vendor_id, self.vendor)

        wizard.line_ids.filtered(lambda l: l != line).to_order = False
        wizard.action_create_rfq()
        order_line = self.env["purchase.order.line"].search(
            [("product_id", "=", self.product.id)]
        )
        self.assertEqual(order_line.order_id.partner_id, self.vendor)
        self.assertAlmostEqual(order_line.product_qty, 10.0)
