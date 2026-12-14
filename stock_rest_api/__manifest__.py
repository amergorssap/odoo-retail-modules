{
    "name": "Stock REST API",
    "version": "16.0.1.0.0",
    "summary": "Read-only REST API for product stock and prices, secured with API keys",
    "category": "Inventory/Inventory",
    "author": "Amer Gorssap",
    "license": "LGPL-3",
    "depends": ["stock"],
    "data": [
        "security/ir.model.access.csv",
        "views/stock_api_key_views.xml",
    ],
    "installable": True,
    "application": False,
}
