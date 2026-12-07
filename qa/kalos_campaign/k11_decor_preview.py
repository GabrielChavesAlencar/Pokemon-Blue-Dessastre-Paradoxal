"""Validate a detached ornamental layer against the sealed K11 chamber."""
from copy import deepcopy
from hashlib import sha256
import json
import re
import unittest
import xml.etree.ElementTree as ET

from k11_sealed_roundtrip import DESIGN, OBSERVATION, WIDTH, HEIGHT, compile_sealed, loads, table

ART = DESIGN.with_name("k11_original_silhouette.svg")
NS = "{http://www.w3.org/2000/svg}"
ROOT_ATTRS = {"width": "96", "height": "32", "viewBox": "0 0 96 32", "shape-rendering": "crispEdges"}
PLACEMENT = (7, 2)  # local draft coordinates, never a map identifier
IDS = ("left-plate", "right-plate", "center-plate", "left-inlay", "right-inlay", "center-inlay",
       "pedestal", "edge", "plinth")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def shape_pixels(points):
    pixels = set()
    for y in range(32):
        for x in range(96):
            px, py = x + .5, y + .5
            inside = False
            for (xa, ya), (xb, yb) in zip(points, points[1:] + points[:1]):
                if (ya > py) != (yb > py) and px < xa + (py - ya) * (xb - xa) / (yb - ya):
                    inside = not inside
            if inside:
                pixels.add((x, y))
    return pixels


def decode(raw):
    need(len(raw) < 4096 and b"<!" not in raw and b"<?" not in raw, "only a small static SVG is accepted")
    root = ET.fromstring(raw)
    need(root.tag == NS + "svg" and root.attrib == ROOT_ATTRS, "overlay canvas or attributes changed")
    nodes = list(root)
    need(len(nodes) == len(IDS) + 1 and nodes[0].tag == NS + "title" and
         not len(nodes[0]) and not nodes[0].attrib and str(nodes[0].text).strip(), "title or shape count changed")
    need(tuple(node.get("id") for node in nodes[1:]) == IDS, "expected distinct original plates and pedestal")
    layers = {}
    for node in nodes[1:]:
        need(not len(node) and not (node.text or "").strip(), "nested elements or payload disallowed")
        ident = node.get("id")
        need(re.fullmatch(r"#[0-9a-f]{6}", node.get("fill", "")), "paint must be a literal color")
        if node.tag == NS + "polygon":
            need(set(node.attrib) == {"id", "points", "fill"}, "dynamic or external polygon attribute")
            raw_points = node.get("points", "")
            need(re.fullmatch(r"[0-9]{1,2},[0-9]{1,2}(?: [0-9]{1,2},[0-9]{1,2}){2,7}", raw_points),
                 "invalid polygon coordinates")
            points = [tuple(map(int, pair.split(","))) for pair in raw_points.split()]
            need(len(points) == len(set(points)), "duplicate vertices")
        else:
            keys = ("x", "y", "width", "height")
            need(node.tag == NS + "rect" and set(node.attrib) == {"id", "fill", *keys} and
                 all(re.fullmatch(r"[0-9]{1,2}", node.get(key, "")) for key in keys),
                 "only filled polygons and rectangles are allowed")
            x, y, w, h = (int(node.get(key)) for key in keys)
            need(w > 0 and h > 0, "rectangle must have area")
            points = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        need(all(0 <= x <= 96 and 0 <= y <= 32 for x, y in points), "shape crosses the overlay crop")
        pixels = shape_pixels(points)
        need(pixels and all(0 < x < 95 and 0 < y < 31 for x, y in pixels), "clipped shape at canvas edge")
        layers[ident] = pixels
    return layers


def verify(raw, design, observation, placement=PLACEMENT):
    blob, config = compile_sealed(design, observation)
    attrs = loads(blob).attrs
    cells = table(attrs["@data"], 3)
    layers = decode(raw)
    for plate in ("left", "center", "right"):
        need(layers[plate + "-inlay"] <= layers[plate + "-plate"], "inlay leaves its plate")
    # All three plate silhouettes need independently visible pixels, even after occlusion.
    painted = set()
    for name, pixels in reversed(tuple(layers.items())):
        if name.endswith("-plate") or name == "pedestal":
            need(len(pixels - painted) >= 55, "three distinct visible plates over a pedestal are required")
        painted |= pixels
    ox, oy = placement
    footprint = {(ox + x // 32, oy + y // 32) for x, y in painted}
    locked_decor = {(x, y) for y, row in enumerate(design["grid"]) for x, symbol in enumerate(row) if symbol == "M"}
    need(footprint == locked_decor == {(7, 2), (8, 2), (9, 2)}, "art leaves the three blocked decor cells")
    need(all(0 <= x < WIDTH and 0 <= y < HEIGHT and cells[y * WIDTH + x] == 542
             for x, y in footprint), "art may only cover blocked Kanto wall")
    need(config["map_id"] is None and config["events"] == config["transfers"] == 0 and
         not config["installed"], "sealed room not detached")
    return {"footprint": sorted(footprint), "opaque_pixels": len(painted), "canvas": [96, 32],
            "svg_sha256": sha256(raw).hexdigest(), "unchanged_map_sha256": sha256(blob).hexdigest(),
            "events": 0, "transfers": 0, "map_id": None, "files_written": 0,
            "native": False, "art_approved": False}


class DecorTests(unittest.TestCase):
    def setUp(self):
        self.raw = ART.read_bytes()
        self.design = json.loads(DESIGN.read_text(encoding="utf-8"))
        self.observation = json.loads(OBSERVATION.read_text(encoding="utf-8"))

    def test_original_overlay_stays_inside_blocked_cells(self):
        report = verify(self.raw, self.design, self.observation)
        self.assertEqual(report["footprint"], [(7, 2), (8, 2), (9, 2)])
        self.assertTrue(900 < report["opaque_pixels"] < 2400)
        self.assertFalse(report["art_approved"])

    def test_map_bytes_are_identical_and_events_absent(self):
        pre, _ = compile_sealed(self.design, self.observation)
        report = verify(self.raw, self.design, self.observation)
        self.assertEqual(report["unchanged_map_sha256"], sha256(pre).hexdigest())
        self.assertEqual(report["events"], 0)
        self.assertEqual(report["transfers"], 0)
        self.assertIsNone(report["map_id"])
        self.assertEqual(report["files_written"], 0)

    def test_relocating_onto_walkable_floor_fails(self):
        with self.assertRaisesRegex(ValueError, "blocked decor"):
            verify(self.raw, self.design, self.observation, placement=(7, 3))

    def test_links_and_pointer_handlers_fail(self):
        bad = self.raw.replace(b'id="left-plate"', b'id="left-plate" onclick="return 1"')
        with self.assertRaisesRegex(ValueError, "polygon attribute"):
            verify(bad, self.design, self.observation)
        bad = self.raw.replace(b'fill="#554a67"', b'fill="url(/outside)"')
        with self.assertRaisesRegex(ValueError, "literal color"):
            verify(bad, self.design, self.observation)

    def test_clipping_or_extra_layer_fails(self):
        bad = self.raw.replace(b"8,8 29,5", b"99,8 29,5")
        with self.assertRaisesRegex(ValueError, "crosses"):
            verify(bad, self.design, self.observation)
        bad = self.raw.replace(b"</svg>", b'<image href="local.png"/></svg>')
        with self.assertRaisesRegex(ValueError, "shape count"):
            verify(bad, self.design, self.observation)

    def test_map_is_not_admitted_if_portal_is_present(self):
        observation = deepcopy(self.observation)
        observation["portal"] = [8, 13]
        with self.assertRaisesRegex(ValueError, "unmounted"):
            verify(self.raw, self.design, observation)


if __name__ == "__main__":
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(DecorTests))
    if not result.wasSuccessful() or result.testsRun != 6:
        raise SystemExit(1)
    print("KALOS_K11_ORIGINAL_DECOR_FOOTPRINT_OK " + json.dumps(
        verify(ART.read_bytes(), json.loads(DESIGN.read_text(encoding="utf-8")),
               json.loads(OBSERVATION.read_text(encoding="utf-8"))), sort_keys=True))
