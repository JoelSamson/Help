from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


def _border(style="thin"):
    s = Side(style=style)
    return Border(left=s, right=s, top=s, bottom=s)


def _header_fill():
    return PatternFill("solid", fgColor="2563EB")


def _subheader_fill():
    return PatternFill("solid", fgColor="DBEAFE")


def build_excel(data: dict, filename: str = "invoice") -> BytesIO:
    wb = Workbook()
    ws = wb.active
    ws.title = "Invoice"

    # ── Column widths ─────────────────────────────────────────────────────────
    widths = [30, 15, 15, 15, 15]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    row = 1

    # ── Title row ─────────────────────────────────────────────────────────────
    ws.merge_cells(f"A{row}:E{row}")
    title_cell = ws[f"A{row}"]
    title_cell.value = "INVOICE DATA"
    title_cell.font = Font(name="Calibri", bold=True, size=16, color="FFFFFF")
    title_cell.fill = _header_fill()
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[row].height = 30
    row += 1

    # ── Source file ────────────────────────────────────────────────────────────
    ws.merge_cells(f"A{row}:E{row}")
    src_cell = ws[f"A{row}"]
    src_cell.value = f"Source: {filename}"
    src_cell.font = Font(name="Calibri", italic=True, size=10, color="555555")
    src_cell.alignment = Alignment(horizontal="center")
    row += 2

    # ── Helper: write a label/value pair ─────────────────────────────────────
    def write_field(label, value, col_a=1, col_b=2):
        nonlocal row
        cell_l = ws.cell(row=row, column=col_a, value=label)
        cell_l.font = Font(bold=True, name="Calibri")
        cell_l.fill = _subheader_fill()
        cell_l.alignment = Alignment(wrap_text=True)
        cell_v = ws.cell(row=row, column=col_b, value=value or "—")
        cell_v.font = Font(name="Calibri")
        cell_v.alignment = Alignment(wrap_text=True)
        row += 1

    # ── Invoice metadata ──────────────────────────────────────────────────────
    ws.merge_cells(f"A{row}:E{row}")
    hdr = ws[f"A{row}"]
    hdr.value = "Invoice Information"
    hdr.font = Font(bold=True, name="Calibri", color="FFFFFF")
    hdr.fill = _header_fill()
    hdr.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[row].height = 20
    row += 1

    meta_fields = [
        ("Invoice Number", data.get("invoice_number")),
        ("Invoice Date", data.get("invoice_date")),
        ("Due Date", data.get("due_date")),
        ("Currency", data.get("currency")),
        ("Payment Terms", data.get("payment_terms")),
    ]
    for label, value in meta_fields:
        write_field(label, value)

    row += 1

    # ── Vendor info ───────────────────────────────────────────────────────────
    ws.merge_cells(f"A{row}:E{row}")
    hdr2 = ws[f"A{row}"]
    hdr2.value = "Vendor"
    hdr2.font = Font(bold=True, name="Calibri", color="FFFFFF")
    hdr2.fill = _header_fill()
    hdr2.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[row].height = 20
    row += 1

    write_field("Vendor Name", data.get("vendor_name"))
    write_field("Vendor Address", data.get("vendor_address"))
    write_field("Bill To", data.get("bill_to_name"))
    write_field("Bill To Address", data.get("bill_to_address"))

    row += 1

    # ── Line items table ──────────────────────────────────────────────────────
    ws.merge_cells(f"A{row}:E{row}")
    hdr3 = ws[f"A{row}"]
    hdr3.value = "Line Items"
    hdr3.font = Font(bold=True, name="Calibri", color="FFFFFF")
    hdr3.fill = _header_fill()
    hdr3.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[row].height = 20
    row += 1

    # Column headers
    col_headers = ["Description", "Quantity", "Unit Price", "Total", ""]
    for col, header in enumerate(col_headers, 1):
        c = ws.cell(row=row, column=col, value=header)
        c.font = Font(bold=True, name="Calibri", color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1E40AF")
        c.alignment = Alignment(horizontal="center")
        c.border = _border()
    ws.row_dimensions[row].height = 18
    row += 1

    line_items = data.get("line_items") or []
    alt_fill = PatternFill("solid", fgColor="EFF6FF")
    for idx, item in enumerate(line_items):
        fill = alt_fill if idx % 2 == 0 else None
        values = [
            item.get("description", ""),
            item.get("quantity", ""),
            item.get("unit_price", ""),
            item.get("total", ""),
            "",
        ]
        for col, val in enumerate(values, 1):
            c = ws.cell(row=row, column=col, value=val or "")
            c.font = Font(name="Calibri")
            c.border = _border()
            if fill:
                c.fill = fill
        row += 1

    if not line_items:
        ws.merge_cells(f"A{row}:E{row}")
        ws[f"A{row}"].value = "No line items found"
        ws[f"A{row}"].font = Font(italic=True, name="Calibri", color="888888")
        row += 1

    row += 1

    # ── Summary section ───────────────────────────────────────────────────────
    ws.merge_cells(f"A{row}:E{row}")
    hdr4 = ws[f"A{row}"]
    hdr4.value = "Summary"
    hdr4.font = Font(bold=True, name="Calibri", color="FFFFFF")
    hdr4.fill = _header_fill()
    hdr4.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[row].height = 20
    row += 1

    summary_fields = [
        ("Subtotal", data.get("subtotal")),
        ("Tax Rate", data.get("tax_rate")),
        ("Tax Amount", data.get("tax_amount")),
        ("Discount", data.get("discount")),
    ]
    for label, value in summary_fields:
        if value:
            write_field(label, value)

    # Grand total (bold + highlighted)
    gt_label = ws.cell(row=row, column=1, value="GRAND TOTAL")
    gt_label.font = Font(bold=True, name="Calibri", size=12)
    gt_label.fill = PatternFill("solid", fgColor="FEF08A")
    gt_label.border = _border()

    gt_value = ws.cell(row=row, column=2, value=data.get("grand_total") or "—")
    gt_value.font = Font(bold=True, name="Calibri", size=12)
    gt_value.fill = PatternFill("solid", fgColor="FEF08A")
    gt_value.border = _border()
    row += 2

    # ── Notes ─────────────────────────────────────────────────────────────────
    if data.get("notes"):
        ws.merge_cells(f"A{row}:E{row}")
        notes_hdr = ws[f"A{row}"]
        notes_hdr.value = "Notes"
        notes_hdr.font = Font(bold=True, name="Calibri", color="FFFFFF")
        notes_hdr.fill = _header_fill()
        notes_hdr.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        row += 1

        ws.merge_cells(f"A{row}:E{row}")
        notes_cell = ws[f"A{row}"]
        notes_cell.value = data["notes"]
        notes_cell.font = Font(name="Calibri")
        notes_cell.alignment = Alignment(wrap_text=True)
        ws.row_dimensions[row].height = 40

    output = BytesIO()
    wb.save(output)
    output.seek(0)
    return output
