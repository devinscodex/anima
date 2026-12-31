"""Krita side: the docker, and the document operations behind the panel's buttons."""
import os
import tempfile

from krita import DockWidget, Krita

from .panel import AngleRefPanel
from .qt import QtCore, QtWidgets

PIN = "Angle reference (pinned)"
TURN = "Angle reference (turn)"
OPACITY = 90  # of 255


class KritaHost:
    def _document(self):
        doc = Krita.instance().activeDocument()
        if doc is None:
            raise RuntimeError("open a drawing first")
        return doc

    def current_time(self):
        return self._document().currentTime()

    @staticmethod
    def _ref_nodes(doc):
        return [n for n in doc.rootNode().childNodes() if n.name() in (PIN, TURN)]

    @staticmethod
    def _is_paper(doc, node):
        """An opaque bottom layer (Krita's default white Background) would hide anything below it."""
        if node.type() != "paintlayer" or not node.visible() or node.opacity() < 255:
            return False
        corners = ((0, 0), (doc.width() - 1, 0), (0, doc.height() - 1), (doc.width() - 1, doc.height() - 1))
        size = None
        for x, y in corners:
            data = bytes(node.pixelData(x, y, 1, 1))
            size = size or {"U8": 1, "U16": 2, "F16": 2, "F32": 4}[node.colorDepth()]
            alpha = data[-size:]
            if not any(alpha):
                return False
        return True

    def _place_under_drawing(self, doc, node):
        root = doc.rootNode()
        children = [n for n in root.childNodes() if n != node]
        below = children[0] if children and self._is_paper(doc, children[0]) else None
        ordered = children[:1] + [node] + children[1:] if below else [node] + children
        root.setChildNodes(ordered)

    def pin(self, make_image):
        doc = self._document()
        active = doc.activeNode()
        width, height = doc.width(), doc.height()
        image = make_image(width, height)
        bits = image.constBits()
        bits.setsize(image.sizeInBytes())
        for old in self._ref_nodes(doc):
            if old.name() == PIN:
                old.setLocked(False)
                old.remove()
        node = doc.createNode(PIN, "paintlayer")
        self._place_under_drawing(doc, node)
        space = (node.colorModel(), node.colorDepth(), node.colorProfile())
        convert = space[:2] != ("RGBA", "U8")
        if convert:
            node.setColorSpace("RGBA", "U8", "sRGB-elle-V2-srgbtrc.icc")
        node.setPixelData(QtCore.QByteArray(bytes(bits)), 0, 0, width, height)
        if convert:
            node.setColorSpace(*space)
        node.setOpacity(OPACITY)
        node.setLocked(True)
        if active is not None and active.name() != PIN:
            doc.setActiveNode(active)
        doc.refreshProjection()
        return "Pinned. Draw on a layer above it. File > Export would include it: use Export without ref."

    def unpin(self):
        doc = self._document()
        nodes = self._ref_nodes(doc)
        for node in nodes:
            node.setLocked(False)
            node.remove()
        doc.refreshProjection()
        return "Removed %d reference layer(s)." % len(nodes)

    def export_clean(self, path=None):
        doc = self._document()
        if path is None:
            start = os.path.splitext(doc.fileName() or os.path.expanduser("~/drawing"))[0] + ".png"
            path = QtWidgets.QFileDialog.getSaveFileName(None, "Export without reference", start,
                                                         "Images (*.png *.jpg)")[0]
        if not path:
            return ""
        from krita import InfoObject

        hidden = [n for n in self._ref_nodes(doc) if n.visible()]
        was_batch = doc.batchmode()
        try:
            for node in hidden:
                node.setVisible(False)
            doc.refreshProjection()
            doc.waitForDone()
            doc.setBatchmode(True)  # no options dialog
            ok = doc.exportImage(path, InfoObject())
            doc.waitForDone()
        finally:
            doc.setBatchmode(was_batch)
            for node in hidden:
                node.setVisible(True)
            doc.refreshProjection()
        if not ok:
            raise RuntimeError("Krita could not write " + path)
        return "Exported without the reference: " + path

    def bake(self, frames, make_image):
        """Krita's Python API cannot keyframe a panel's values, so the turn is drawn into
        an animated paint layer with Document.importAnimation."""
        doc = self._document()
        active = doc.activeNode()
        before = [n.uniqueId() for n in doc.rootNode().childNodes()]
        old = [n for n in self._ref_nodes(doc) if n.name() == TURN]
        now = doc.currentTime()
        with tempfile.TemporaryDirectory(prefix="angleref-") as folder:
            times = [t for t, _pose in frames]
            paths = []
            for t, pose in frames:
                path = os.path.join(folder, "%05d.png" % t)
                make_image(doc.width(), doc.height(), pose).save(path)
                paths.append(path)
            was_batch = doc.batchmode()
            doc.setBatchmode(True)
            try:
                # importAnimation takes one fixed step; model.bake_times spaces frames evenly.
                if not doc.importAnimation(paths, times[0], times[1] - times[0]):
                    raise RuntimeError("Krita refused the animation frames")
                doc.waitForDone()
            finally:
                doc.setBatchmode(was_batch)
        new = [n for n in doc.rootNode().childNodes() if n.uniqueId() not in before]
        if not new:
            raise RuntimeError("Krita added no layer")
        for node in old:
            node.setLocked(False)
            node.remove()
        node = new[-1]
        node.setName(TURN)
        self._place_under_drawing(doc, node)
        node.setOpacity(OPACITY)
        node.setLocked(True)
        node.setPinnedToTimeline(True)
        if active is not None:
            doc.setActiveNode(active)
        doc.setCurrentTime(now)
        doc.refreshProjection()
        return "Baked %d frames (%d–%d) into '%s'." % (len(frames), times[0], times[-1], TURN)


class AngleRefDocker(DockWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Angle Reference")
        self.setWidget(AngleRefPanel(KritaHost()))

    def canvasChanged(self, canvas):
        pass
