"""Invoice PDF in the shop's name (FR-89) and Excel exports (FR-110)."""
from io import BytesIO

from django.http import HttpResponse
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

TEAL = colors.HexColor("#0E4D45")
LINE = colors.HexColor("#ECE5DA")


def _m(amount, country):
    return f"{country.currency} {country.q(amount):,.{country.decimals}f}"


def invoice_pdf(invoice):
    order = invoice.order
    shop, country = order.shop, order.country
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=16 * mm,
                            title=f"Invoice {invoice.number}")
    h = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=20, textColor=TEAL, leading=24)
    n = ParagraphStyle("n", fontName="Helvetica", fontSize=9.5, leading=13)
    b = ParagraphStyle("b", parent=n, fontName="Helvetica-Bold")
    s = ParagraphStyle("s", parent=n, fontSize=8, textColor=colors.HexColor("#4F5E5B"))
    tax_label = "VAT invoice" if country.vat_rate else "Invoice"
    story = [
        Table([[Paragraph(shop.legal_name, h), Paragraph(f"<b>{tax_label}</b><br/>{invoice.number}"
                                                         f"<br/>{timezone.localtime(invoice.issued_at):%d %b %Y}", n)]],
              colWidths=[120 * mm, 54 * mm], style=[("VALIGN", (0, 0), (-1, -1), "TOP")]),
        Paragraph(f"{shop.name} · Commercial register {shop.cr_number}"
                  + (f" · {country.tax_label} {shop.tax_number}" if shop.tax_number else ""), s),
        Spacer(1, 8 * mm),
        Table([[Paragraph("<b>Bill to</b>", n), Paragraph("<b>Order</b>", n)],
               [Paragraph(f"{order.buyer.display_name}<br/>{order.address_text}<br/>"
                          f"{order.contact_phone}", n),
                Paragraph(f"{order.reference}<br/>{order.get_payment_method_display()}<br/>"
                          f"Placed {timezone.localtime(order.placed_at):%d %b %Y}", n)]],
              colWidths=[100 * mm, 74 * mm]),
        Spacer(1, 6 * mm),
    ]
    rows = [["Product", "Lot", "Qty", "Unit price", "Total"]]
    for line in order.lines.all():
        if not line.qty:
            continue
        lots = ", ".join(sorted({r.batch.lot_no for r in line.reservations.all()
                                 if r.status != "released"}))
        rows.append([Paragraph(line.product_name, n), lots, str(line.qty),
                     _m(line.unit_price, country), _m(line.line_total, country)])
    rows.append(["", "", "", "Delivery", _m(order.delivery_fee, country)])
    if country.vat_rate:
        rows.append(["", "", "", f"VAT {country.vat_rate:.0f}% included", _m(invoice.vat, country)])
    rows.append(["", "", "", Paragraph("<b>Total</b>", n), Paragraph(f"<b>{_m(invoice.total, country)}</b>", n)])
    t = Table(rows, colWidths=[72 * mm, 26 * mm, 14 * mm, 30 * mm, 32 * mm], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TEAL), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LINEBELOW", (0, 1), (-1, -1), 0.5, LINE),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    story.append(t)
    for cn in invoice.credit_notes.all():
        story += [Spacer(1, 4 * mm), Paragraph(
            f"Credit note {cn.number}, {timezone.localtime(cn.issued_at):%d %b %Y}: "
            f"{_m(cn.amount, country)} ({cn.reason})"
            + (f", refund reference {cn.refund_ref}" if cn.refund_ref else ""), n)]
    story += [Spacer(1, 10 * mm), Paragraph(
        f"Paid directly to {shop.legal_name}. Zoovita is a marketplace and does not receive "
        "payments for orders. Issued through Zoovita.", s)]
    doc.build(story)
    resp = HttpResponse(buf.getvalue(), content_type="application/pdf")
    resp["Content-Disposition"] = f'inline; filename="{invoice.number}.pdf"'
    return resp


def excel(filename, headers, rows, title):
    """A simple formatted Excel sheet."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = title[:31]
    ws.append(headers)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="0E4D45")
    for r in rows:
        ws.append(list(r))
    for col in ws.columns:
        width = max(len(str(c.value or "")) for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(48, max(10, width + 2))
    ws.freeze_panes = "A2"
    buf = BytesIO()
    wb.save(buf)
    resp = HttpResponse(buf.getvalue(), content_type="application/vnd.openxmlformats-"
                                                    "officedocument.spreadsheetml.sheet")
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    return resp
