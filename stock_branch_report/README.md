# Stock by Branch Report (Odoo 16)

A PDF report that compares the on-hand quantity of each product across all
warehouses or branches on one page, with totals and low-stock highlighting.

Useful for retail chains that need to move stock between branches or spot
which branch is running low before it runs out.

## Features

- One column per warehouse, plus a total per product and per warehouse
- Filter by warehouses and product categories
- Option to hide products with no stock
- Quantities at or below a threshold are shown in red
- A4 landscape layout with the company header and footer
- Unit tests for the data and the rendered report

## Usage

1. Go to **Inventory > Reporting > Stock by Branch**.
2. Choose warehouses, categories and a low stock threshold.
3. Click **Print PDF**.

## Technical notes

- Quantities come from `stock.quant` in internal locations under each
  warehouse's view location, grouped with one `read_group` per warehouse.
- Report data is built in `report.stock_branch_report.report_branch_stock`
  (`_get_report_values`), and the layout is a QWeb template.
- Run tests: `odoo-bin -d test_db -i stock_branch_report --test-enable --stop-after-init`

## Screenshots

_Add a screenshot of the printed report here._

## License

LGPL-3
