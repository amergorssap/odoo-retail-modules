# Purchase Reorder Suggestion (Odoo 16)

Suggests how much to buy for each product, per warehouse, based on recent sales,
current stock and reordering rules. Then creates one RFQ per vendor in one click.

Built for retail and FMCG businesses with several branches, where buyers need to
know what to reorder before shelves run empty.

## How it calculates

For each product sold from the warehouse in the period, or with a reordering rule:

```
average daily sales = quantity delivered to customers / sales period (days)
suggested quantity  = average daily sales x coverage days + minimum - forecast
```

- **Forecast** = on hand + incoming - outgoing (Odoo's `virtual_available`).
- **Minimum** comes from the warehouse's reordering rules, if any.
- Results are rounded up to the product's unit of measure.

## Features

- Filter by warehouse, vendor and product category
- Editable result lines: change the quantity, vendor, or untick products
- Creates one draft RFQ per vendor, with prices taken from the vendor pricelist
- Unit tests for the formula and the full flow

## Usage

1. Go to **Purchase > Orders > Reorder Suggestion**.
2. Choose the warehouse, sales period and coverage days.
3. Click **Compute Suggestions** and review the lines.
4. Click **Create RFQs**.

## Technical notes

- Depends on `purchase_stock`.
- Sales are read from done stock moves to customer locations, so POS and
  Sales orders are both included.
- Run tests: `odoo-bin -d test_db -i purchase_reorder_suggestion --test-enable --stop-after-init`

## Screenshots

_Add screenshots of the wizard and the generated RFQs here._

## License

LGPL-3
