"""PyQt5 (Krita 5) or PyQt6 (Krita 6). Only scoped enums are used, so one code path serves both."""
import sys

try:
    if "PyQt6" in sys.modules:
        raise ImportError
    from PyQt5 import QtCore, QtGui, QtWidgets
except ImportError:
    from PyQt6 import QtCore, QtGui, QtWidgets


def mouse_pos(event):
    return event.position() if hasattr(event, "position") else event.localPos()
