"""Draws the Market Pulse app icon and saves assets/icon.png and assets/icon.icns (macOS).

Deep teal squircle with a soft top light, a faint chart grid, five candlesticks in cream and gold, and a pulse line
that ends in a gold dot. Run from the project folder: python tools/make_icon.py
"""
import subprocess
import tempfile
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QColor, QGuiApplication, QImage, QLinearGradient, QPainter, QPainterPath, QPen,
                           QRadialGradient)

TEAL_TOP, TEAL_BOTTOM = "#145a50", "#0a2b27"
CREAM, GOLD, GOLD_DEEP = "#f4ecd8", "#e2b04a", "#b9822a"


def squircle(r: QRectF, n: float = 5.0, steps: int = 240) -> QPainterPath:
    """Superellipse, the shape of macOS app icons (smoother than a rounded rectangle)."""
    import math
    cx, cy, a, b = r.center().x(), r.center().y(), r.width() / 2, r.height() / 2
    path = QPainterPath()
    for i in range(steps + 1):
        t = 2 * math.pi * i / steps
        c, s = math.cos(t), math.sin(t)
        x = cx + a * math.copysign(abs(c) ** (2 / n), c)
        y = cy + b * math.copysign(abs(s) ** (2 / n), s)
        path.moveTo(x, y) if i == 0 else path.lineTo(x, y)
    path.closeSubpath()
    return path


def draw(size: int) -> QImage:
    s = size
    img = QImage(s, s, QImage.Format_ARGB32); img.fill(Qt.transparent)
    p = QPainter(img); p.setRenderHint(QPainter.Antialiasing)
    m = s * 0.085                                       # Apple's icon grid leaves a margin around the shape
    box = QRectF(m, m, s - 2 * m, s - 2 * m)
    shape = squircle(box)

    # drop shadow
    p.save(); p.translate(0, s * 0.012)
    p.fillPath(shape, QColor(0, 0, 0, 45)); p.restore()

    # body: vertical teal gradient + a soft light from the top
    g = QLinearGradient(box.topLeft(), box.bottomLeft())
    g.setColorAt(0, QColor(TEAL_TOP)); g.setColorAt(1, QColor(TEAL_BOTTOM))
    p.fillPath(shape, g)
    p.save(); p.setClipPath(shape)
    light = QRadialGradient(QPointF(s * 0.5, box.top()), s * 0.75)
    light.setColorAt(0, QColor(255, 255, 255, 46)); light.setColorAt(1, QColor(255, 255, 255, 0))
    p.fillRect(box, light)

    # faint chart grid
    if s >= 64:
        p.setPen(QPen(QColor(255, 255, 255, 22), max(1.0, s * 0.003)))
        for k in range(1, 4):
            y = box.top() + box.height() * (0.25 * k)
            p.drawLine(QPointF(box.left() + s * 0.08, y), QPointF(box.right() - s * 0.08, y))

    candles = [(0.29, 0.66, 0.58, 0.70, 0.53), (0.395, 0.60, 0.64, 0.68, 0.56), (0.50, 0.62, 0.50, 0.66, 0.45),
               (0.605, 0.52, 0.55, 0.60, 0.47), (0.71, 0.54, 0.38, 0.58, 0.32)]
    # pulse line through the closes, ending in a gold dot
    pts = [QPointF(s * 0.20, s * 0.66)] + [QPointF(s * x, s * c) for x, o, c, lo, hi in candles] + \
          [QPointF(s * 0.80, s * 0.34)]
    line = QPainterPath(pts[0])
    for q in pts[1:]:
        line.lineTo(q)
    glow = QPen(QColor(226, 176, 74, 45), s * 0.03, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setBrush(Qt.NoBrush); p.setPen(glow); p.drawPath(line)
    p.setPen(QPen(QColor(GOLD), s * 0.011, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)); p.drawPath(line)
    # candlesticks: (x, open, close, low, high) as fractions of the icon
    w = s * 0.062
    for i, (x, o, c, lo, hi) in enumerate(candles):
        up = c < o
        col = QColor(GOLD) if i == len(candles) - 1 else QColor(CREAM if up else "#7fa79d")
        p.setPen(QPen(col, max(1.0, s * 0.011), Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(s * x, s * hi), QPointF(s * x, s * lo))
        body = QRectF(s * x - w / 2, s * min(o, c), w, s * abs(o - c))
        p.setPen(Qt.NoPen); p.setBrush(col)
        p.drawRoundedRect(body, w * 0.18, w * 0.18)

    end = pts[-1]
    halo = QRadialGradient(end, s * 0.08)
    halo.setColorAt(0, QColor(226, 176, 74, 150)); halo.setColorAt(1, QColor(226, 176, 74, 0))
    p.setPen(Qt.NoPen); p.setBrush(halo); p.drawEllipse(end, s * 0.08, s * 0.08)
    p.setBrush(QColor(GOLD)); p.drawEllipse(end, s * 0.032, s * 0.032)
    p.setBrush(QColor("#fff6df")); p.drawEllipse(end, s * 0.013, s * 0.013)
    p.restore()

    # thin inner rim for a finished edge
    p.setPen(QPen(QColor(255, 255, 255, 40), max(1.0, s * 0.004))); p.setBrush(Qt.NoBrush)
    p.drawPath(squircle(box.adjusted(s * 0.003, s * 0.003, -s * 0.003, -s * 0.003)))
    p.end()
    return img


if __name__ == "__main__":
    app = QGuiApplication([])
    out = Path(__file__).resolve().parent.parent / "assets"
    draw(1024).save(str(out / "icon.png"))
    with tempfile.TemporaryDirectory() as d:
        iset = Path(d) / "icon.iconset"; iset.mkdir()
        for n in (16, 32, 128, 256, 512):
            draw(n).save(str(iset / f"icon_{n}x{n}.png"))
            draw(n * 2).save(str(iset / f"icon_{n}x{n}@2x.png"))
        subprocess.run(["iconutil", "-c", "icns", str(iset), "-o", str(out / "icon.icns")], check=True)
    print("saved", out / "icon.png", out / "icon.icns")
