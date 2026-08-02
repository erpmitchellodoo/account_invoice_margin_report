from collections import defaultdict

from odoo import _, models
from odoo.osv import expression


class AccountInvoiceMarginReportHandler(models.AbstractModel):
    _name = "account.invoice.margin.report.handler"
    _inherit = "account.report.custom.handler"
    _description = "Invoice Margin Report Custom Handler"

    def _custom_options_initializer(self, report, options, previous_options):
        super()._custom_options_initializer(report, options, previous_options=previous_options)

    def _dynamic_lines_generator(self, report, options, all_column_groups_expression_totals, warnings=None):
        invoice_lines = self._get_invoice_lines(report, options)
        cogs_by_origin = self._get_booked_cogs(invoice_lines)

        totals = defaultdict(float)
        lines = []
        for invoice_line in invoice_lines:
            values = self._get_line_values(invoice_line, cogs_by_origin)
            for key in ("invoice_amount", "cogs_amount", "margin_amount"):
                totals[key] += values[key]
            lines.append((0, self._get_report_line(report, options, invoice_line, values)))

        totals["margin_percentage"] = (
            totals["margin_amount"] / totals["invoice_amount"] * 100.0
            if totals["invoice_amount"]
            else 0.0
        )
        lines.append((0, self._get_total_line(report, options, totals)))
        return lines

    def _get_invoice_lines(self, report, options):
        # _get_options_domain() does not include options['forced_domain'] in
        # Odoo 17 (only account.report._query_get() does).  Add the constraints
        # here because this report searches account.move.line directly.
        domain = expression.AND([
            report._get_options_domain(options, "strict_range"),
            [
                ("move_id.move_type", "in", ("out_invoice", "out_refund")),
                ("move_id.state", "=", "posted"),
                ("display_type", "=", "product"),
                ("product_id", "!=", False),
            ],
        ])
        search_term = (options.get("filter_search_bar") or "").strip()
        if search_term:
            domain = expression.AND([
                domain,
                expression.OR([
                    [("move_name", "ilike", search_term)],
                    [("partner_id.name", "ilike", search_term)],
                    [("product_id", "ilike", search_term)],
                    [("name", "ilike", search_term)],
                ]),
            ])
        return self.env["account.move.line"].search(
            domain,
            order="date, move_name, sequence, id",
        )

    def _get_booked_cogs(self, invoice_lines):
        """Return the signed expense-side COGS booked for each invoice line.

        Stock accounting creates two COGS lines for an invoice line. The expense
        side is a debit on an invoice and a credit on a refund; the other side is
        the stock valuation counterpart. Both point to the source through
        cogs_origin_id, so no product/quantity allocation is necessary.
        """
        cogs_by_origin = defaultdict(float)
        if not invoice_lines:
            return cogs_by_origin

        cogs_lines = self.env["account.move.line"].search([
            ("cogs_origin_id", "in", invoice_lines.ids),
            ("display_type", "=", "cogs"),
        ])
        for cogs_line in cogs_lines:
            move_type = cogs_line.cogs_origin_id.move_id.move_type
            is_expense_side = (
                (move_type == "out_invoice" and cogs_line.balance > 0.0)
                or (move_type == "out_refund" and cogs_line.balance < 0.0)
            )
            if is_expense_side:
                cogs_by_origin[cogs_line.cogs_origin_id.id] += cogs_line.balance
        return cogs_by_origin

    def _get_line_values(self, invoice_line, cogs_by_origin):
        sign = -1.0 if invoice_line.move_id.move_type == "out_refund" else 1.0
        invoice_amount = -invoice_line.balance
        cogs_amount = cogs_by_origin[invoice_line.id]
        margin_amount = invoice_amount - cogs_amount
        return {
            "invoice_date": invoice_line.move_id.invoice_date or invoice_line.date,
            "invoice_number": invoice_line.move_name,
            "customer": invoice_line.partner_id.display_name or "",
            "product": invoice_line.product_id.display_name or invoice_line.name or "",
            "quantity": sign * invoice_line.quantity,
            "invoice_amount": invoice_amount,
            "cogs_amount": cogs_amount,
            "margin_amount": margin_amount,
            "margin_percentage": margin_amount / invoice_amount * 100.0 if invoice_amount else 0.0,
        }

    def _get_report_line(self, report, options, invoice_line, values):
        columns = [
            report._build_column_dict(values.get(column["expression_label"]), column, options=options)
            for column in options["columns"]
        ]
        return {
            "id": report._get_generic_line_id("account.move.line", invoice_line.id),
            "name": invoice_line.name or invoice_line.product_id.display_name or _("Invoice Line"),
            "columns": columns,
            "level": 2,
            "caret_options": "account.move.line",
        }

    def _get_total_line(self, report, options, totals):
        columns = []
        for column in options["columns"]:
            label = column["expression_label"]
            value = totals.get(label) if label in totals else None
            columns.append(report._build_column_dict(value, column, options=options))
        return {
            "id": report._get_generic_line_id(None, None, markup="total"),
            "name": _("Total"),
            "columns": columns,
            "level": 1,
            "class": "total",
        }
