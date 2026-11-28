
import csv
import io

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy.orm import joinedload

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    KeepTogether
)

from models import Ledger

from services.financial_report_service import (
    get_financial_summary,
    get_category_expense_breakdown,
    get_payment_method_breakdown,
    get_budget_vs_actual
)


def _validate_date_range(start_date, end_date):
    """Validate the selected reporting date range."""

    if (
        not isinstance(start_date, date)
        or not isinstance(end_date, date)
    ):
        raise ValueError("Start date and end date must be valid dates.")

    if start_date > end_date:
        raise ValueError("Start date cannot be after end date.")


def _safe_csv_value(value):
    """Prevent spreadsheet formula injection in exported text fields."""

    if value is None:
        return ""

    value = str(value)

    if value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value

    return value


def get_export_transactions(user_id, start_date, end_date):
    """
    Retrieve transactions belonging only to the specified user
    within the selected date range.
    """

    _validate_date_range(start_date, end_date)

    if user_id is None:
        raise ValueError("A valid user ID is required.")

    return (
        Ledger.query
        .options(joinedload(Ledger.category))
        .filter(
            Ledger.user_id == user_id,
            Ledger.transaction_date >= start_date,
            Ledger.transaction_date <= end_date
        )
        .order_by(
            Ledger.transaction_date.asc(),
            Ledger.id.asc()
        )
        .all()
    )


def generate_transactions_csv(user_id, start_date, end_date):
    """Generate a CSV export of the user's transactions."""

    transactions = get_export_transactions(
        user_id,
        start_date,
        end_date
    )

    output = io.StringIO(newline="")
    writer = csv.writer(output)

    writer.writerow([
        "Transaction ID",
        "Date",
        "Type",
        "Description",
        "Category",
        "Amount",
        "Merchant",
        "Payment Method",
        "Payment Provider",
        "Notes"
    ])

    for transaction in transactions:

        entry_type = getattr(
            transaction.entry_type,
            "value",
            transaction.entry_type
        )

        payment_method = getattr(
            transaction.payment_method,
            "value",
            transaction.payment_method
        )

        amount = (
            format(Decimal(str(transaction.amount)), ".2f")
            if transaction.amount is not None
            else "0.00"
        )

        writer.writerow([
            transaction.id,
            transaction.transaction_date.isoformat(),
            _safe_csv_value(entry_type),
            _safe_csv_value(transaction.description),
            _safe_csv_value(
                transaction.category.name
                if transaction.category
                else ""
            ),
            amount,
            _safe_csv_value(transaction.merchant),
            _safe_csv_value(payment_method),
            _safe_csv_value(transaction.payment_provider),
            _safe_csv_value(transaction.notes)
        ])

    return output.getvalue()


# ------------------------------------------------------------
# PDF HELPERS
# ------------------------------------------------------------

def _format_currency(value):
    """Format monetary values as Indian Rupees."""

    amount = Decimal(str(value or 0))
    return f"Rs. {amount:,.2f}"


def _format_percentage(value):
    """Format percentage values."""

    amount = Decimal(str(value or 0))
    return f"{amount:.2f}%"


def _format_month(year, month):
    """Return a readable month and year."""

    return date(year, month, 1).strftime("%B %Y")


def _create_pdf_styles():
    """Create consistent styles for the financial statement."""

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="ReportTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=21,
        leading=26,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#172554"),
        spaceAfter=8
    ))

    styles.add(ParagraphStyle(
        name="ReportSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        leading=15,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#64748b")
    ))

    styles.add(ParagraphStyle(
        name="SectionHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#1e3a8a"),
        spaceBefore=12,
        spaceAfter=7
    ))

    styles.add(ParagraphStyle(
        name="SmallText",
        parent=styles["Normal"],
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#475569")
    ))

    styles.add(ParagraphStyle(
        name="TableCell",
        parent=styles["Normal"],
        fontSize=8,
        leading=10,
        wordWrap="CJK"
    ))

    return styles


def _create_pdf_table(data, column_widths, numeric_columns=None):
    """Create a consistently formatted PDF table."""

    table = Table(
        data,
        colWidths=column_widths,
        repeatRows=1,
        hAlign="LEFT"
    )

    commands = [
        (
            "BACKGROUND",
            (0, 0),
            (-1, 0),
            colors.HexColor("#1e3a8a")
        ),
        (
            "TEXTCOLOR",
            (0, 0),
            (-1, 0),
            colors.white
        ),
        (
            "FONTNAME",
            (0, 0),
            (-1, 0),
            "Helvetica-Bold"
        ),
        (
            "FONTSIZE",
            (0, 0),
            (-1, -1),
            8
        ),
        (
            "GRID",
            (0, 0),
            (-1, -1),
            0.4,
            colors.HexColor("#cbd5e1")
        ),
        (
            "VALIGN",
            (0, 0),
            (-1, -1),
            "MIDDLE"
        ),
        (
            "LEFTPADDING",
            (0, 0),
            (-1, -1),
            6
        ),
        (
            "RIGHTPADDING",
            (0, 0),
            (-1, -1),
            6
        ),
        (
            "TOPPADDING",
            (0, 0),
            (-1, -1),
            6
        ),
        (
            "BOTTOMPADDING",
            (0, 0),
            (-1, -1),
            6
        )
    ]

    for row_index in range(1, len(data)):
        if row_index % 2 == 0:
            commands.append((
                "BACKGROUND",
                (0, row_index),
                (-1, row_index),
                colors.HexColor("#f1f5f9")
            ))

    if numeric_columns:
        for column_index in numeric_columns:
            commands.append((
                "ALIGN",
                (column_index, 1),
                (column_index, -1),
                "RIGHT"
            ))

    table.setStyle(TableStyle(commands))

    return table


def _draw_pdf_footer(canvas, document):
    """Add page numbers to each PDF page."""

    canvas.saveState()

    page_width, _ = document.pagesize

    canvas.setStrokeColor(colors.HexColor("#cbd5e1"))
    canvas.line(
        18 * mm,
        15 * mm,
        page_width - 18 * mm,
        15 * mm
    )

    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#64748b"))

    canvas.drawString(
        18 * mm,
        10 * mm,
        "AI Personal Finance Assistant"
    )

    canvas.drawRightString(
        page_width - 18 * mm,
        10 * mm,
        f"Page {document.page}"
    )

    canvas.restoreState()


# ------------------------------------------------------------
# PDF GENERATION
# ------------------------------------------------------------

def generate_financial_report_pdf(
    user_id,
    start_date,
    end_date
):
    """
    Generate a PDF financial statement for the selected period.

    All financial calculations are reused from the existing
    financial report service.
    """

    _validate_date_range(start_date, end_date)

    if user_id is None:
        raise ValueError("A valid user ID is required.")

    summary = get_financial_summary(
        user_id,
        start_date,
        end_date
    )

    category_breakdown = get_category_expense_breakdown(
        user_id,
        start_date,
        end_date
    )

    payment_breakdown = get_payment_method_breakdown(
        user_id,
        start_date,
        end_date
    )

    budget_comparison = get_budget_vs_actual(
        user_id,
        start_date,
        end_date
    )

    transactions = get_export_transactions(
        user_id,
        start_date,
        end_date
    )

    output = io.BytesIO()

    document = SimpleDocTemplate(
        output,
        pagesize=landscape(A4),
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=22 * mm,
        title="Financial Statement",
        author="AI Personal Finance Assistant"
    )

    styles = _create_pdf_styles()
    story = []

    # --------------------------------------------------------
    # REPORT HEADER
    # --------------------------------------------------------

    story.append(Paragraph(
        "Financial Statement",
        styles["ReportTitle"]
    ))

    story.append(Paragraph(
        f"Reporting Period: {start_date.strftime('%d %b %Y')} "
        f"to {end_date.strftime('%d %b %Y')}",
        styles["ReportSubtitle"]
    ))

    story.append(Paragraph(
        f"Generated on: {datetime.now().strftime('%d %b %Y, %I:%M %p')}",
        styles["ReportSubtitle"]
    ))

    story.append(Spacer(1, 12))

    # --------------------------------------------------------
    # FINANCIAL SUMMARY
    # --------------------------------------------------------

    story.append(Paragraph(
        "Financial Summary",
        styles["SectionHeading"]
    ))

    summary_data = [
        ["Metric", "Amount"],
        ["Total Income", _format_currency(summary["income"])],
        ["Total Expenses", _format_currency(summary["expenses"])],
        ["Refunds", _format_currency(summary["refunds"])],
        ["Net Expenses", _format_currency(summary["net_expenses"])],
        ["Net Cash Flow", _format_currency(summary["net_cash_flow"])],
        ["Savings", _format_currency(summary["savings"])],
        ["Investments", _format_currency(summary["investments"])],
        ["Loans", _format_currency(summary["loans"])],
        ["Savings Rate", _format_percentage(summary["savings_rate"])],
        ["Transaction Count", str(summary["transaction_count"])]
    ]

    story.append(_create_pdf_table(
        summary_data,
        [100 * mm, 65 * mm]
    ))

    # --------------------------------------------------------
    # CATEGORY BREAKDOWN
    # --------------------------------------------------------

    story.append(Paragraph(
        "Category-wise Expense Breakdown",
        styles["SectionHeading"]
    ))

    category_data = [[
        "Category",
        "Expenses",
        "Refunds",
        "Net Expenses"
    ]]

    for item in category_breakdown:
        category_data.append([
            item["category_name"],
            _format_currency(item["expenses"]),
            _format_currency(item["refunds"]),
            _format_currency(item["net_expenses"])
        ])

    if len(category_data) == 1:
        category_data.append([
            "No category data",
            "-",
            "-",
            "-"
        ])

    story.append(_create_pdf_table(
        category_data,
        [75 * mm, 55 * mm, 55 * mm, 55 * mm],
        numeric_columns=[1, 2, 3]
    ))

    # --------------------------------------------------------
    # PAYMENT METHOD BREAKDOWN
    # --------------------------------------------------------

    story.append(Paragraph(
        "Payment Method Breakdown",
        styles["SectionHeading"]
    ))

    payment_data = [[
        "Payment Method",
        "Expenses",
        "Refunds",
        "Net Expenses"
    ]]

    for item in payment_breakdown:
        payment_data.append([
            item["payment_method"],
            _format_currency(item["expenses"]),
            _format_currency(item["refunds"]),
            _format_currency(item["net_expenses"])
        ])

    if len(payment_data) == 1:
        payment_data.append([
            "No payment data",
            "-",
            "-",
            "-"
        ])

    story.append(_create_pdf_table(
        payment_data,
        [75 * mm, 55 * mm, 55 * mm, 55 * mm],
        numeric_columns=[1, 2, 3]
    ))

    # --------------------------------------------------------
    # BUDGET VS ACTUAL
    # --------------------------------------------------------

    story.append(Paragraph(
        "Budget vs Actual",
        styles["SectionHeading"]
    ))

    budget_data = [[
        "Period",
        "Category",
        "Budget",
        "Actual",
        "Remaining",
        "Used"
    ]]

    for item in budget_comparison:
        budget_data.append([
            _format_month(item["year"], item["month"]),
            item["category_name"],
            _format_currency(item["budget_amount"]),
            _format_currency(item["actual_amount"]),
            _format_currency(item["remaining"]),
            _format_percentage(item["percentage_used"])
        ])

    if len(budget_data) == 1:
        budget_data.append([
            "No complete-month budget data",
            "-",
            "-",
            "-",
            "-",
            "-"
        ])

    story.append(_create_pdf_table(
        budget_data,
        [
            40 * mm,
            55 * mm,
            45 * mm,
            45 * mm,
            45 * mm,
            30 * mm
        ],
        numeric_columns=[2, 3, 4, 5]
    ))

    # --------------------------------------------------------
    # TRANSACTION DETAILS
    # --------------------------------------------------------

    story.append(PageBreak())

    story.append(Paragraph(
        "Transaction Details",
        styles["SectionHeading"]
    ))

    transaction_data = [[
        "Date",
        "Type",
        "Description",
        "Category",
        "Amount",
        "Payment Method",
        "Merchant"
    ]]

    for transaction in transactions:

        entry_type = getattr(
            transaction.entry_type,
            "value",
            transaction.entry_type
        )

        payment_method = getattr(
            transaction.payment_method,
            "value",
            transaction.payment_method
        )

        transaction_data.append([
            transaction.transaction_date.strftime("%d %b %Y"),
            str(entry_type),
            Paragraph(
                str(transaction.description or ""),
                styles["TableCell"]
            ),
            str(
                transaction.category.name
                if transaction.category
                else ""
            ),
            _format_currency(transaction.amount),
            str(payment_method),
            Paragraph(
                str(transaction.merchant or "-"),
                styles["TableCell"]
            )
        ])

    if len(transaction_data) == 1:
        transaction_data.append([
            "-",
            "-",
            "No transactions found",
            "-",
            "-",
            "-",
            "-"
        ])

    story.append(_create_pdf_table(
        transaction_data,
        [
            27 * mm,
            27 * mm,
            65 * mm,
            35 * mm,
            38 * mm,
            38 * mm,
            35 * mm
        ],
        numeric_columns=[4]
    ))

    document.build(
        story,
        onFirstPage=_draw_pdf_footer,
        onLaterPages=_draw_pdf_footer
    )

    output.seek(0)

    return output.getvalue()
