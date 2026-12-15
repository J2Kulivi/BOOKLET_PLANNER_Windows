from pathlib import Path
from reportlab.graphics.shapes import Drawing, Rect, String, Line
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


def _build_sheet_diagram(sheet_data: dict, width_mm: float = 170.0) -> Drawing:
    """Desenho vetorial simples de frente/verso para conferência de imposição."""
    height_mm = 30.0
    d = Drawing(width_mm * mm, height_mm * mm)
    half_w = (width_mm - 8) / 2.0

    for idx, side in enumerate(("front", "back")):
        x0 = (idx * (half_w + 8)) * mm
        y0 = 4 * mm
        w = half_w * mm
        h = 20 * mm

        d.add(Rect(x0, y0, w, h, strokeColor=colors.HexColor("#334155"), fillColor=colors.white, strokeWidth=0.8))
        d.add(Line(x0 + w / 2, y0, x0 + w / 2, y0 + h, strokeColor=colors.HexColor("#94a3b8"), strokeDashArray=[3, 2]))

        left_p, right_p = sheet_data[side]
        label_side = "FRENTE" if side == "front" else "VERSO"
        d.add(String(x0, y0 + h + 2 * mm, f"Folha {sheet_data['sheet']} — {label_side}", fontSize=7, fillColor=colors.HexColor("#173b61")))
        d.add(String(x0 + w * 0.22, y0 + h * 0.45, str(left_p), fontSize=8, fillColor=colors.HexColor("#0f172a")))
        d.add(String(x0 + w * 0.72, y0 + h * 0.45, str(right_p), fontSize=8, fillColor=colors.HexColor("#0f172a")))

    return d


def export_imposition_pdf(
    path,
    data,
    page_count,
    stock_name,
    finished_size,
    binding="Grampo ao meio",
    include_diagrams=True,
):
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
    )

    base_styles = getSampleStyleSheet()
    small_grey = ParagraphStyle(
        name="BookletSmallGrey",
        parent=base_styles["Normal"],
        textColor=colors.HexColor("#64748b"),
        fontSize=8,
    )

    flip_label = "Borda longa (padrão)" if data.get("flip_mode") != "short_edge" else "Borda curta"
    creep_mm = data.get("paper_thickness_mm", 0.0)

    story = [
        Paragraph("BOOKLET PLANNER", base_styles["Title"]),
        Paragraph("Relatório técnico de imposição gráfica", base_styles["Heading2"]),
        Spacer(1, 4 * mm),
        Paragraph(
            f"<b>Páginas originais:</b> {page_count} &nbsp;&nbsp; "
            f"<b>Total imposto:</b> {data['total_pages']} &nbsp;&nbsp; "
            f"<b>Folhas:</b> {len(data['sheets'])} &nbsp;&nbsp; "
            f"<b>Brancas:</b> {data['blank_count']}",
            base_styles["Normal"],
        ),
        Paragraph(
            f"<b>Encadernação:</b> {binding} &nbsp;&nbsp; "
            f"<b>Papel:</b> {stock_name} &nbsp;&nbsp; "
            f"<b>Formato final:</b> {finished_size} &nbsp;&nbsp; "
            f"<b>Viragem:</b> {flip_label}",
            base_styles["Normal"],
        ),
        Spacer(1, 5 * mm),
    ]

    rows = [["Folha", "Frente (E | D)", "Verso (E | D)", "Creep ref."]]
    for sh in data["sheets"]:
        front = " | ".join(str(x) for x in sh["front"])
        back = " | ".join(str(x) for x in sh["back"])
        creep = f"{sh.get('creep_mm', 0.0):.2f} mm"
        rows.append([str(sh["sheet"]), front, back, creep])

    table = Table(rows, colWidths=[18 * mm, 58 * mm, 58 * mm, 26 * mm], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#173b61")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
        ("PADDING", (0, 0), (-1, -1), 6),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("ALIGN", (-1, 0), (-1, -1), "RIGHT"),
    ]))
    story.append(table)

    if include_diagrams and len(data["sheets"]) <= 40:
        story.append(Spacer(1, 6 * mm))
        for sh in data["sheets"]:
            story.append(_build_sheet_diagram(sh))
            story.append(Spacer(1, 2 * mm))

    story.extend([
        Spacer(1, 6 * mm),
        Paragraph(
            f"Nota: espessura de referência {creep_mm:.2f} mm/folha. Confirme sangria (bleed), "
            "marcas de corte, pinça da máquina e viragem frente/verso numa prova física antes da tiragem.",
            small_grey,
        ),
    ])
    doc.build(story)