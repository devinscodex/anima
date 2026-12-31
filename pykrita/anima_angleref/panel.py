"""The Angle Reference panel widget. Needs Qt only; Krita actions go through `host`."""
import math
import time

from . import model, render
from .qt import QtCore, QtGui, QtWidgets, mouse_pos

Qt = QtCore.Qt
NOFOCUS = Qt.FocusPolicy.NoFocus
GUIDES = ("center", "brow", "eye", "nose", "mouth", "hair", "ear", "oval")
INTERVALS = (("30 s", 30), ("60 s", 60), ("2 min", 120), ("5 min", 300))


def theme(widget):
    pal = widget.palette()
    role = QtGui.QPalette.ColorRole
    return pal.color(role.Window), pal.color(role.WindowText), pal.color(role.Highlight)


class HeadView(QtWidgets.QWidget):
    dragged = QtCore.pyqtSignal(float, float)
    released = QtCore.pyqtSignal()

    def __init__(self, panel):
        super().__init__()
        self.panel = panel
        self.setFocusPolicy(NOFOCUS)
        self.setMinimumSize(200, 200)
        self.setSizePolicy(QtWidgets.QSizePolicy.Policy.Expanding, QtWidgets.QSizePolicy.Policy.Expanding)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self._last = None

    def paintEvent(self, _event):
        painter = QtGui.QPainter(self)
        bg, fg, accent = theme(self)
        painter.fillRect(self.rect(), bg)
        render.paint(painter, self.width(), self.height(), self.panel.scene(), bg, fg, accent,
                     self.panel.shading())
        painter.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._last = mouse_pos(event)

    def mouseMoveEvent(self, event):
        if self._last is not None:
            pos = mouse_pos(event)
            self.dragged.emit(pos.x() - self._last.x(), pos.y() - self._last.y())
            self._last = pos

    def mouseReleaseEvent(self, _event):
        self._last = None
        self.released.emit()


class LightBall(QtWidgets.QWidget):
    """Drag the dot: centre = light from the viewer, dashed ring = from the side, rim = from behind."""
    changed = QtCore.pyqtSignal()

    def __init__(self):
        super().__init__()
        self.uv = (-0.22, 0.25)
        self.setFocusPolicy(NOFOCUS)
        self.setFixedSize(96, 96)

    def direction(self):
        return model.light_direction(*self.uv)

    def paintEvent(self, _event):
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        bg, fg, accent = theme(self)
        r = min(self.width(), self.height()) / 2 - 6
        c = QtCore.QPointF(self.width() / 2, self.height() / 2)
        painter.setPen(QtGui.QPen(fg, 1))
        painter.setBrush(render.mix(bg, fg, 0.15))
        painter.drawEllipse(c, r, r)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QtGui.QPen(render.mix(bg, fg, 0.5), 1, Qt.PenStyle.DashLine))
        painter.drawEllipse(c, r / 2, r / 2)
        dot = QtCore.QPointF(c.x() + self.uv[0] * r, c.y() - self.uv[1] * r)
        painter.setPen(QtGui.QPen(fg, 1.5))
        painter.setBrush(accent)
        painter.drawEllipse(dot, 6, 6)
        painter.end()

    def mousePressEvent(self, event):
        self._move(event)

    def mouseMoveEvent(self, event):
        self._move(event)

    def _move(self, event):
        r = min(self.width(), self.height()) / 2 - 6
        pos = mouse_pos(event)
        u, v = (pos.x() - self.width() / 2) / r, (self.height() / 2 - pos.y()) / r
        d = math.hypot(u, v)
        if d > 1:
            u, v = u / d, v / d
        self.uv = (u, v)
        self.update()
        self.changed.emit()


class Spin(QtWidgets.QSpinBox):
    """Takes focus only when clicked to type; Enter gives it back to whoever had it."""

    def __init__(self, low, high, suffix=""):
        super().__init__()
        self.setRange(low, high)
        self.setSuffix(suffix)
        self.setKeyboardTracking(False)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self._back = None
        QtWidgets.QApplication.instance().focusChanged.connect(self._remember)
        self.lineEdit().returnPressed.connect(self._give_back)

    def _remember(self, old, new):
        if new is self and old is not None and old is not self:
            self._back = old

    def _give_back(self):
        self.clearFocus()
        if self._back is not None:
            try:
                self._back.setFocus()
            except RuntimeError:  # that widget is gone (document closed)
                self._back = None


def button(text, slot, tip=""):
    b = QtWidgets.QPushButton(text)
    b.setFocusPolicy(NOFOCUS)
    b.setToolTip(tip)
    b.setAutoDefault(False)
    b.clicked.connect(lambda _checked=False: slot())
    return b


def check(text, on=False):
    c = QtWidgets.QCheckBox(text)
    c.setFocusPolicy(NOFOCUS)
    c.setChecked(on)
    return c


def combo(items):
    c = QtWidgets.QComboBox()
    c.setFocusPolicy(NOFOCUS)
    for text, data in items:
        c.addItem(text, data)
    return c


def slider(low, high, value=0):
    s = QtWidgets.QSlider(Qt.Orientation.Horizontal)
    s.setFocusPolicy(NOFOCUS)
    s.setRange(low, high)
    s.setValue(value)
    return s


def row(*widgets):
    box = QtWidgets.QHBoxLayout()
    for w in widgets:
        box.addWidget(w)
    return box


class AngleRefPanel(QtWidgets.QWidget):
    def __init__(self, host=None, parent=None):
        super().__init__(parent)
        self.host = host
        self.meshes = {}
        self.keys = {}
        self.drag_pose = None
        self.deadline = None
        self.setFocusPolicy(NOFOCUS)

        self.view = HeadView(self)
        self.view.dragged.connect(self._drag)
        self.view.released.connect(self._drag_end)
        self.status = QtWidgets.QLabel()
        self.status.setWordWrap(True)
        self.status.hide()
        self.tabs = QtWidgets.QTabWidget()
        self.tabs.tabBar().setFocusPolicy(NOFOCUS)
        self.tabs.setSizePolicy(QtWidgets.QSizePolicy.Policy.Preferred, QtWidgets.QSizePolicy.Policy.Maximum)

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(self.view, 1)
        layout.addWidget(self.status)
        layout.addWidget(self.tabs)

        self._pose_tab()
        self._light_tab()
        self._head_tab()
        self._drill_tab()
        self._timeline_tab()

    def _tab(self, title):
        page = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(page)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(3)
        self.tabs.addTab(page, title)
        return layout

    def _pose_tab(self):
        tab = self._tab("Pose")
        self.sliders, self.spins = [], []
        grid = QtWidgets.QGridLayout()
        for i, (name, limit) in enumerate((("Yaw", 180), ("Pitch", 90), ("Roll", 180))):
            s, n = slider(-limit, limit), Spin(-limit, limit, "°")
            s.valueChanged.connect(lambda v, i=i: self._slid(i, v))
            n.valueChanged.connect(lambda v, i=i: self._typed(i, v))
            self.sliders.append(s)
            self.spins.append(n)
            grid.addWidget(QtWidgets.QLabel(name), i, 0)
            grid.addWidget(s, i, 1)
            grid.addWidget(n, i, 2)
        tab.addLayout(grid)
        self.snapping = check("Snap drag and sliders to 15°")
        tab.addWidget(self.snapping)
        presets = QtWidgets.QGridLayout()
        names = list(model.PRESETS) + ["Random"]
        for i, name in enumerate(names):
            slot = self.randomize if name == "Random" else (lambda n=name: self.set_pose(model.PRESETS[n]))
            presets.addWidget(button(name, slot), i // 3, i % 3)
        tab.addLayout(presets)
        tab.addLayout(row(
            button("Pin to canvas", lambda: self._host("pin", self.pin_image),
                   "Locked, faded layer under your drawing. Re-pin replaces it."),
            button("Unpin", lambda: self._host("unpin"))))
        tab.addLayout(row(
            button("Export without ref…", lambda: self._host("export_clean"),
                   "Krita's own File > Export includes the pinned layer. This hides it first."),
            button("Copy view", self.copy_view, "Then Edit > Paste as Reference: never exported.")))

    def _light_tab(self):
        tab = self._tab("Light")
        self.ball = LightBall()
        self.ball.changed.connect(self.view.update)
        self.shade = combo((("Soft", "soft"), ("Flat", "flat"), ("Off", "off")))
        self.shade.currentIndexChanged.connect(lambda _i: self.view.update())
        self.core = check("Core-shadow line")
        self.core.toggled.connect(lambda _on: self.view.update())
        side = QtWidgets.QVBoxLayout()
        side.addLayout(row(QtWidgets.QLabel("Shading"), self.shade))
        side.addWidget(self.core)
        side.addStretch()
        box = QtWidgets.QHBoxLayout()
        box.addWidget(self.ball)
        box.addLayout(side)
        tab.addLayout(box)

    def _head_tab(self):
        tab = self._tab("Head")
        self.model_box = combo((("Loomis head", "loomis"), ("Planes head", "planes")))
        self.age = combo((("Adult", "adult"), ("Teen", "teen"), ("Child", "child")))
        for box in (self.model_box, self.age):
            box.currentIndexChanged.connect(lambda _i: self.view.update())
        self.width_slider = slider(80, 120, 100)
        self.jaw_slider = slider(75, 130, 100)
        for s in (self.width_slider, self.jaw_slider):
            s.valueChanged.connect(lambda _v: self.view.update())
        tab.addLayout(row(self.model_box, self.age))
        grid = QtWidgets.QGridLayout()
        for i, (name, s) in enumerate((("Narrow – wide", self.width_slider),
                                       ("Jaw short – long", self.jaw_slider))):
            grid.addWidget(QtWidgets.QLabel(name), i, 0)
            grid.addWidget(s, i, 1)
        tab.addLayout(grid)
        guides = QtWidgets.QGridLayout()
        labels = {"hair": "Hairline", "ear": "Ears", "oval": "Side oval"}
        self.guides = {}
        for i, name in enumerate(GUIDES):
            c = check(labels.get(name, name.capitalize()), True)
            c.toggled.connect(lambda _on: self.view.update())
            self.guides[name] = c
            guides.addWidget(c, i // 4, i % 4)
        tab.addLayout(guides)

    def _drill_tab(self):
        tab = self._tab("Drill")
        self.interval = combo(INTERVALS)
        self.interval.setCurrentIndex(1)
        self.drill_button = button("Start", self.toggle_drill)
        self.countdown = QtWidgets.QLabel("–:––")
        font = self.countdown.font()
        font.setPointSize(font.pointSize() + 10)
        self.countdown.setFont(font)
        tab.addLayout(row(self.interval, self.drill_button, self.countdown))
        self.log = QtWidgets.QListWidget()
        self.log.setFocusPolicy(NOFOCUS)
        self.log.setFixedHeight(96)
        tab.addWidget(QtWidgets.QLabel("Angles drawn this session"))
        tab.addWidget(self.log)
        tab.addWidget(button("Copy log", lambda: QtWidgets.QApplication.clipboard().setText(
            "\n".join(self.log.item(i).text() for i in range(self.log.count())))))
        self.timer = QtCore.QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.tick)

    def _timeline_tab(self):
        tab = self._tab("Timeline")
        self.frame = Spin(0, 9999)
        self.frame.valueChanged.connect(lambda _v: self.preview_frame())
        self.step = Spin(1, 24)
        self.step.setValue(2)
        tab.addLayout(row(QtWidgets.QLabel("Frame"), self.frame, button("Set key", self.set_key),
                          button("Delete key", self.delete_key)))
        self.key_list = QtWidgets.QListWidget()
        self.key_list.setFocusPolicy(NOFOCUS)
        self.key_list.setFixedHeight(72)
        self.key_list.itemClicked.connect(
            lambda item: self.frame.setValue(item.data(Qt.ItemDataRole.UserRole)))
        tab.addWidget(self.key_list)
        tab.addLayout(row(button("Turnaround keys", self.make_turnaround,
                                 "Front, profile, back over 24 frames from this frame."),
                          button("Use timeline frame", self.sync_frame)))
        tab.addLayout(row(QtWidgets.QLabel("Every"), self.step, QtWidgets.QLabel("frames"),
                          button("Bake to timeline", self.bake,
                                 "Draws the keyed turn into a new animated layer.")))

    # --- pose ---------------------------------------------------------------

    def pose(self):
        return tuple(s.value() for s in self.spins)

    def set_pose(self, pose):
        for spin, s, value in zip(self.spins, self.sliders, pose):
            value = round(value)
            for w in (spin, s):
                w.blockSignals(True)
                w.setValue(value)
                w.blockSignals(False)
        self.view.update()

    def _slid(self, i, value):
        pose = list(self.pose())
        pose[i] = model.snap(value) if self.snapping.isChecked() else value
        self.set_pose(pose)

    def _typed(self, i, value):
        pose = list(self.pose())
        pose[i] = value  # typed numbers are exact, never snapped
        self.set_pose(pose)

    def _drag(self, dx, dy):
        yaw, pitch, roll = self.drag_pose or self.pose()
        yaw = (yaw + dx * 0.6 + 180) % 360 - 180
        pitch = max(-90, min(90, pitch + dy * 0.6))
        self.drag_pose = (yaw, pitch, roll)
        if self.snapping.isChecked():
            self.set_pose((model.snap(yaw), model.snap(pitch), roll))
        else:
            self.set_pose(self.drag_pose)

    def _drag_end(self):
        self.drag_pose = None

    def randomize(self):
        self.set_pose(model.random_pose())

    # --- drawing ------------------------------------------------------------

    def mesh(self):
        name = self.model_box.currentData()
        if name not in self.meshes:
            self.meshes[name] = model.Mesh(name)
        return self.meshes[name]

    def shading(self):
        return self.shade.currentData()

    def scene(self, pose=None):
        return model.scene(
            self.mesh(), pose or self.pose(),
            width=self.width_slider.value() / 100, jaw=self.jaw_slider.value() / 100,
            age=self.age.currentData(), light=self.ball.direction(),
            guides=[n for n, c in self.guides.items() if c.isChecked()],
            core_shadow=self.core.isChecked())

    def pin_image(self, width, height, pose=None):
        return render.image(width, height, self.scene(pose), self.shading())

    def copy_view(self):
        side = 1200
        QtWidgets.QApplication.clipboard().setImage(self.pin_image(side, side))
        self.say("Copied. In Krita: Edit > Paste as Reference, then lower its opacity.")

    def say(self, text):
        self.status.setText(text)
        self.status.setVisible(bool(text))

    def _host(self, action, *args):
        if self.host is None:
            self.say("Only works inside Krita.")
            return
        try:
            self.say(getattr(self.host, action)(*args))
        except Exception as e:  # Krita API failures must be seen, not lost in its log
            self.say("%s failed: %s" % (action, e))
            raise

    # --- drill --------------------------------------------------------------

    def toggle_drill(self):
        if self.deadline is None:
            self.drill_button.setText("Stop")
            self._next_angle()
            self.timer.start()
        else:
            drawn = self.interval.currentData() - max(0, self.deadline - time.monotonic())
            self._record(drawn)
            self.deadline = None
            self.timer.stop()
            self.drill_button.setText("Start")
            self.countdown.setText("–:––")

    def _next_angle(self):
        self.randomize()
        self.deadline = time.monotonic() + self.interval.currentData()
        self.tick()

    def tick(self):
        if self.deadline is None:
            return
        left = self.deadline - time.monotonic()
        if left <= 0:
            self._record(self.interval.currentData())
            self._next_angle()
            return
        seconds = math.ceil(left)
        self.countdown.setText("%d:%02d" % divmod(seconds, 60))

    def _record(self, seconds):
        yaw, pitch, roll = self.pose()
        self.log.insertItem(0, "%d. %s  yaw %d  pitch %d  roll %d  (%d s)" % (
            self.log.count() + 1, time.strftime("%H:%M"), yaw, pitch, roll, round(seconds)))

    # --- keyframes ------------------------------------------------------------

    def _show_keys(self):
        self.key_list.clear()
        for t in sorted(self.keys):
            item = QtWidgets.QListWidgetItem("frame %d: yaw %d  pitch %d  roll %d" % ((t,) + self.keys[t]))
            item.setData(Qt.ItemDataRole.UserRole, t)
            self.key_list.addItem(item)

    def set_key(self):
        self.keys[self.frame.value()] = self.pose()
        self._show_keys()

    def delete_key(self):
        self.keys.pop(self.frame.value(), None)
        self._show_keys()

    def make_turnaround(self):
        self.say("")
        self.keys = model.turnaround(self.frame.value())
        self._show_keys()
        self.preview_frame()

    def preview_frame(self):
        if self.keys:
            self.set_pose(model.pose_at(self.keys, self.frame.value()))

    def sync_frame(self):
        if self.host is None:
            self.say("Only works inside Krita.")
        else:
            self.say("")
            self.frame.setValue(self.host.current_time())

    def bake(self):
        if len(self.keys) < 2:
            self.say("Set at least two keys first.")
            return
        frames = [(t, model.pose_at(self.keys, t)) for t in model.bake_times(self.keys, self.step.value())]
        self._host("bake", frames, self.pin_image)
