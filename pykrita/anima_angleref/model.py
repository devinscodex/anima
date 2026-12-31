"""Head mesh, proportions, camera, lighting and keyframes. Pure Python: no Qt, no Krita.

Coordinates: x right, y up, z toward the viewer. Angles in degrees.
yaw > 0 turns the face to the viewer's right, pitch > 0 lifts the chin (up-shot),
roll > 0 tips the head counterclockwise on screen.
"""
import json
import math
import os
import random

MODELS = ("loomis", "planes")
AGES = {"adult": 1.0, "teen": 0.85, "child": 0.68}
PRESETS = {
    "Front": (0, 0, 0),
    "3/4": (45, 0, 0),
    "Profile": (90, 0, 0),
    "Up-shot": (30, 30, 0),
    "Down-shot": (30, -30, 0),
}
CAMERA = 9.0  # eye distance in head radii; mild perspective
EXTENT = 3.5  # model units that must fit the shorter side of the view
CENTER_Y = -0.42
LIFT = 0.014  # guides sit this far off a ring edge, else the neighbouring face paints over half the line


class Mesh:
    def __init__(self, name):
        with open(os.path.join(os.path.dirname(__file__), "models", name + ".json")) as f:
            data = json.load(f)
        self.name = data["name"]
        self.all_edges = data.get("edges", False)
        self.guides = data["guides"]
        self.oval = data["oval"]
        self.ear = data["ear"]
        self.verts = []
        self.faces = []
        self.part = []  # part name of each face
        side = data.get("side")
        for part in data["parts"]:
            base = len(self.verts)
            if "verts" in part:
                self.verts += [tuple(v) for v in part["verts"]]
                faces = [[base + i for i in face] for face in part["faces"]]
            else:
                halves = part.get("half_rings") or [
                    _half_ring(r, part["segments"], side if part["name"] == "head" else None)
                    for r in part["rings"]
                ]
                faces = self._loft(halves)
            self.faces += faces
            self.part += [part["name"]] * len(faces)
        self._neck(data["neck"])
        # Faces of the face-front, where "front only" guides belong (not the back of the skull or under the jaw).
        self.frontal = [sum(self.verts[v][2] for v in f) > 0 and
                        _unit(_normal([self.verts[v] for v in f]))[2] > -0.1 for f in self.faces]
        self.edges = {}  # (a, b) -> faces sharing the edge
        for i, face in enumerate(self.faces):
            for a, b in zip(face, face[1:] + face[:1]):
                self.edges.setdefault((a, b) if a < b else (b, a), []).append(i)

    def _neck(self, neck):
        """A tapered tube whose top ring sits on the underside of the head, so the two
        surfaces meet instead of cutting through each other (which a painter's sort can't draw)."""
        head = [[self.verts[i] for i in f] for f, p in zip(self.faces, self.part) if p == "head"]
        top, bottom = (_half_ring([0.0] + neck[k] + [1.0], neck["segments"], None) for k in ("top", "bottom"))
        joint = [_underside(head, p[0], p[2]) for p in top]
        halves = [[(a[0] + (b[0] - a[0]) * t, y + (neck["bottom_y"] - y) * t, a[2] + (b[2] - a[2]) * t)
                   for a, b, y in zip(top, bottom, joint)]
                  for t in (k / neck["rings"] for k in range(neck["rings"] + 1))]
        faces = self._loft(halves, caps=(False, True))
        self.faces += faces
        self.part += ["neck"] * len(faces)

    def _loft(self, halves, caps=(True, True)):
        """Mirror each half ring, join neighbouring rings (top to bottom), cap both ends."""
        rings = []
        for half in halves:
            pts = [tuple(p) for p in half] + [(-p[0], p[1], p[2]) for p in half[-2:0:-1]]
            rings.append(list(range(len(self.verts), len(self.verts) + len(pts))))
            self.verts += pts
        faces = []
        for top, low in zip(rings, rings[1:]):
            for i in range(len(top)):
                j = (i + 1) % len(top)
                faces.append([top[i], low[i], low[j], top[j]])
        for wanted, ring, cap in zip(caps, (rings[0], rings[-1]), (rings[0], rings[-1][::-1])):
            if wanted and len({self.verts[i] for i in ring}) > 2:
                faces.append(cap)
        return faces


def _half_ring(ring, segments, side):
    y, half_width, front, back, square = ring
    mid, depth = (front + back) / 2, (front - back) / 2
    points = []
    for i in range(segments + 1):
        a = math.pi * i / segments
        s, c = math.sin(a), math.cos(a)
        x = half_width * s ** square if 0 < i < segments else 0.0
        if side is not None:
            x = min(x, side)
        points.append((x, y, mid + depth * math.copysign(abs(c) ** square, c)))
    return points


def _underside(polygons, x, z):
    """Height of the lowest surface above the point (x, z) on the floor."""
    heights = []
    for poly in polygons:
        a = poly[0]
        for b, c in zip(poly[1:], poly[2:]):
            det = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
            if abs(det) < 1e-12:
                continue
            u = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / det
            v = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / det
            if u >= -1e-9 and v >= -1e-9 and u + v <= 1 + 1e-9:
                heights.append(u * a[1] + v * b[1] + (1 - u - v) * c[1])
    return min(heights)


def deform(point, width=1.0, jaw=1.0, age="adult"):
    """Proportion sliders as one function of a base-model point."""
    x, y, z = point
    f = AGES[age]
    x *= width
    if y < -0.25:
        x *= 1 - (1 - f) * 0.3 * min(1.0, (-0.25 - y))
        y = -0.25 + (y + 0.25) * jaw
    if y < 0:
        y *= f
        if z > 0:
            z *= 1 - (1 - f) * 0.25 * min(1.0, -y)
    return (x, y, z)


def rotation(yaw, pitch, roll):
    """3x3 matrix Rz(roll) * Rx(pitch) * Ry(yaw)."""
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    cr, sr = math.cos(math.radians(roll)), math.sin(math.radians(roll))
    yawed = ((cy, 0, sy), (0, 1, 0), (-sy, 0, cy))
    pitched = [yawed[0],
               [cp * yawed[1][i] + sp * yawed[2][i] for i in range(3)],
               [-sp * yawed[1][i] + cp * yawed[2][i] for i in range(3)]]
    return ([cr * pitched[0][i] - sr * pitched[1][i] for i in range(3)],
            [sr * pitched[0][i] + cr * pitched[1][i] for i in range(3)],
            pitched[2])


def rotate(m, p):
    x, y, z = p
    return (m[0][0] * x + m[0][1] * y + m[0][2] * z,
            m[1][0] * x + m[1][1] * y + m[1][2] * z,
            m[2][0] * x + m[2][1] * y + m[2][2] * z)


def project(p):
    """Rotated point to view units: x right, y UP, centred on the view."""
    k = CAMERA / (CAMERA - p[2])
    return (p[0] * k, (p[1] - CENTER_Y) * k)


def light_direction(u, v):
    """Point (u right, v up) in the unit disc -> direction. The centre lights from the
    viewer, half radius from the side, the rim from behind."""
    r = min(1.0, math.hypot(u, v))
    a, phi = r * math.pi, math.atan2(v, u)
    return (math.sin(a) * math.cos(phi), math.sin(a) * math.sin(phi), math.cos(a))


def contour(values, points):
    """Where a per-corner scalar changes sign across a polygon: one segment or None."""
    cut = []
    n = len(values)
    for i in range(n):
        a, b = values[i], values[(i + 1) % n]
        if (a < 0) != (b < 0):
            t = a / (a - b)
            p, q = points[i], points[(i + 1) % n]
            cut.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return (cut[0], cut[1]) if len(cut) >= 2 else None


def clip(values, points):
    """The part of a polygon where the per-corner scalar is positive."""
    out = []
    for i, a in enumerate(values):
        j = (i + 1) % len(values)
        b, p, q = values[j], points[i], points[j]
        if a > 0:
            out.append(p)
        if (a > 0) != (b > 0):
            t = a / (a - b)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def _normal(points):
    nx = ny = nz = 0.0
    px, py, pz = points[-1]
    for x, y, z in points:
        nx += (py - y) * (pz + z)
        ny += (pz - z) * (px + x)
        nz += (px - x) * (py + y)
        px, py, pz = x, y, z
    return (nx, ny, nz)


def _unit(v):
    d = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) or 1.0
    return (v[0] / d, v[1] / d, v[2] / d)


def scene(mesh, pose, width=1.0, jaw=1.0, age="adult", light=(0.0, 0.0, 1.0),
          guides=(), core_shadow=False):
    """Everything needed to paint one view.

    Returns (faces, overlays). faces are far-to-near (painter's algorithm), each
    (polygon, lit_part_polygon, soft_light 0..1, lines) with lines = [(kind, p, q)],
    kind "outline" | "edge" | "guide" | "shadow". overlays are (kind, polyline)
    drawn last (ear and side oval, hidden when they face away).
    """
    m = rotation(*pose)
    world = [rotate(m, deform(v, width, jaw, age)) for v in mesh.verts]
    screen = [project(p) for p in world]

    front = []
    vertex_normal = [(0.0, 0.0, 0.0)] * len(world)
    for face in mesh.faces:
        pts = [screen[i] for i in face]
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
        front.append(area > 1e-9)
        n = _normal([world[i] for i in face])
        for i in face:
            v = vertex_normal[i]
            vertex_normal[i] = (v[0] + n[0], v[1] + n[1], v[2] + n[2])
    ndotl = [sum(a * b for a, b in zip(_unit(n), light)) for n in vertex_normal]

    edge_lines = {}
    for (a, b), shared in mesh.edges.items():
        seen = [f for f in shared if front[f]]
        if not seen:
            continue
        if len(seen) < len(shared):
            kind = "outline"
        elif mesh.all_edges or mesh.part[shared[0]] == "nose":
            kind = "edge"
        else:
            continue
        # Attach to the nearest face sharing the edge so it is painted after both.
        nearest = max(seen, key=lambda f: sum(world[i][2] for i in mesh.faces[f]) / len(mesh.faces[f]))
        edge_lines.setdefault(nearest, []).append((kind, screen[a], screen[b]))

    drawn = []
    for i, face in enumerate(mesh.faces):
        if not front[i]:
            continue
        pts = [screen[v] for v in face]
        lines = []
        if mesh.part[i] == "head":
            base = [mesh.verts[v] for v in face]
            for name in guides:
                g = mesh.guides.get(name)
                if g is None or (g.get("front") and not mesh.frontal[i]):
                    continue
                seg = contour([p[g["axis"]] - g["at"] + LIFT for p in base], pts)
                if seg:
                    lines.append(("guide", seg[0], seg[1]))
            if core_shadow:
                seg = contour([ndotl[v] for v in face], pts)
                if seg:
                    lines.append(("shadow", seg[0], seg[1]))
        lines += edge_lines.get(i, [])
        soft = sum(max(0.0, ndotl[v]) for v in face) / len(face)
        lit = clip([ndotl[v] for v in face], pts)
        zs = [world[v][2] for v in face]
        # The neck meets the head's underside; its nearest corner decides, so seen from behind it stays in front.
        depth = max(zs) if mesh.part[i] == "neck" else sum(zs) / len(zs)
        drawn.append((depth, pts, lit, soft, lines))
    drawn.sort(key=lambda d: d[0])

    overlays = []
    for side in (1, -1):
        def place(p):
            return project(rotate(m, deform((p[0] * side, p[1], p[2]), width, jaw, age)))

        if "ear" in guides and rotate(m, (0.97 * side, 0, 0.25))[2] > -0.2:
            overlays.append(("ear", [place(p) for p in mesh.ear]))
        if "oval" in guides and rotate(m, (side, 0, 0))[2] > 0.05:
            x, r = mesh.oval["x"], mesh.oval["radius"]
            overlays.append(("oval", [place((x, r * math.sin(a), r * math.cos(a)))
                                      for a in (math.tau * k / 32 for k in range(33))]))
            overlays.append(("oval", [place((x, -r, 0)), place((x, r, 0))]))
    return [d[1:] for d in drawn], overlays


def snap(angle, step=15):
    return int(round(angle / step)) * step


def random_pose(rng=random):
    return (rng.randint(-135, 135), rng.randint(-35, 35), rng.randint(-20, 20))


def pose_at(keys, frame):
    """keys {frame: (yaw, pitch, roll)} -> pose at frame, linear between keys, held outside."""
    times = sorted(keys)
    if frame <= times[0]:
        return tuple(keys[times[0]])
    for a, b in zip(times, times[1:]):
        if frame <= b:
            t = (frame - a) / (b - a)
            return tuple(p + (q - p) * t for p, q in zip(keys[a], keys[b]))
    return tuple(keys[times[-1]])


def turnaround(start=0, quarter=12):
    """Front, profile, back: the character-sheet turn."""
    return {start: (0, 0, 0), start + quarter: (90, 0, 0), start + 2 * quarter: (180, 0, 0)}


def bake_times(keys, step=2):
    """Frame numbers to render, first key to last, evenly spaced. The spacing is `step`,
    reduced when needed so that every key lands on a rendered frame."""
    times = sorted(keys)
    step = math.gcd(step, *(t - times[0] for t in times))
    return list(range(times[0], times[-1] + 1, step))
