#!/usr/bin/env python3
"""Checks for the head math. No Qt, no Krita: python3 -B tests/test_model.py"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pykrita"))

from anima_angleref import model  # noqa: E402


def extent(mesh, pose, part):
    m = model.rotation(*pose)
    ids = {v for f, p in zip(mesh.faces, mesh.part) if p == part for v in f}
    pts = [model.rotate(m, mesh.verts[v]) for v in ids]
    return [(min(p[i] for p in pts), max(p[i] for p in pts)) for i in range(3)]


class ModelTest(unittest.TestCase):
    def test_head_surfaces_are_closed_and_face_outward(self):
        for name in model.MODELS:
            mesh = model.Mesh(name)
            volume = 0.0
            seen = set()
            for face, part in zip(mesh.faces, mesh.part):
                if part != "head":
                    continue
                pts = [mesh.verts[i] for i in face]
                for b, c in zip(pts[1:], pts[2:]):
                    a = pts[0]
                    volume += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
                               + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6
                for a, b in zip(face, face[1:] + face[:1]):
                    edge = (mesh.verts[a], mesh.verts[b])
                    if edge[0] == edge[1]:
                        continue
                    self.assertNotIn(edge, seen, name + ": two faces wound the same way")
                    seen.add(edge)
            self.assertGreater(volume, 2.0, name)
            self.assertEqual({(b, a) for a, b in seen}, seen, name + ": open surface")

    def test_rotation_directions(self):
        nose = (0, 0, 1)
        self.assertGreater(model.rotate(model.rotation(90, 0, 0), nose)[0], 0.99)  # yaw: face turns right
        self.assertGreater(model.rotate(model.rotation(0, 30, 0), nose)[1], 0.49)  # pitch: chin up
        self.assertLess(model.rotate(model.rotation(0, 0, 90), (0, 1, 0))[0], -0.99)  # roll: ccw

    def test_profile_shows_depth_as_width(self):
        mesh = model.Mesh("loomis")
        front, side = extent(mesh, (0, 0, 0), "nose"), extent(mesh, (90, 0, 0), "nose")
        self.assertAlmostEqual(front[0][1] - front[0][0], side[2][1] - side[2][0])
        self.assertGreater(side[0][1], 1.1)

    def test_proportions_move_only_what_they_should(self):
        chin, crown = (0.2, -1.333, 0.86), (0.0, 1.0, 0.0)
        self.assertLess(model.deform(chin, jaw=1.3)[1], chin[1])
        for age in ("teen", "child"):
            self.assertGreater(model.deform(chin, age=age)[1], chin[1])
            self.assertEqual(model.deform(crown, jaw=1.3, age=age), crown)
        self.assertGreater(model.deform((1, 0, 0), width=1.2)[0], 1)

    def test_front_view_is_symmetric_and_sorted_back_to_front(self):
        mesh = model.Mesh("loomis")
        faces, overlays = model.scene(mesh, (0, 0, 0), guides=("center", "eye", "ear", "oval"))
        xs = [p[0] for f in faces for p in f[0]]
        self.assertAlmostEqual(min(xs), -max(xs), places=6)
        guides = [(a, b) for f in faces for kind, a, b in f[3] if kind == "guide"]
        self.assertTrue(any(abs(a[0]) < 0.02 and abs(b[0]) < 0.02 for a, b in guides), "center line")
        self.assertEqual(sorted(k for k, _ in overlays), ["ear", "ear"], "side ovals are edge-on in front view")

    def test_back_view_hides_face_guides(self):
        mesh = model.Mesh("loomis")
        faces, _ = model.scene(mesh, (180, 0, 0), guides=("eye", "mouth", "nose"))
        self.assertFalse([1 for f in faces for line in f[3] if line[0] == "guide"])

    def test_light_side_and_core_shadow(self):
        mesh = model.Mesh("loomis")
        faces, _ = model.scene(mesh, (0, 0, 0), light=model.light_direction(0.5, 0), core_shadow=True)
        xs = [p[0] for f in faces for kind, *seg in f[3] if kind == "shadow" for p in seg]
        self.assertTrue(xs and max(map(abs, xs)) < 0.25, "side light: terminator down the middle")
        right = [f[2] for f in faces if min(p[0] for p in f[0]) > 0.5]
        left = [f[2] for f in faces if max(p[0] for p in f[0]) < -0.5]
        self.assertGreater(sum(right) / len(right), sum(left) / len(left) + 0.4)

    def test_clip_and_contour(self):
        square = [(0, 0), (2, 0), (2, 2), (0, 2)]
        values = [-1, 1, 1, -1]
        self.assertEqual(model.contour(values, square), ((1, 0), (1, 2)))
        self.assertEqual(model.clip(values, square), [(1, 0), (2, 0), (2, 2), (1, 2)])
        self.assertIsNone(model.contour([1, 1, 1, 1], square))

    def test_turnaround_keys_and_frames(self):
        keys = model.turnaround(10, 12)
        self.assertEqual(model.pose_at(keys, 0), (0, 0, 0))
        self.assertEqual(model.pose_at(keys, 16), (45, 0, 0))
        self.assertEqual(model.pose_at(keys, 99), (180, 0, 0))
        self.assertEqual(model.bake_times(keys, 2), list(range(10, 35, 2)))
        odd = {0: (0, 0, 0), 9: (90, 0, 0), 21: (180, 0, 0)}
        times = model.bake_times(odd, 6)
        self.assertTrue(set(odd) <= set(times))
        self.assertEqual(len({b - a for a, b in zip(times, times[1:])}), 1)

    def test_snap(self):
        self.assertEqual([model.snap(a) for a in (7, 8, -8, 179)], [0, 15, -15, 180])


if __name__ == "__main__":
    unittest.main()
