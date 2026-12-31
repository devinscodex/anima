#!/usr/bin/env python3
"""Render the real panel widget offscreen to PNGs. Usage: shots.py OUTDIR  (needs PyQt5 or PyQt6)."""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pykrita"))

from anima_angleref import model, panel  # noqa: E402
from anima_angleref.qt import QtGui, QtWidgets  # noqa: E402


def dark(app):
    app.setStyle("Fusion")
    pal = QtGui.QPalette()
    role = QtGui.QPalette.ColorRole
    for name, rgb in (("Window", (49, 49, 49)), ("WindowText", (225, 225, 225)), ("Base", (38, 38, 38)),
                      ("Text", (225, 225, 225)), ("Button", (60, 60, 60)), ("ButtonText", (225, 225, 225)),
                      ("Highlight", (74, 144, 217)), ("HighlightedText", (255, 255, 255))):
        pal.setColor(getattr(role, name), QtGui.QColor(*rgb))
    app.setPalette(pal)


def main(out):
    app = QtWidgets.QApplication([])
    dark(app)
    os.makedirs(out, exist_ok=True)
    w = panel.AngleRefPanel()
    w.resize(440, 800)
    w.show()

    def shot(name, tab=0):
        w.tabs.setCurrentIndex(tab)
        app.processEvents()
        assert w.grab().save(os.path.join(out, name + ".png")), name

    w.set_pose(model.PRESETS["Front"])
    shot("01-front")
    w.set_pose(model.PRESETS["3/4"])
    shot("02-three-quarter")
    w.set_pose(model.PRESETS["Profile"])
    shot("03-profile")

    w.set_pose((35, -10, 0))
    w.ball.uv = (-0.42, 0.3)
    w.core.setChecked(True)
    shot("04-lit-soft", 1)
    w.shade.setCurrentIndex(1)
    shot("05-lit-flat", 1)
    w.shade.setCurrentIndex(0)
    w.core.setChecked(False)

    w.interval.setCurrentIndex(1)
    w.toggle_drill()
    for seconds in (60, 60, 60):  # expire three turns without waiting
        w.deadline -= seconds
        w.tick()
    w.deadline -= 18
    w.tick()
    shot("06-drill", 3)
    w.toggle_drill()

    w.frame.setValue(0)
    w.make_turnaround()
    w.frame.setValue(8)
    shot("09-timeline", 4)
    w.frame.setValue(0)

    w.model_box.setCurrentIndex(1)
    w.set_pose((40, 0, 0))
    shot("07-planes-head", 2)
    w.model_box.setCurrentIndex(0)
    w.age.setCurrentIndex(2)
    shot("08-child", 2)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "shots")
