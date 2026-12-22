"""Genera una cuenta de cobro en PDF con el estilo de The Gud Living.

Uso:
    python3 scripts/cuenta_cobro_pdf.py config_cobro.json salida.pdf

Todos los datos (personas, montos, número de pago, soportes) salen del archivo
JSON. Ver ejemplos/cuenta_cobro.ejemplo.json. No subas tu JSON real al repositorio.
"""
import json
import os
import sys
import tempfile

from PIL import Image as PILImage
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.platypus import PageBreak, Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _estilo import (AMBAR, AMBAR_CLARO, BANDA, CAQUI_CLARO, GRIS, H1, H2, LINEA, NOTA, OLIVA, P, PIE,
                     S, SH, paginador, pesos)


def der(texto, negrita=False):
    t = f"<b>{texto}</b>" if negrita else texto
    return Paragraph(f"<para alignment='right'>{t}</para>", S)


def tabla(filas, anchos, total=True, span_hasta=None):
    t = Table(filas, colWidths=anchos, repeatRows=1)
    st = [("BACKGROUND", (0, 0), (-1, 0), OLIVA), ("GRID", (0, 0), (-1, -1), 0.4, LINEA),
          ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 3),
          ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    ultima = len(filas) - 1 if total else len(filas)
    for i in range(2, ultima, 2):
        st.append(("BACKGROUND", (0, i), (-1, i), BANDA))
    if total:
        st.append(("BACKGROUND", (0, -1), (-1, -1), CAQUI_CLARO))
        if span_hasta is not None:
            st.append(("SPAN", (0, -1), (span_hasta, -1)))
    t.setStyle(TableStyle(st))
    return t


def main(ruta_config, salida):
    cfg = json.load(open(ruta_config, encoding="utf-8"))
    items = cfg["items"]
    total = sum(i["cantidad"] * i["valor_unitario"] for i in items)

    st = [Table([[Paragraph(cfg.get("titulo", "Cuenta de cobro"), H1)]], colWidths=[5.0 * inch], hAlign="LEFT",
                style=[("LEFTPADDING", (0, 0), (-1, -1), 0)]),
          Paragraph(cfg.get("subtitulo", ""), P), Spacer(1, 14)]

    enc = [[Paragraph(f"<b>{k}</b>", S), Paragraph(cfg[c], S)]
           for k, c in [("Para", "para"), ("De", "de"), ("Fecha", "fecha"), ("Concepto", "concepto")]]
    t = Table(enc, colWidths=[1.1 * inch, 5.7 * inch])
    t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.4, LINEA), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    st += [t, Spacer(1, 14)]

    caja = Table([[Paragraph(f"<b>{cfg.get('etiqueta_total', 'Valor a reembolsar')}</b>", P),
                   Paragraph(f"<para alignment='right'><b>{pesos(total)}</b></para>", P)]],
                 colWidths=[4.3 * inch, 2.5 * inch])
    caja.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), AMBAR_CLARO), ("BOX", (0, 0), (-1, -1), 1.2, AMBAR),
                              ("TOPPADDING", (0, 0), (-1, -1), 10), ("BOTTOMPADDING", (0, 0), (-1, -1), 10)]))
    st.append(caja)
    if cfg.get("valor_en_letras"):
        st.append(Paragraph(cfg["valor_en_letras"], NOTA))

    # Resumen por proveedor
    st.append(Paragraph("Resumen por proveedor", H2))
    prov = {}
    for i in items:
        prov.setdefault(i["proveedor"], [i["fecha"], 0])
        prov[i["proveedor"]][1] += i["cantidad"] * i["valor_unitario"]
    soportes = cfg.get("soportes_por_proveedor", {})
    filas = [[Paragraph(h, SH) for h in ["Fecha", "Proveedor", "Soporte", "Valor"]]]
    for p, (f, v) in prov.items():
        filas.append([Paragraph(f, S), Paragraph(p, S), Paragraph(soportes.get(p, "Sin soporte"), S), der(pesos(v))])
    filas.append([Paragraph("<b>Total</b>", S), "", "", der(pesos(total), True)])
    st.append(tabla(filas, [1.1 * inch, 1.9 * inch, 2.6 * inch, 1.2 * inch], span_hasta=2))

    # Detalle
    st.append(Paragraph("Detalle de lo comprado", H2))
    filas = [[Paragraph(h, SH) for h in ["Fecha", "Proveedor", "Producto", "Cant.", "V. unitario", "Total"]]]
    for i in items:
        filas.append([Paragraph(i["fecha"], S), Paragraph(i["proveedor"], S), Paragraph(i["producto"], S),
                      der(str(i["cantidad"])), der(pesos(i["valor_unitario"])),
                      der(pesos(i["cantidad"] * i["valor_unitario"]))])
    filas.append([Paragraph("<b>Total</b>", S), "", "", "", "", der(pesos(total), True)])
    st.append(tabla(filas, [1.0 * inch, 1.05 * inch, 2.55 * inch, 0.5 * inch, 0.85 * inch, 0.85 * inch], span_hasta=4))
    if cfg.get("nota_detalle"):
        st.append(Paragraph(cfg["nota_detalle"], NOTA))

    # Entregas (opcional)
    if cfg.get("entregas"):
        st.append(Paragraph(cfg.get("titulo_entregas", "Entregas"), H2))
        filas = [[Paragraph(h, SH) for h in ["Persona", "Rol", "Qué recibió", "Valor"]]]
        for e in cfg["entregas"]:
            filas.append([Paragraph(f"<b>{e['persona']}</b>", S), Paragraph(e.get("rol", ""), S),
                          Paragraph(e["que_recibio"], S), der(pesos(e["valor"]) if e.get("valor") else "Ver nota")])
        st.append(tabla(filas, [1.35 * inch, 2.05 * inch, 2.45 * inch, 0.95 * inch], total=False))
        if cfg.get("nota_entregas"):
            st.append(Paragraph(cfg["nota_entregas"], NOTA))

    if cfg.get("forma_de_pago"):
        st += [Paragraph("Forma de pago", H2), Paragraph(cfg["forma_de_pago"], P)]
    if cfg.get("firmas"):
        st.append(Spacer(1, 36))
        st.append(Table([[Paragraph("_______________________________<br/>" + f, S) for f in cfg["firmas"]]],
                        colWidths=[3.4 * inch] * len(cfg["firmas"])))

    # Anexo con soportes (opcional)
    if cfg.get("anexo"):
        st += [PageBreak(), Paragraph("Anexo: soportes", H2)]
        tmp = tempfile.mkdtemp()
        for n, a in enumerate(cfg["anexo"]):
            im = PILImage.open(a["ruta"]).convert("RGB"); im.thumbnail((1400, 1400))
            ruta = os.path.join(tmp, f"img{n}.jpg"); im.save(ruta, quality=75)
            w, h = im.size; esc = min(6.8 * inch / w, 4.0 * inch / h)
            t = Table([[[Image(ruta, width=w * esc, height=h * esc), Spacer(1, 3), Paragraph(a["pie"], PIE)]]],
                      colWidths=[7.0 * inch])
            t.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
            st += [t, Spacer(1, 8)]

    primera, demas = paginador(cfg.get("logo"), cfg.get("pie_pagina", "The Gud Living · Cuenta de cobro"))
    doc = SimpleDocTemplate(salida, pagesize=letter, leftMargin=0.6 * inch, rightMargin=0.6 * inch,
                            topMargin=0.6 * inch, bottomMargin=0.75 * inch, title=cfg.get("titulo", "Cuenta de cobro"))
    doc.build(st, onFirstPage=primera, onLaterPages=demas)
    print(f"{salida} · total {pesos(total)}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
