{
    "name": "Invoice Margin COG Report",
    "version": "19.0.1.0.0",
    "category": "Accounting/Accounting",
    "summary": "Analyze invoice revenue, booked COGS, margin and margin percentage",
    "description": """
Invoice Margin Report for Odoo 19 Enterprise.

Analyze customer invoice profitability line by line using the Cost of Goods Sold
actually booked by Odoo stock accounting. Includes revenue, COGS, margin amount,
margin percentage, customers, products, invoices, refunds, filters and totals.
    """,
    "author": "Mitchel Admin",
    "maintainer": "Mitchel Admin",
    "support": "erpmitchellodoo@gmail.com",
    "license": "LGPL-3",
    "price": 0.0,
    "currency": "EUR",
    "depends": ["account_reports", "stock_account"],
    "data": [
        "data/invoice_margin_report.xml",
        "views/invoice_margin_report_menu.xml",
    ],
    "images": [
        "static/description/banner.gif",
        "static/description/banner.png",
    ],
    "installable": True,
    "application": False,
}
