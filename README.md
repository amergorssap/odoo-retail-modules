# Odoo Retail Modules (Odoo 16)

Custom Odoo 16 modules for retail and FMCG businesses with multiple branches.
Written by Amer Gorssap as code samples.

| Module | What it does |
| --- | --- |
| [purchase_reorder_suggestion](purchase_reorder_suggestion) | Suggests purchase quantities from recent sales, stock and minimum rules, then creates RFQs per vendor |
| [stock_rest_api](stock_rest_api) | Read-only REST API for stock and prices per warehouse, secured with hashed API keys |
| [stock_branch_report](stock_branch_report) | QWeb PDF report comparing stock across branches, with low-stock highlighting |

## Skills shown

- Custom models, wizards, views and menus (Python, XML)
- Stock and purchase business logic (`stock.move`, `stock.quant`, `purchase.order`)
- REST API controllers with authentication, pagination and error handling
- QWeb PDF reports with a custom paper format
- Access rights and security
- Unit and HTTP tests

## Installation

```bash
git clone https://github.com/<your-username>/odoo-retail-modules.git
# add the folder to addons_path in odoo.conf, then:
odoo-bin -d your_db -i purchase_reorder_suggestion,stock_rest_api,stock_branch_report
```

## Run tests

```bash
odoo-bin -d test_db -i purchase_reorder_suggestion,stock_rest_api,stock_branch_report \
         --test-enable --stop-after-init
```

## Contact

- LinkedIn: [linkedin.com/in/amer-gorssap-60296722b](https://linkedin.com/in/amer-gorssap-60296722b)

## License

LGPL-3
