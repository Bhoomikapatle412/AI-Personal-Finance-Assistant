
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

from xml.sax.saxutils import escape

from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    LongTable,
    TableStyle,
    PageBreak,
    KeepTogether
)


NAVY = colors.HexColor("#101C2C")
NAVY_SOFT = colors.HexColor("#263B50")
EMERALD = colors.HexColor("#16866A")
MINT = colors.HexColor("#65D6A3")
IVORY = colors.HexColor("#F4F3ED")
SURFACE = colors.white
TEXT = colors.HexColor("#202D3A")
MUTED = colors.HexColor("#788695")
BORDER = colors.HexColor("#E4E9E7")
PALE_GREEN = colors.HexColor("#F2F8F5")
PALE_BLUE = colors.HexColor("#F3F6FA")
PALETTE = [
    "#16866A",
    "#F4AD62",
    "#F16C72",
    "#5279A8",
    "#65BFB8",
    "#8C78B8",
    "#D18AAB",
    "#A7A66B",
]


def _format_currency(value):
    """Format monetary values as Indian Rupees using PDF-safe characters."""

    amount = Decimal(str(value or 0))
    if amount < 0:
        return f"Rs. ({abs(amount):,.2f})"
    return f"Rs. {amount:,.2f}"


def _format_percentage(value):
    amount = Decimal(str(value or 0))
    return f"{amount:.2f}%"


def _format_month(year, month):
    return date(year, month, 1).strftime("%b %Y")


def _pdf_styles():
    """Styles used throughout the financial statement PDF."""

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="PDFKicker",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7,
        leading=9,
        textColor=EMERALD,
        spaceAfter=5,
        tracking=1.2
    ))
    styles.add(ParagraphStyle(
        name="PDFTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=23,
        leading=28,
        alignment=TA_LEFT,
        textColor=NAVY,
        spaceAfter=4
    ))
    styles.add(ParagraphStyle(
        name="PDFSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        textColor=MUTED
    ))
    styles.add(ParagraphStyle(
        name="PDFSection",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=15,
        textColor=NAVY,
        spaceBefore=5,
        spaceAfter=7
    ))
    styles.add(ParagraphStyle(
        name="PDFSectionNote",
        parent=styles["Normal"],
        fontSize=7.5,
        leading=10,
        textColor=MUTED,
        spaceAfter=7
    ))
    styles.add(ParagraphStyle(
        name="PDFKpi",
        parent=styles["Normal"],
        fontSize=7,
        leading=9,
        textColor=MUTED
    ))
    styles.add(ParagraphStyle(
        name="PDFKpiValue",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=14,
        textColor=NAVY
    ))
    styles.add(ParagraphStyle(
        name="PDFTableHeader",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7.2,
        leading=9,
        textColor=colors.white
    ))
    styles.add(ParagraphStyle(
        name="PDFTableCell",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.4,
        leading=9.5,
        textColor=TEXT,
        wordWrap="CJK"
    ))
    styles.add(ParagraphStyle(
        name="PDFTableCellBold",
        parent=styles["PDFTableCell"],
        fontName="Helvetica-Bold"
    ))
    styles.add(ParagraphStyle(
        name="PDFTableCellMuted",
        parent=styles["PDFTableCell"],
        fontSize=6.5,
        leading=8,
        textColor=MUTED
    ))
    styles.add(ParagraphStyle(
        name="PDFTableCellRight",
        parent=styles["PDFTableCell"],
        alignment=TA_RIGHT
    ))
    styles.add(ParagraphStyle(
        name="PDFEmpty",
        parent=styles["Normal"],
        fontSize=8,
        leading=11,
        textColor=MUTED,
        alignment=TA_CENTER
    ))
    return styles


def _p(value, style, bold=False):
    """Create a safely escaped Paragraph for user-entered text."""

    text = escape(str(value if value is not None else ""))
    if bold:
        text = f"<b>{text}</b>"
    return Paragraph(text or " ", style)


def _money_cell(value, styles):
    return _p(_format_currency(value), styles["PDFTableCellRight"])


def _create_pdf_table(data, column_widths, styles, numeric_columns=None):
    """Create a paginating table with a repeated header and subtle row striping."""

    table = LongTable(
        data,
        colWidths=column_widths,
        repeatRows=1,
        hAlign="LEFT",
        splitByRow=1
    )
    commands = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY_SOFT),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.35, BORDER),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, EMERALD),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]
    for row_index in range(1, len(data)):
        if row_index % 2 == 0:
            commands.append((
                "BACKGROUND", (0, row_index), (-1, row_index), PALE_BLUE
            ))
    for column_index in numeric_columns or []:
        commands.append((
            "ALIGN", (column_index, 1), (column_index, -1), "RIGHT"
        ))
    table.setStyle(TableStyle(commands))
    return table


def _safe_chart_color(value, fallback):
    try:
        return colors.HexColor(value) if value else colors.HexColor(fallback)
    except (TypeError, ValueError):
        return colors.HexColor(fallback)


def _create_pie_drawing(items, label_key, value_key, styles, color_key=None, palette=None):
    """
    Create a compact PDF-native pie chart and legend.

    The chart uses positive gross expense values. Refunds remain visible in
    the tables and continue to reduce net expense totals in report services.
    Long category lists are grouped into the five largest slices plus Other.
    """

    palette = palette or PALETTE
    positive_items = []
    for item in items:
        amount = Decimal(str(item.get(value_key) or 0))
        if amount > 0:
            positive_items.append((item, amount))

    positive_items.sort(key=lambda pair: pair[1], reverse=True)
    top_items = positive_items[:5]
    remaining_items = positive_items[5:]
    chart_rows = [
        (item.get(label_key) or "Uncategorised", amount,
         _safe_chart_color(
             item.get(color_key) if color_key else None,
             palette[index % len(palette)]
         ) if color_key else colors.HexColor(palette[index % len(palette)]))
        for index, (item, amount) in enumerate(top_items)
    ]

    if remaining_items:
        other_total = sum((amount for _, amount in remaining_items), Decimal("0"))
        chart_rows.append(("Other", other_total, colors.HexColor("#A7B2BE")))

    drawing = Drawing(246, 154)
    total = sum((amount for _, amount in positive_items), Decimal("0"))

    if not chart_rows or total <= 0:
        drawing.add(String(
            123, 76, "No spending data for this period",
            fontName="Helvetica",
            fontSize=8,
            fillColor=MUTED,
            textAnchor="middle"
        ))
        return drawing

    pie = Pie()
    pie.x = 1
    pie.y = 12
    pie.width = 132
    pie.height = 132
    pie.data = [float(amount) for _, amount, _ in chart_rows]
    pie.labels = [""] * len(chart_rows)
    pie.startAngle = 90
    pie.slices.strokeColor = colors.white
    pie.slices.strokeWidth = 1.2

    for index, (_, _, slice_color) in enumerate(chart_rows):
        pie.slices[index].fillColor = slice_color

    drawing.add(pie)

    legend_x = 141
    legend_y = 126
    for index, (label, amount, slice_color) in enumerate(chart_rows):
        y = legend_y - (index * 23)
        share = (amount / total * Decimal("100")) if total else Decimal("0")
        label_text = str(label)
        if len(label_text) > 17:
            label_text = label_text[:14] + "..."
        drawing.add(Rect(
            legend_x, y - 1, 7, 7,
            fillColor=slice_color,
            strokeColor=None
        ))
        drawing.add(String(
            legend_x + 12, y,
            label_text,
            fontName="Helvetica-Bold",
            fontSize=6.8,
            fillColor=TEXT
        ))
        drawing.add(String(
            legend_x + 12, y - 9,
            f"{_format_currency(amount)}  |  {share:.1f}%",
            fontName="Helvetica",
            fontSize=6.3,
            fillColor=MUTED
        ))

    return drawing


def _chart_card(title, drawing, width, styles):
    heading = Paragraph(
        escape(title),
        ParagraphStyle(
            name=f"ChartHeading{abs(hash(title))}",
            parent=styles["PDFTableCellBold"],
            fontSize=9,
            leading=12,
            textColor=NAVY
        )
    )
    card = Table(
        [[heading], [drawing]],
        colWidths=[width],
        hAlign="LEFT"
    )
    card.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), SURFACE),
        ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
        ("LINEBELOW", (0, 0), (-1, 0), 0.35, BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, 0), 8),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 5),
        ("TOPPADDING", (0, 1), (-1, 1), 2),
        ("BOTTOMPADDING", (0, 1), (-1, 1), 4),
    ]))
    return card


def _draw_pdf_page(canvas, document):
    """Consistent running header and footer with page numbering."""

    canvas.saveState()
    page_width, page_height = document.pagesize

    canvas.setFillColor(EMERALD)
    canvas.rect(0, page_height - 3 * mm, page_width, 3 * mm, fill=1, stroke=0)

    canvas.setFont("Helvetica-Bold", 7)
    canvas.setFillColor(NAVY)
    canvas.drawString(16 * mm, page_height - 11 * mm, "MONEY JOURNAL")

    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(MUTED)
    canvas.drawRightString(
        page_width - 16 * mm,
        page_height - 11 * mm,
        "PERSONAL FINANCIAL STATEMENT"
    )

    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.6)
    canvas.line(
        16 * mm, 14 * mm,
        page_width - 16 * mm, 14 * mm
    )

    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(MUTED)
    canvas.drawString(
        16 * mm, 9 * mm,
        "Confidential - for your personal records"
    )
    canvas.drawRightString(
        page_width - 16 * mm,
        9 * mm,
        f"Page {document.page}"
    )
    canvas.restoreState()


def _summary_grid(summary, styles, width):
    pairs = [
        ("Total income", _format_currency(summary["income"])),
        ("Total expenses", _format_currency(summary["expenses"])),
        ("Refunds", _format_currency(summary["refunds"])),
        ("Net expenses", _format_currency(summary["net_expenses"])),
        ("Net cash flow", _format_currency(summary["net_cash_flow"])),
        ("Savings", _format_currency(summary["savings"])),
        ("Investments", _format_currency(summary["investments"])),
        ("Loans", _format_currency(summary["loans"])),
        ("Savings rate", _format_percentage(summary["savings_rate"])),
        ("Transactions analysed", str(summary["transaction_count"])),
    ]
    data = [[
        _p("METRIC", styles["PDFTableHeader"]),
        _p("AMOUNT", styles["PDFTableHeader"]),
        _p("METRIC", styles["PDFTableHeader"]),
        _p("AMOUNT", styles["PDFTableHeader"]),
    ]]
    for index in range(0, len(pairs), 2):
        left = pairs[index]
        right = pairs[index + 1]
        data.append([
            _p(left[0], styles["PDFTableCell"]),
            _p(left[1], styles["PDFTableCellRight"], bold=True),
            _p(right[0], styles["PDFTableCell"]),
            _p(right[1], styles["PDFTableCellRight"], bold=True),
        ])
    widths = [width * 0.22, width * 0.28, width * 0.22, width * 0.28]
    return _create_pdf_table(data, widths, styles, numeric_columns=[1, 3])


def _kpi_cards(summary, styles, width):
    cards = [
        ("TOTAL INCOME", _format_currency(summary["income"])),
        ("TOTAL EXPENSES", _format_currency(summary["expenses"])),
        ("NET CASH FLOW", _format_currency(summary["net_cash_flow"])),
        ("TRANSACTIONS", str(summary["transaction_count"])),
    ]
    cells = []
    for label, value in cards:
        content = Paragraph(
            f'<font size="6.5" color="#788695"><b>{escape(label)}</b></font>'
            f'<br/><font size="10.5" color="#101C2C"><b>{escape(value)}</b></font>',
            styles["PDFKpi"]
        )
        cells.append(content)

    card_table = Table([cells], colWidths=[width / 4] * 4, hAlign="LEFT")
    card_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PALE_GREEN),
        ("BOX", (0, 0), (-1, -1), 0.55, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.45, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))
    return card_table


# ------------------------------------------------------------
# PDF GENERATION
# ------------------------------------------------------------

def generate_financial_report_pdf(user_id, start_date, end_date):
    """
    Generate a polished, paginated PDF financial statement.

    Page 1: executive summary, KPI cards and visual spending breakdowns.
    Page 2: category, payment method and budget detail tables.
    Page 3 onward: transaction ledger with repeated table headers.

    Financial values are sourced from the existing report service functions.
    """

    _validate_date_range(start_date, end_date)
    if user_id is None:
        raise ValueError("A valid user ID is required.")

    summary = get_financial_summary(user_id, start_date, end_date)
    category_breakdown = get_category_expense_breakdown(
        user_id, start_date, end_date
    )
    payment_breakdown = get_payment_method_breakdown(
        user_id, start_date, end_date
    )
    budget_comparison = get_budget_vs_actual(
        user_id, start_date, end_date
    )
    transactions = get_export_transactions(
        user_id, start_date, end_date
    )

    output = io.BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=18 * mm,
        bottomMargin=20 * mm,
        title="Money Journal - Financial Statement",
        author="Money Journal",
        subject=(
            f"Personal financial statement from {start_date.isoformat()} "
            f"to {end_date.isoformat()}"
        )
    )
    styles = _pdf_styles()
    story = []
    content_width = document.width

    # --------------------------------------------------------
    # PAGE 1 - EXECUTIVE SUMMARY
    # --------------------------------------------------------

    story.append(Paragraph("PERSONAL FINANCE REPORT", styles["PDFKicker"]))
    story.append(Paragraph("Financial Statement", styles["PDFTitle"]))
    story.append(Paragraph(
        f"{start_date.strftime('%d %b %Y')} - "
        f"{end_date.strftime('%d %b %Y')}  |  "
        f"Generated {datetime.now().strftime('%d %b %Y at %I:%M %p')}",
        styles["PDFSubtitle"]
    ))
    story.append(Spacer(1, 12))
    story.append(_kpi_cards(summary, styles, content_width))
    story.append(Spacer(1, 15))
    story.append(Paragraph("Spending at a glance", styles["PDFSection"]))
    story.append(Paragraph(
        "Expense share by category and payment method. Refunds are shown "
        "in the detailed tables and reduce net expenses in the summary.",
        styles["PDFSectionNote"]
    ))

    chart_gap = 8
    chart_width = (content_width - chart_gap) / 2
    category_chart = _create_pie_drawing(
        category_breakdown,
        "category_name",
        "expenses",
        styles,
        color_key="color"
    )
    payment_chart = _create_pie_drawing(
        payment_breakdown,
        "payment_method",
        "expenses",
        styles,
        palette=PALETTE
    )
    chart_row = Table(
        [[
            _chart_card("Category-wise Spending", category_chart, chart_width, styles),
            _chart_card("Payment Method Breakdown", payment_chart, chart_width, styles),
        ]],
        colWidths=[chart_width, chart_width],
        hAlign="LEFT"
    )
    chart_row.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (0, -1), chart_gap / 2),
        ("LEFTPADDING", (1, 0), (1, -1), chart_gap / 2),
        ("RIGHTPADDING", (1, 0), (1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(chart_row)
    story.append(Spacer(1, 14))
    story.append(Paragraph("Financial summary", styles["PDFSection"]))
    story.append(_summary_grid(summary, styles, content_width))

    # --------------------------------------------------------
    # PAGE 2 - DETAILED BREAKDOWN
    # --------------------------------------------------------

    story.append(PageBreak())
    story.append(Paragraph("DETAILED BREAKDOWN", styles["PDFKicker"]))
    story.append(Paragraph("Where your money went", styles["PDFTitle"]))
    story.append(Paragraph(
        "A closer look at expense categories, payment methods and budget usage.",
        styles["PDFSubtitle"]
    ))
    story.append(Spacer(1, 14))

    story.append(Paragraph("Category-wise expenses", styles["PDFSection"]))
    category_data = [[
        _p("CATEGORY", styles["PDFTableHeader"]),
        _p("EXPENSES", styles["PDFTableHeader"]),
        _p("REFUNDS", styles["PDFTableHeader"]),
        _p("NET EXPENSES", styles["PDFTableHeader"]),
    ]]
    for item in category_breakdown:
        category_data.append([
            _p(item.get("category_name") or "Uncategorised", styles["PDFTableCell"]),
            _money_cell(item["expenses"], styles),
            _money_cell(item["refunds"], styles),
            _money_cell(item["net_expenses"], styles),
        ])
    if len(category_data) == 1:
        category_data.append([
            _p("No category expenses in this period", styles["PDFTableCell"]),
            _p("-", styles["PDFTableCellRight"]),
            _p("-", styles["PDFTableCellRight"]),
            _p("-", styles["PDFTableCellRight"]),
        ])
    story.append(_create_pdf_table(
        category_data,
        [
            content_width * 0.34,
            content_width * 0.22,
            content_width * 0.22,
            content_width * 0.22,
        ],
        styles,
        numeric_columns=[1, 2, 3]
    ))
    story.append(Spacer(1, 13))

    story.append(Paragraph("Payment method breakdown", styles["PDFSection"]))
    payment_data = [[
        _p("PAYMENT METHOD", styles["PDFTableHeader"]),
        _p("EXPENSES", styles["PDFTableHeader"]),
        _p("REFUNDS", styles["PDFTableHeader"]),
        _p("NET EXPENSES", styles["PDFTableHeader"]),
    ]]
    for item in payment_breakdown:
        payment_data.append([
            _p(item.get("payment_method") or "Unknown", styles["PDFTableCell"]),
            _money_cell(item["expenses"], styles),
            _money_cell(item["refunds"], styles),
            _money_cell(item["net_expenses"], styles),
        ])
    if len(payment_data) == 1:
        payment_data.append([
            _p("No payment activity in this period", styles["PDFTableCell"]),
            _p("-", styles["PDFTableCellRight"]),
            _p("-", styles["PDFTableCellRight"]),
            _p("-", styles["PDFTableCellRight"]),
        ])
    story.append(_create_pdf_table(
        payment_data,
        [
            content_width * 0.34,
            content_width * 0.22,
            content_width * 0.22,
            content_width * 0.22,
        ],
        styles,
        numeric_columns=[1, 2, 3]
    ))
    story.append(Spacer(1, 13))

    story.append(Paragraph("Budget vs. actual spending", styles["PDFSection"]))
    story.append(Paragraph(
        "Budget comparisons include complete calendar months within the selected period.",
        styles["PDFSectionNote"]
    ))
    budget_data = [[
        _p("PERIOD", styles["PDFTableHeader"]),
        _p("CATEGORY", styles["PDFTableHeader"]),
        _p("BUDGET", styles["PDFTableHeader"]),
        _p("ACTUAL", styles["PDFTableHeader"]),
        _p("REMAINING", styles["PDFTableHeader"]),
        _p("USED", styles["PDFTableHeader"]),
    ]]
    for item in budget_comparison:
        budget_data.append([
            _p(_format_month(item["year"], item["month"]), styles["PDFTableCell"]),
            _p(item.get("category_name") or "", styles["PDFTableCell"]),
            _money_cell(item["budget_amount"], styles),
            _money_cell(item["actual_amount"], styles),
            _money_cell(item["remaining"], styles),
            _p(_format_percentage(item["percentage_used"]), styles["PDFTableCellRight"]),
        ])
    if len(budget_data) == 1:
        budget_data.append([
            _p("No complete-month budget data", styles["PDFTableCell"]),
            _p("-", styles["PDFTableCell"]),
            _p("-", styles["PDFTableCellRight"]),
            _p("-", styles["PDFTableCellRight"]),
            _p("-", styles["PDFTableCellRight"]),
            _p("-", styles["PDFTableCellRight"]),
        ])
    budget_widths = [
        content_width * 0.15,
        content_width * 0.20,
        content_width * 0.16,
        content_width * 0.16,
        content_width * 0.19,
        content_width * 0.14,
    ]
    story.append(_create_pdf_table(
        budget_data,
        budget_widths,
        styles,
        numeric_columns=[2, 3, 4, 5]
    ))

    # --------------------------------------------------------
    # PAGE 3+ - TRANSACTION LEDGER
    # --------------------------------------------------------

    story.append(PageBreak())
    story.append(Paragraph("TRANSACTION LEDGER", styles["PDFKicker"]))
    story.append(Paragraph("Transaction details", styles["PDFTitle"]))
    story.append(Paragraph(
        f"{len(transactions)} transaction(s) recorded during this reporting period.",
        styles["PDFSubtitle"]
    ))
    story.append(Spacer(1, 12))

    transaction_data = [[
        _p("DATE", styles["PDFTableHeader"]),
        _p("TRANSACTION", styles["PDFTableHeader"]),
        _p("CATEGORY", styles["PDFTableHeader"]),
        _p("TYPE", styles["PDFTableHeader"]),
        _p("PAYMENT", styles["PDFTableHeader"]),
        _p("AMOUNT", styles["PDFTableHeader"]),
    ]]

    for transaction in transactions:
        entry_type = getattr(
            transaction.entry_type, "value", transaction.entry_type
        )
        payment_method = getattr(
            transaction.payment_method, "value", transaction.payment_method
        )
        description = escape(str(transaction.description or "Untitled transaction"))
        merchant = escape(str(transaction.merchant or ""))
        provider = escape(str(transaction.payment_provider or ""))
        notes = escape(str(transaction.notes or ""))

        detail_lines = [f"<b>{description}</b>"]
        if merchant:
            detail_lines.append(
                f'<font size="6.4" color="#788695">Merchant: {merchant}</font>'
            )
        if provider:
            detail_lines.append(
                f'<font size="6.4" color="#788695">Provider: {provider}</font>'
            )
        if notes:
            detail_lines.append(
                f'<font size="6.2" color="#788695">Note: {notes}</font>'
            )

        payment_lines = [f"<b>{escape(str(payment_method))}</b>"]
        if provider:
            payment_lines.append(
                f'<font size="6.2" color="#788695">{provider}</font>'
            )

        transaction_data.append([
            _p(transaction.transaction_date.strftime("%d %b %Y"), styles["PDFTableCell"]),
            Paragraph("<br/>".join(detail_lines), styles["PDFTableCell"]),
            _p(
                transaction.category.name if transaction.category else "Uncategorised",
                styles["PDFTableCell"]
            ),
            _p(entry_type, styles["PDFTableCell"]),
            Paragraph("<br/>".join(payment_lines), styles["PDFTableCell"]),
            _money_cell(transaction.amount, styles),
        ])

    if len(transaction_data) == 1:
        transaction_data.append([
            _p("-", styles["PDFTableCell"]),
            _p("No transactions found in this period.", styles["PDFTableCell"]),
            _p("-", styles["PDFTableCell"]),
            _p("-", styles["PDFTableCell"]),
            _p("-", styles["PDFTableCell"]),
            _p("-", styles["PDFTableCellRight"]),
        ])

    transaction_widths = [
        content_width * 0.12,
        content_width * 0.34,
        content_width * 0.15,
        content_width * 0.12,
        content_width * 0.13,
        content_width * 0.14,
    ]
    story.append(_create_pdf_table(
        transaction_data,
        transaction_widths,
        styles,
        numeric_columns=[5]
    ))

    document.build(
        story,
        onFirstPage=_draw_pdf_page,
        onLaterPages=_draw_pdf_page
    )
    output.seek(0)
    return output.getvalue()
