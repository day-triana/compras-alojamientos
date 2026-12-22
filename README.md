# compras-alojamientos

Scripts para generar los PDF de compras de los alojamientos que opera The Gud Living:

- **Conciliación de compras** (`scripts/conciliacion_pdf.py`): dinero recibido, lo pagado por proveedor, pagos directos, detalle producto por producto, inventario por alojamiento, pendientes y anexo de soportes.
- **Cuenta de cobro** (`scripts/cuenta_cobro_pdf.py`): reembolso de compras con resumen por proveedor, detalle, entregas, forma de pago, firmas y anexo de soportes.
- **Conversión de fotos** (`scripts/heic_a_jpg.py`): pasa fotos HEIC del iPhone a JPG.

Los PDF usan los colores de The Gud Living (verde oliva, ámbar, caqui y crema).

## Privacidad

Este repositorio es público. **Solo contiene código y ejemplos con datos ficticios.**
Los datos reales (base de datos de compras, facturas, comprobantes, nombres, números de cuenta y de Nequi) viven en Google Drive y en archivos locales que `.gitignore` deja por fuera: `datos/`, `salida/`, `marca/`, `config*.json` y cualquier PDF, Excel o imagen.

## Uso

```bash
pip install reportlab pillow openpyxl pillow-heif
```

1. Copia el ejemplo a un archivo local (no se sube):
   ```bash
   cp ejemplos/cuenta_cobro.ejemplo.json config_cobro.json
   ```
2. Llena `config_cobro.json` con los datos reales.
3. Pon el logo en `marca/logo_oscuro.png` y las fotos de los soportes en `datos/`.
4. Genera el PDF:
   ```bash
   python3 scripts/cuenta_cobro_pdf.py config_cobro.json salida/cuenta_de_cobro.pdf
   ```

Para la conciliación, exporta la base de datos de Google Sheets a Excel (`datos/base.xlsx`) y usa `ejemplos/conciliacion.ejemplo.json` como plantilla:

```bash
python3 scripts/conciliacion_pdf.py datos/base.xlsx config_conciliacion.json salida/conciliacion.pdf
```

Las fuentes vienen de `/usr/share/fonts/truetype/liberation/` (Liberation Sans).
