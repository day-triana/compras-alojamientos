"""Genera el PDF de conciliación de compras (ingresos, egresos, inventario y soportes).

Uso:
    python3 scripts/conciliacion_pdf.py base_de_datos.xlsx config_conciliacion.json salida.pdf

base_de_datos.xlsx es la exportación de la hoja "TGL · Compras alojamientos (base de datos)"
(Archivo > Descargar > Microsoft Excel). Se leen las pestañas "Registro de compras" e
"Ingresos Day". Los textos, nombres y soportes salen del JSON; ver
ejemplos/conciliacion.ejemplo.json. No subas tu JSON real ni la base de datos al repositorio.
"""
import datetime
import json
import os
import sys
import tempfile

import openpyxl
from PIL import Image as PILImage
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _estilo import (AMBAR_CLARO, BANDA, CAQUI_CLARO, GRIS, H1, H2, H3, LINEA, NOTA, OLIVA, P, PIE, S, SH,
                     paginador, pesos)

# Columnas de la pestaña "Registro de compras" (base 0)
COL = dict(fecha=0, aloj=1, cat=2, item=3, esp=4, cant=5, vu=6, tot=7, prov=8, fact=10, medio=11, nota=15, pago=17)


def fecha(v):
    return v.strftime("%d/%m/%Y") if isinstance(v, datetime.datetime) else str(v or "")


def cant(v):
    return str(int(v)) if isinstance(v, (int, float)) and float(v).is_integer() else str(v or "")


def B(t):
    return Paragraph(f"<b>{t}</b>", S)


def der(t, negrita=False):
    return Paragraph(f"<para alignment='right'>{'<b>' if negrita else ''}{t}{'</b>' if negrita else ''}</para>", S)


def tabla(filas, anchos, totales=(), resaltar=(), span=0, bandas=True):
    filas = [[c if hasattr(c, "wrap") else Paragraph(str(c), SH if i == 0 else S) for c in fila]
             for i, fila in enumerate(filas)]
    t = Table(filas, colWidths=anchos, repeatRows=1)
    st = [("GRID", (0, 0), (-1, -1), 0.4, LINEA), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
          ("BACKGROUND", (0, 0), (-1, 0), OLIVA), ("TOPPADDING", (0, 0), (-1, -1), 2.5),
          ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]
    if bandas:
        st += [("BACKGROUND", (0, i), (-1, i), BANDA) for i in range(2, len(filas), 2)]
    for i in totales:
        st.append(("BACKGROUND", (0, i), (-1, i), CAQUI_CLARO))
        if span:
            st.append(("SPAN", (0, i), (span - 1, i)))
    st += [("BACKGROUND", (0, i), (-1, i), AMBAR_CLARO) for i in resaltar]
    t.setStyle(TableStyle(st))
    return t


def main(xlsx, ruta_cfg, salida):
    cfg = json.load(open(ruta_cfg, encoding="utf-8"))
    wb = openpyxl.load_workbook(xlsx, data_only=True)
    pago_day = set(cfg.get("pagado_por_day", ["Day"]))
    pago_directo = set(cfg.get("pagado_por_directo", ["Pago directo"]))

    filas = []
    for r in wb["Registro de compras"].iter_rows(min_row=2, values_only=True):
        if r[COL["fecha"]] and r[COL["pago"]] in pago_day | pago_directo:
            filas.append({k: r[i] for k, i in COL.items()})
    day = [x for x in filas if x["pago"] in pago_day]
    directo = [x for x in filas if x["pago"] in pago_directo]
    ingresos = [r for r in wb["Ingresos Day"].iter_rows(min_row=6, values_only=True) if r[3]]

    tot_ing = sum(r[3] for r in ingresos)
    tot_egr = sum(x["tot"] for x in day)
    tot_dir = sum(x["tot"] for x in directo)
    saldo = tot_ing - tot_egr

    st = [Table([[Paragraph(cfg["titulo"], H1)]], colWidths=[5.4 * inch], hAlign="LEFT",
                style=[("LEFTPADDING", (0, 0), (-1, -1), 0)]),
          Paragraph(cfg.get("subtitulo", ""), P), Spacer(1, 6),
          Paragraph(f"Para: {cfg['para']} &nbsp;·&nbsp; Preparado por: {cfg['preparado_por']} &nbsp;·&nbsp; Fecha: {cfg['fecha']}", P),
          Spacer(1, 4), Paragraph(cfg.get("intro", ""), P)]

    st.append(Paragraph("1. Resumen", H2))
    sentido = "Day devuelve" if saldo >= 0 else "Se le debe a Day"
    res = [["Concepto", "Valor"],
           [B("Dinero recibido por Day"), der(pesos(tot_ing))],
           [B("Pagado por Day"), der(pesos(tot_egr))],
           [B(f"Saldo: {sentido}"), der(pesos(abs(saldo)), True)],
           [B("Pagos directos a proveedores (no pasaron por Day)"), der(pesos(tot_dir))],
           [B("Total invertido"), der(pesos(tot_egr + tot_dir), True)]]
    st.append(tabla(res, [5.2 * inch, 1.6 * inch], totales=(5,), resaltar=(3,), bandas=False))

    st.append(Paragraph("Distribución por alojamiento", H3))
    alojs = sorted({x["aloj"] for x in day + directo})
    dist = [["Alojamiento", "Pagado por Day", "Pagado directo", "Total"]]
    for a in alojs:
        d = sum(x["tot"] for x in day if x["aloj"] == a)
        p = sum(x["tot"] for x in directo if x["aloj"] == a)
        dist.append([a, der(pesos(d)), der(pesos(p)), der(pesos(d + p))])
    dist.append([B("Total"), der(pesos(tot_egr), True), der(pesos(tot_dir), True), der(pesos(tot_egr + tot_dir), True)])
    st.append(tabla(dist, [2.9 * inch, 1.3 * inch, 1.3 * inch, 1.3 * inch], totales=(len(dist) - 1,), bandas=False))

    cuenta = cfg.get("cuenta_entre_alojamientos")
    if cuenta:
        recibio = sum(x["tot"] for x in day if x["aloj"] == cuenta["deudor"])
        aporte = sum(r[3] for r in ingresos if r[1] == cuenta["deudor"])
        st.append(Paragraph(f"Cuenta entre {cuenta['deudor']} y {cuenta['acreedor']}", H3))
        st.append(tabla([["Concepto", "Valor"],
                         [f"Valor de lo enviado a {cuenta['deudor']}", der(pesos(recibio))],
                         [f"Efectivo que puso {cuenta['deudor']}", der(pesos(aporte))],
                         [B(f"{cuenta['deudor']} le debe a {cuenta['acreedor']}"), der(pesos(recibio - aporte), True)]],
                        [5.2 * inch, 1.6 * inch], resaltar=(3,), bandas=False))

    st.append(Paragraph("2. Dinero recibido por Day", H2))
    t = [["Fecha", "Origen", "Medio", "Soporte", "Valor"]]
    t += [[fecha(r[0]), r[1], r[2], r[4], der(pesos(r[3]))] for r in ingresos]
    t.append([B("Total recibido"), "", "", "", der(pesos(tot_ing), True)])
    st.append(tabla(t, [0.75 * inch, 1.75 * inch, 1.1 * inch, 2.45 * inch, 0.95 * inch], totales=(len(t) - 1,), span=4))

    st.append(Paragraph("3. Lo que pagó Day, por proveedor", H2))
    provs = {}
    for x in day:
        provs.setdefault(x["prov"], {"tot": 0, "fecha": x["fecha"], "fact": x["fact"], "medio": x["medio"]})
        provs[x["prov"]]["tot"] += x["tot"]
    t = [["Fecha", "Proveedor", "Soporte", "Medio de pago", "Valor"]]
    t += [[fecha(v["fecha"]), k, v["fact"] or "Sin soporte", v["medio"] or "Sin dato", der(pesos(v["tot"]))]
          for k, v in provs.items()]
    t.append([B("Total pagado por Day"), "", "", "", der(pesos(tot_egr), True)])
    st.append(tabla(t, [0.75 * inch, 2.35 * inch, 1.75 * inch, 1.2 * inch, 0.95 * inch], totales=(len(t) - 1,), span=4))
    if directo:
        st.append(Paragraph("Pagos directos a proveedores", H3))
        t = [["Fecha", "Concepto", "Proveedor", "Referencia", "Valor"]]
        t += [[fecha(x["fecha"]), x["item"], x["prov"], x["fact"] or "", der(pesos(x["tot"]))] for x in directo]
        t.append([B("Total pagado directo"), "", "", "", der(pesos(tot_dir), True)])
        st.append(tabla(t, [0.75 * inch, 1.5 * inch, 2.35 * inch, 1.45 * inch, 0.95 * inch], totales=(len(t) - 1,), span=4))

    st += [PageBreak(), Paragraph("4. Detalle producto por producto", H2)]
    t = [["Fecha", "Proveedor", "Producto", "Alojamiento", "Cant.", "V. unitario", "Total", "Pagó"]]
    for x in day + directo:
        prod = x["item"] + (f" · {x['esp']}" if x["esp"] else "")
        t.append([fecha(x["fecha"]), x["prov"], prod, x["aloj"], der(cant(x["cant"])), der(pesos(x["vu"])),
                  der(pesos(x["tot"])), "Day" if x in day else "Directo"])
    t.append([B("Total"), "", "", "", "", "", der(pesos(tot_egr + tot_dir), True), ""])
    st.append(tabla(t, [0.68 * inch, 1.35 * inch, 2.05 * inch, 0.95 * inch, 0.38 * inch, 0.72 * inch, 0.72 * inch, 0.55 * inch],
                    totales=(len(t) - 1,), span=6))

    no_inv = set(cfg.get("categorias_no_inventario", []))
    st += [PageBreak(), Paragraph("5. Inventario de lo comprado", H2)]
    for a in alojs:
        items = [x for x in day + directo if x["aloj"] == a and x["cat"] not in no_inv
                 and "abono" not in str(x["item"]).lower()]
        if not items:
            continue
        st.append(Paragraph(a, H3))
        t = [["Categoría", "Producto", "Cant.", "V. unitario", "Total"]]
        t += [[x["cat"], x["item"] + (f" · {x['esp']}" if x["esp"] else ""), der(cant(x["cant"])),
               der(pesos(x["vu"])), der(pesos(x["tot"]))] for x in items]
        t.append([B("Total"), B(f"{len(items)} referencias"), "", "", der(pesos(sum(x['tot'] for x in items)), True)])
        st.append(tabla(t, [1.0 * inch, 3.6 * inch, 0.5 * inch, 0.85 * inch, 0.9 * inch], totales=(len(t) - 1,)))
    if cfg.get("nota_inventario"):
        st.append(Paragraph(cfg["nota_inventario"], NOTA))

    if cfg.get("pendientes"):
        st.append(Paragraph("6. Pendiente", H2))
        for p in cfg["pendientes"]:
            st += [Paragraph("• " + p, P), Spacer(1, 2)]

    if cfg.get("anexo"):
        st += [PageBreak(), Paragraph("Anexo: soportes", H2)]
        tmp = tempfile.mkdtemp(); n = 0
        for seccion in cfg["anexo"]:
            st.append(Paragraph(seccion["seccion"], H3))
            imgs = seccion["imagenes"]
            for j in range(0, len(imgs), 2):
                celdas = []
                for img in imgs[j:j + 2]:
                    n += 1
                    im = PILImage.open(img["ruta"]).convert("RGB"); im.thumbnail((1100, 1500))
                    ruta = os.path.join(tmp, f"a{n}.jpg"); im.save(ruta, quality=72)
                    w, h = im.size; esc = min(3.35 * inch / w, 7.6 * inch / h)
                    celdas.append([Image(ruta, width=w * esc, height=h * esc), Spacer(1, 3), Paragraph(img["pie"], PIE)])
                if len(celdas) == 1:
                    celdas.append("")
                t = Table([celdas], colWidths=[3.5 * inch, 3.5 * inch])
                t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("ALIGN", (0, 0), (-1, -1), "CENTER")]))
                st += [t, Spacer(1, 8)]

    primera, demas = paginador(cfg.get("logo"), cfg.get("pie_pagina", "The Gud Living · Conciliación de compras"))
    doc = SimpleDocTemplate(salida, pagesize=letter, leftMargin=0.6 * inch, rightMargin=0.6 * inch,
                            topMargin=0.6 * inch, bottomMargin=0.7 * inch, title=cfg["titulo"])
    doc.build(st, onFirstPage=primera, onLaterPages=demas)
    print(f"{salida} · ingresos {pesos(tot_ing)} · egresos {pesos(tot_egr)} · saldo {pesos(saldo)}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
