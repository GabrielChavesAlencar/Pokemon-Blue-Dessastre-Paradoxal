"""Conservative border candidate checks, independent of native gameplay."""
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "regions"))
from server.ruby_marshal import RubyData, RubyObject
from johto_j19_dry_candidates import Surface, _author_edges, _surface, edge_witnesses


def table(d, w, h, z, cells):
    return RubyData("Table", struct.pack(f"<5I{len(cells)}H", d, w, h, z, len(cells), *cells))


class JohtoDryCandidateTests(unittest.TestCase):
    def test_offset_requires_two_way_inland_and_border_steps(self):
        a = Surface((4, 3), {(x, y): 0 for x in range(4) for y in range(3)})
        b = Surface((3, 3), {(x, y): 0 for x in range(3) for y in range(3)})
        self.assertEqual(edge_witnesses(a, "South", 1, b, "North", 0), [
            {"border_a": (x, 2), "border_b": (x - 1, 0), "inland_a": (x, 1), "inland_b": (x - 1, 1)}
            for x in (1, 2, 3)
        ])
        a.dry_mask[(1, 2)] = 1          # cannot step outward
        b.dry_mask[(1, 1)] = 8          # returning north (or stepping into beyond) blocked
        del b.dry_mask[(2, 0)]           # uncertain terrain not treated as floor
        self.assertEqual(edge_witnesses(a, "South", 1, b, "North", 0), [])

    def test_east_west_axes_and_reverse(self):
        a = Surface((3, 5), {(x,y): 0 for x in range(3) for y in range(5)})
        b = Surface((3, 3), {(x,y): 0 for x in range(3) for y in range(3)})
        self.assertEqual(edge_witnesses(a, "East", 2, b, "West", 0), [
            {"border_a": (2, y), "border_b": (0, y - 2), "inland_a": (1, y), "inland_b": (1, y - 2)}
            for y in (2, 3, 4)
        ])
        with self.assertRaises(ValueError):
            edge_witnesses(a, "East", 2, b, "North", 0)

    def test_eventful_maps_and_ambiguous_cover_fail_closed(self):
        # Four cells: ordinary floor, floor with priority overlay, nonzero
        # tag, and plain floor with restrictive upper layer.
        map_data = RubyObject("RPG::Map", {"@width": 4, "@height": 1, "@tileset_id": 1,
            "@data": table(3, 4, 1, 3, (1, 1, 3, 1, 0, 2, 0, 4, 0, 0, 0, 0)), "@events": {}})
        palette = RubyObject("RPG::Tileset", {"@passages": table(1, 5, 1, 1, (0, 0, 0, 0, 2)),
                                             "@priorities": table(1, 5, 1, 1, (0, 0, 1, 0, 0)),
                                             "@terrain_tags": table(1, 5, 1, 1, (0, 0, 0, 4, 0))})
        self.assertEqual(_surface(map_data, [None, palette]).dry_mask, {(0, 0): 0, (3, 0): 2})
        map_data.attrs["@events"][1] = RubyObject("RPG::Event", {})
        with self.assertRaisesRegex(ValueError, "must not include"):
            _surface(map_data, [None, palette])

    def test_no_unreviewed_author_edges(self):
        with self.assertRaisesRegex(ValueError, "PBS differs"):
            _author_edges(b"106,North,0,107,South,0\n")


if __name__ == "__main__":
    unittest.main()
