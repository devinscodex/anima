"""Software drawing of a model.scene() with QPainter."""
from . import model
from .qt import QtCore, QtGui

QColor = QtGui.QColor
QPointF = QtCore.QPointF


def mix(a, b, t):
    return QColor(round(a.red() + (b.red() - a.red()) * t),
                  round(a.green() + (b.green() - a.green()) * t),
                  round(a.blue() + (b.blue() - a.blue()) * t))


def paint(painter, width, height, scene, bg, fg, accent, shading="soft"):
    """Paint into the (width, height) area. shading: "off" | "flat" | "soft"."""
    faces, overlays = scene
    scale = min(width, height) / model.EXTENT
    cx, cy = width / 2, height / 2

    def at(p):
        return QPointF(cx + p[0] * scale, cy - p[1] * scale)

    unit = max(1.0, min(width, height) / 420)
    dark = bg.lightness() < 128

    def pen(color, w, style=QtCore.Qt.PenStyle.SolidLine):
        p = QtGui.QPen(color, w * unit, style)
        p.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
        return p

    pens = {
        "outline": pen(fg, 1.8),
        "edge": pen(mix(bg, fg, 0.55), 0.8),
        "guide": pen(accent, 1.4),
        "shadow": pen(mix(accent, QColor(235, 90, 60), 0.85), 2.2),
    }
    def fill(points, light):
        # Brighter means more light on both dark and light themes.
        color = mix(bg, fg, 0.07 + 0.55 * light if dark else 0.04 + 0.46 * (1 - light))
        painter.setPen(QtGui.QPen(color, 1.0))  # same-colour pen hides seams between faces
        painter.setBrush(color)
        painter.drawPolygon(QtGui.QPolygonF([at(p) for p in points]))

    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    for points, lit, soft, lines in faces:
        if shading == "flat":
            if lit == points:
                fill(points, 0.85)
            else:
                fill(points, 0.15)
                if len(lit) > 2:
                    fill(lit, 0.85)
        else:
            fill(points, 0.8 if shading == "off" else 0.12 + 0.82 * soft)
        for kind, a, b in lines:
            painter.setPen(pens[kind])
            painter.drawLine(at(a), at(b))
    painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
    for kind, points in overlays:
        painter.setPen(pen(accent, 1.8 if kind == "ear" else 1.2))
        painter.drawPolyline(QtGui.QPolygonF([at(p) for p in points]))


def image(width, height, scene, shading="soft"):
    """Transparent ARGB32 picture of the head for the canvas, in non-photo blue on white
    so it reads on paper whatever the UI theme is."""
    img = QtGui.QImage(width, height, QtGui.QImage.Format.Format_ARGB32)
    img.fill(0)
    painter = QtGui.QPainter(img)
    paint(painter, width, height, scene, QColor(255, 255, 255), QColor(40, 90, 170),
          QColor(0, 140, 220), shading)
    painter.end()
    return img
