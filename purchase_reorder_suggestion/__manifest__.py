{
    "name": "Purchase Reorder Suggestion",
    "version": "16.0.1.0.0",
    "summary": "Suggest purchase quantities from recent sales, stock levels and minimum rules",
    "category": "Inventory/Purchase",
    "author": "Amer Gorssap",
    "license": "LGPL-3",
    "depends": ["purchase_stock"],
    "data": [
        "security/ir.model.access.csv",
        "wizard/reorder_suggestion_views.xml",
    ],
    "installable": True,
    "application": False,
}
