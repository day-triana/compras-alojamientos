"""Convierte las fotos HEIC (iPhone) de una carpeta a JPG para poder leerlas o anexarlas.

Uso:
    pip install pillow pillow-heif
    python3 scripts/heic_a_jpg.py carpeta_con_fotos
"""
import glob
import os
import sys

import pillow_heif
from PIL import Image, ImageOps

pillow_heif.register_heif_opener()

if len(sys.argv) != 2:
    sys.exit(__doc__)
for f in sorted(glob.glob(os.path.join(sys.argv[1], "*.[hH][eE][iI][cC]"))):
    im = ImageOps.exif_transpose(Image.open(f))
    im.thumbnail((1600, 1600))
    salida = os.path.splitext(f)[0] + ".jpg"
    im.convert("RGB").save(salida, quality=85)
    print(salida, im.size)
