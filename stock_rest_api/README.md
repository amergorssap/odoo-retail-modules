# Stock REST API (Odoo 16)

A read-only REST API that lets a POS, website or mobile app read product stock
and prices from Odoo, per warehouse or branch. Requests are secured with API keys.

## Endpoints

| Method | URL | Returns |
| --- | --- | --- |
| GET | `/api/v1/stock?warehouse=WH&limit=100&offset=0` | Paginated list of storable products |
| GET | `/api/v1/stock/<barcode or reference>?warehouse=WH` | One product |

Every request needs the header `X-API-Key: <your key>`.

### Example

```bash
curl -H "X-API-Key: YOUR_KEY" \
     "https://your-odoo.com/api/v1/stock/6281000000017?warehouse=WH"
```

```json
{
  "id": 42,
  "name": "[API-001] Rice 5kg",
  "default_code": "API-001",
  "barcode": "6281000000017",
  "uom": "Units",
  "list_price": 25.0,
  "qty_available": 12.0,
  "free_qty": 10.0,
  "incoming_qty": 0.0,
  "outgoing_qty": 2.0,
  "warehouse": "WH"
}
```

### Error responses

| Status | Meaning |
| --- | --- |
| 400 | `limit` or `offset` is not a number |
| 401 | Missing, wrong or archived API key |
| 403 | The key's user has no Inventory access |
| 404 | Product or warehouse not found |

## Security

- Keys are generated with `secrets.token_urlsafe(32)`. Only a SHA-256 hash is
  stored, so the plain key is shown once and cannot be read back from the database.
- Each key runs as a chosen Odoo user, so Odoo's normal access rights and
  multi-company rules apply. Use a dedicated read-only user.
- Archive a key to revoke it immediately. `last_used` shows when it was last used.
- Only Inventory Managers can manage keys.

## Setup

1. Install the module.
2. Go to **Inventory > Configuration > API Keys** and create a key.
3. Click **Generate New Key** and copy the key shown.

## Tests

```bash
odoo-bin -d test_db -i stock_rest_api --test-enable --stop-after-init
```

## License

LGPL-3
