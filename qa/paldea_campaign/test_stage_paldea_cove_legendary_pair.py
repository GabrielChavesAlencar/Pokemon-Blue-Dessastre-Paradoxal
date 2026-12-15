"""Check the exact two-page event transformation on an RXDATA fixture."""
import unittest

from build_johto_events import EVENT_CLASSES, event_page, ruby
from mount_approved_cabo_poco_path import loads, pack
from stage_approved_cove_descent import char_pages
from stage_paldea_cove_legendary_pair import NAME, NEW, mount, read_cells, serialize


def fixture(x=12):
    width, height = 52, 67
    floor = [384] * (width * height)
    floor[58*width+11] = 385
    original = loads(pack({"width": width, "height": height}, 1,
                          [floor, [0]*(width*height), [0]*(width*height)]))
    original.attrs["@events"] = {9: ruby("RPG::Event", id=9, name=NAME, x=x, y=58, pages=char_pages()),
                                10: ruby("RPG::Event", id=10, name=b"Other", x=2, y=3, pages=[event_page(script="nil")])}
    return serialize(original, EVENT_CLASSES)


class TestCovePair(unittest.TestCase):
    def test_two_existing_pages_only(self):
        original = fixture()
        eid, patched = mount(original)
        self.assertEqual(eid, 9)
        old, dims, layers = read_cells(original)
        new, new_dims, new_layers = read_cells(patched)
        self.assertEqual((new_dims, new_layers), (dims, layers))
        self.assertEqual(new.attrs["@events"][10], old.attrs["@events"][10])
        pages = new.attrs["@events"][9].attrs["@pages"]
        self.assertEqual(pages[0], old.attrs["@events"][9].attrs["@pages"][0])
        for p in pages[1:]:
            matched = [n.attrs["@parameters"] for n in p.attrs["@list"] if n.attrs["@code"] == 355]
            self.assertEqual(matched, [[NEW]])

    def test_wrong_event_location_is_never_mounted(self):
        with self.assertRaisesRegex(ValueError, "stance"):
            mount(fixture(x=13))


if __name__ == "__main__":
    unittest.main()
