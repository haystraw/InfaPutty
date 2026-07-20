"""Convert PuTTY_Icon.svg to app.ico using PySide6 + Pillow.
Run once before building the EXE: python build_icon.py
"""

import sys
import os
from PySide6.QtWidgets import QApplication
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtGui import QImage, QPainter
from PySide6.QtCore import QSize, Qt
from PIL import Image
import io

SVG_PATH = os.path.join(os.path.dirname(__file__), "PuTTY_Icon.svg")
ICO_PATH = os.path.join(os.path.dirname(__file__), "app.ico")
SIZES = [16, 24, 32, 48, 64, 128, 256]


def svg_to_pil(svg_path: str, size: int) -> Image.Image:
    renderer = QSvgRenderer(svg_path)
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    renderer.render(painter)
    painter.end()
    # Convert QImage bytes → Pillow
    buf = image.bits().tobytes()
    pil = Image.frombytes("RGBA", (size, size), buf, "raw", "BGRA")
    return pil


def main():
    app = QApplication(sys.argv)
    frames = [svg_to_pil(SVG_PATH, s) for s in SIZES]
    # Save as multi-size ICO
    frames[0].save(ICO_PATH, format="ICO", sizes=[(s, s) for s in SIZES],
                   append_images=frames[1:])
    print(f"Saved {ICO_PATH} with sizes {SIZES}")


if __name__ == "__main__":
    main()
