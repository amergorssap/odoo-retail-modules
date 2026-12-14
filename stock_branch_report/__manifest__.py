{
    "name": "Stock by Branch Report",
    "version": "16.0.1.0.0",
    "summary": "PDF report comparing on-hand stock of each product across warehouses",
    "category": "Inventory/Inventory",
    "author": "Amer Gorssap",
    "license": "LGPL-3",
    "depends": ["stock"],
    "data": [
        "security/ir.model.access.csv",
        "report/report_branch_stock.xml",
        "wizard/stock_branch_report_wizard_views.xml",
    ],
    "installable": True,
    "application": False,
}
