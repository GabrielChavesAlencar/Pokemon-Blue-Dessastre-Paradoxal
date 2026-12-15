from pathlib import Path
import os
import unittest
from zipfile import ZipFile

from scripts.mapid_windows.poco_unova_audio import CUES, NAMES, loads, replace_overworld, verify_map_shape

FIXTURE = os.environ.get("BLUE_UNOVA_PINS_FIXTURE")
TILES = os.environ.get("BLUE_UNOVA_ROLE_FIXTURE")


@unittest.skipUnless(FIXTURE and TILES, "exact seven-map fixtures not supplied")
class UnovaAudioFixture(unittest.TestCase):
    def test_exact_seven_pilot_maps_keep_every_event_and_grid(self):
        tiles = loads(Path(TILES).read_bytes())
        with ZipFile(FIXTURE) as source:
            ordinary = loads(source.read("Source/IndexEntries.rxdata"))
            for map_id, (cue, title) in enumerate(zip(CUES, NAMES, strict=True), 4000):
                with self.subTest(map_id=map_id):
                    name = f"Data/Map{map_id}.rxdata"
                    raw = (Path(TILES).parent / Path(name).name).read_bytes()
                    model = loads(raw)
                    self.assertEqual(ordinary[map_id].attrs["@name"], title)
                    verify_map_shape(model, loads(source.read(f"Source/{name}")), map_id, tiles)
                    kwargs = {"slot":model.attrs["@tileset_id"],
                              "native_dimensions": (model.attrs["@width"], model.attrs["@height"])}
                    update = replace_overworld(raw, cue, map_id, **kwargs)
                    updated = loads(update)
                    self.assertEqual(b"Blue_BW1_%03d" % cue, updated.attrs["@bgm"].attrs["@name"])
                    self.assertTrue(updated.attrs["@autoplay_bgm"])
                    self.assertEqual({k: v for k, v in model.attrs.items() if k not in ("@autoplay_bgm", "@bgm")},
                                     {k: v for k, v in updated.attrs.items() if k not in ("@autoplay_bgm", "@bgm")})
                    self.assertEqual(update, replace_overworld(update, cue, map_id, **kwargs))
                    with self.assertRaisesRegex(ValueError, "conflicting active Windows BGM"):
                        replace_overworld(update, 1, map_id, **kwargs)
                    with self.assertRaisesRegex(ValueError, "ownership changed"):
                        replace_overworld(raw, cue, map_id, slot=99, native_dimensions=(1,1))

    def test_leave_redrawn_phone_map_geometry_out_of_audio_delta(self):
        tiles = loads(Path(TILES).read_bytes())
        with ZipFile(FIXTURE) as source:
            name = "Data/Map4004.rxdata"
            prior, alternate = (loads(source.read(f"{family}/{name}")) for family in ("Source","Candidate"))
            with self.assertRaisesRegex(ValueError, "pre-art grid"):
                verify_map_shape(prior, alternate, 4004, tiles)
