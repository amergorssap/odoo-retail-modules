import json

from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestStockApi(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.warehouse = cls.env.ref("stock.warehouse0")
        cls.product = cls.env["product.product"].create({
            "name": "API Test Product",
            "detailed_type": "product",
            "barcode": "6281000000017",
            "default_code": "API-001",
        })
        cls.env["stock.quant"]._update_available_quantity(
            cls.product, cls.warehouse.lot_stock_id, 12
        )
        cls.api_key = cls.env["stock.api.key"].create({
            "name": "Test POS",
            "user_id": cls.env.ref("base.user_admin").id,
        })
        cls.key = cls.api_key._generate_key()

    def _get(self, url, key=None):
        headers = {"X-API-Key": key} if key else {}
        return self.url_open(url, headers=headers)

    def test_missing_key(self):
        response = self._get("/api/v1/stock")
        self.assertEqual(response.status_code, 401)

    def test_wrong_key(self):
        response = self._get("/api/v1/stock", key="wrong-key")
        self.assertEqual(response.status_code, 401)

    def test_key_is_hashed(self):
        self.assertNotEqual(self.api_key.key_hash, self.key)
        self.assertEqual(self.api_key.key_prefix, self.key[:6])

    def test_product_by_barcode(self):
        url = f"/api/v1/stock/{self.product.barcode}?warehouse={self.warehouse.code}"
        response = self._get(url, key=self.key)
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data["id"], self.product.id)
        self.assertEqual(data["qty_available"], 12)
        self.assertEqual(data["warehouse"], self.warehouse.code)

    def test_product_not_found(self):
        response = self._get("/api/v1/stock/DOES-NOT-EXIST", key=self.key)
        self.assertEqual(response.status_code, 404)

    def test_list_pagination(self):
        response = self._get("/api/v1/stock?limit=1", key=self.key)
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(len(data["items"]), 1)
        self.assertGreaterEqual(data["count"], 1)

    def test_archived_key_rejected(self):
        self.api_key.active = False
        response = self._get("/api/v1/stock", key=self.key)
        self.assertEqual(response.status_code, 401)
