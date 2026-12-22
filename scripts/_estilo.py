"""Estilo compartido (colores, fuentes y pie de página) para los PDF de The Gud Living."""
import os
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont

FUENTES = "/usr/share/fonts/truetype/liberation/"
pdfmetrics.registerFont(TTFont("R", FUENTES + "LiberationSans-Regular.ttf"))
pdfmetrics.registerFont(TTFont("B", FUENTES + "LiberationSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("I", FUENTES + "LiberationSans-Italic.ttf"))
registerFontFamily("R", normal="R", bold="B", italic="I", boldItalic="B")

# Paleta de The Gud Living
OLIVA = colors.HexColor("#3F411F")
CREMA = colors.HexColor("#F1E0C9")
AMBAR = colors.HexColor("#F1A951")
CAQUI_CLARO = colors.HexColor("#E8E3CF")
AMBAR_CLARO = colors.HexColor("#FBE3C3")
LINEA = colors.HexColor("#D6D0B8")
BANDA = colors.HexColor("#F7F5EE")
GRIS = colors.HexColor("#6C694A")

H1 = ParagraphStyle("h1", fontName="B", fontSize=18, leading=22, textColor=OLIVA)
H2 = ParagraphStyle("h2", fontName="B", fontSize=12, leading=15, textColor=OLIVA, spaceBefore=12, spaceAfter=6, keepWithNext=1)
H3 = ParagraphStyle("h3", fontName="B", fontSize=10, leading=13, textColor=OLIVA, spaceBefore=8, spaceAfter=4, keepWithNext=1)
P = ParagraphStyle("p", fontName="R", fontSize=9.5, leading=13)
S = ParagraphStyle("s", fontName="R", fontSize=8, leading=10.5)
SH = ParagraphStyle("sh", parent=S, fontName="B", textColor=CREMA)
NOTA = ParagraphStyle("n", fontName="I", fontSize=8, leading=10.5, textColor=GRIS)
PIE = ParagraphStyle("c", fontName="R", fontSize=8, leading=10, textColor=GRIS, alignment=1)


def pesos(v):
    """Formato de pesos colombianos: $ 1.234.567."""
    if v is None or v == "":
        return ""
    return "$ " + f"{round(v):,}".replace(",", ".")


def paginador(logo, texto_pie):
    """Devuelve (primera_pagina, demas_paginas) para SimpleDocTemplate.build."""
    def pie(c, doc):
        c.saveState()
        c.setStrokeColor(AMBAR); c.setLineWidth(1.2)
        c.line(0.6 * inch, 0.62 * inch, letter[0] - 0.6 * inch, 0.62 * inch)
        c.setFont("R", 7); c.setFillColor(GRIS)
        c.drawString(0.6 * inch, 0.45 * inch, texto_pie)
        c.drawRightString(letter[0] - 0.6 * inch, 0.45 * inch, f"Página {doc.page}")
        c.restoreState()

    def primera(c, doc):
        if logo and os.path.exists(logo):
            c.saveState()
            c.drawImage(logo, letter[0] - 2.05 * inch, letter[1] - 1.7 * inch,
                        width=1.45 * inch, height=1.45 * inch, mask="auto")
            c.restoreState()
        pie(c, doc)

    return primera, pie
