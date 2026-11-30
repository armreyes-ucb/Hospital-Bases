import re
from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from config import HOSPITAL_TIMEZONE


def build_history_filename(dni):
    safe_dni = re.sub(r"[^A-Za-z0-9_-]", "", str(dni or "")).strip()
    return f"paciente-{safe_dni or 'sin-dni'}-historial.pdf"


def _paragraph_text(value):
    text = str(value or "").replace("\r\n", "\n").replace("\r", "\n")
    return escape(text).replace("\n", "<br/>")


def _format_datetime(value):
    if not value:
        return "—"
    if isinstance(value, datetime):
        return value.strftime("%d/%m/%Y %H:%M")
    return str(value)


def _format_date(value):
    if not value:
        return "—"
    if isinstance(value, datetime):
        return value.strftime("%d/%m/%Y")

    text = str(value).strip()
    try:
        return datetime.strptime(text, "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        return text or "—"


def _build_styles():
    styles = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "PdfTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=22,
            textColor=colors.HexColor("#123b52"),
            spaceAfter=4,
        ),
        "subtitle": ParagraphStyle(
            "PdfSubtitle",
            parent=styles["Normal"],
            fontSize=10,
            leading=14,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#667085"),
            spaceAfter=6,
        ),
        "section": ParagraphStyle(
            "PdfSection",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=15,
            textColor=colors.HexColor("#176b87"),
            spaceBefore=14,
            spaceAfter=6,
        ),
        "label": ParagraphStyle(
            "PdfLabel",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#172b4d"),
        ),
        "value": ParagraphStyle(
            "PdfValue",
            parent=styles["Normal"],
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#172b4d"),
        ),
        "note_header": ParagraphStyle(
            "PdfNoteHeader",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#176b87"),
        ),
        "note_body": ParagraphStyle(
            "PdfNoteBody",
            parent=styles["Normal"],
            fontSize=9.5,
            leading=14,
            textColor=colors.HexColor("#172b4d"),
            spaceAfter=4,
        ),
    }


def _patient_table(patient, total_notes, styles):
    rows = [
        ("Nombre completo", patient.nombre),
        ("DNI", patient.dni),
        ("Fecha de nacimiento", _format_date(patient.fecha_nacimiento)),
        ("Teléfono", patient.telefono),
        ("Fecha de registro", _format_datetime(patient.fecha_registro)),
        ("Total de notas", str(total_notes)),
    ]
    table_rows = [
        [
            Paragraph(_paragraph_text(label), styles["label"]),
            Paragraph(_paragraph_text(value), styles["value"]),
        ]
        for label, value in rows
    ]
    table = Table(table_rows, colWidths=[4.2 * cm, 12.0 * cm], hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eef5f8")),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#e5ebf0")),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e5ebf0")),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table


def generate_medical_history_pdf(patient, notes):
    generated_at = datetime.now(HOSPITAL_TIMEZONE)
    generated_label = generated_at.strftime("%d/%m/%Y %H:%M")
    styles = _build_styles()

    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=1.8 * cm,
        bottomMargin=2 * cm,
        title=f"Historial médico - {patient.nombre}",
        author="Centro Médico",
        subject="Historial de notas médicas",
    )

    story = [
        Paragraph("Centro Médico", styles["title"]),
        Paragraph("Historial médico del paciente", styles["subtitle"]),
        Paragraph(f"Generado el {generated_label}", styles["subtitle"]),
        Paragraph("Datos del paciente", styles["section"]),
        _patient_table(patient, len(notes), styles),
        Paragraph("Notas médicas", styles["section"]),
    ]

    if notes:
        for index, note in enumerate(notes):
            note_header = (
                f"{_format_datetime(note.fecha_hora)} · "
                f"{_paragraph_text(note.medico_nombre or 'Médico no disponible')}"
            )
            story.append(Paragraph(note_header, styles["note_header"]))
            story.append(
                Paragraph(
                    _paragraph_text(note.contenido) or "Sin contenido",
                    styles["note_body"],
                )
            )
            if index < len(notes) - 1:
                story.append(
                    HRFlowable(
                        width="100%",
                        thickness=0.5,
                        color=colors.HexColor("#e5ebf0"),
                        spaceBefore=6,
                        spaceAfter=8,
                    )
                )
    else:
        story.append(
            Paragraph("Sin notas médicas registradas", styles["value"])
        )

    def draw_footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#667085"))
        canvas.drawString(2 * cm, 1.2 * cm, f"Generado el {generated_label}")
        canvas.drawRightString(
            A4[0] - 2 * cm, 1.2 * cm, f"Página {doc.page}"
        )
        canvas.restoreState()

    document.build(story, onFirstPage=draw_footer, onLaterPages=draw_footer)
    buffer.seek(0)
    return buffer
