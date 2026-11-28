
from datetime import date
from io import BytesIO

from flask import (
    Blueprint,
    request,
    Response,
    send_file,
    abort
)

from flask_login import login_required, current_user

from services.financial_export_service import (
    generate_transactions_csv,
    generate_financial_report_pdf
)


financial_exports_bp = Blueprint(
    "financial_exports",
    __name__,
    url_prefix="/reports/export"
)


def _get_export_dates():
    """Read and validate the requested export date range."""

    start_date_value = request.args.get("start_date", "").strip()
    end_date_value = request.args.get("end_date", "").strip()

    try:
        start_date = date.fromisoformat(start_date_value)
        end_date = date.fromisoformat(end_date_value)

    except (TypeError, ValueError):
        abort(
            400,
            description="Invalid export dates. Use YYYY-MM-DD."
        )

    if start_date > end_date:
        abort(
            400,
            description="Start date cannot be after end date."
        )

    return start_date, end_date


@financial_exports_bp.route("/csv", methods=["GET"])
@login_required
def export_transactions_csv():
    """Download the logged-in user's transactions as CSV."""

    start_date, end_date = _get_export_dates()

    try:
        csv_content = generate_transactions_csv(
            current_user.id,
            start_date,
            end_date
        )

    except ValueError as error:
        abort(400, description=str(error))

    filename = (
        f"transactions_{start_date.isoformat()}_"
        f"to_{end_date.isoformat()}.csv"
    )

    return Response(
        "\ufeff" + csv_content,
        mimetype="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{filename}"'
            )
        }
    )


@financial_exports_bp.route("/pdf", methods=["GET"])
@login_required
def export_financial_report_pdf():
    """Download the logged-in user's financial report as PDF."""

    start_date, end_date = _get_export_dates()

    try:
        pdf_content = generate_financial_report_pdf(
            current_user.id,
            start_date,
            end_date
        )

    except ValueError as error:
        abort(400, description=str(error))

    filename = (
        f"financial_report_{start_date.isoformat()}_"
        f"to_{end_date.isoformat()}.pdf"
    )

    return send_file(
        BytesIO(pdf_content),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename
    )
