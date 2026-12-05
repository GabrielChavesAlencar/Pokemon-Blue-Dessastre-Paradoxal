from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts.mapid_windows import regional_opening_audio as a


class OpeningAudioIntegration(TestCase):
    def test_johto_preserves_existing_anchor_and_other_regions(self):
        source = a.JOHTO_ANCHOR + '\n                  2004=>["BLUE_HOENN_Littleroot",80].freeze}.freeze\n'
        self.assertEqual(a.render_johto(source, {}), source)
        rendered = a.render_johto(source, {1002:(a.JOHTO_MAPS[1002][2],85),1074:(a.JOHTO_MAPS[1074][2],85)})
        self.assertEqual(rendered.count("1002=>"), 1)
        self.assertIn('1074=>["HGSS 107 Elms Lab",85]', rendered)
        self.assertIn('2004=>["BLUE_HOENN_Littleroot",80]', rendered)
        for invalid in ({3002:("Wrong",85)}, {1074:("Wrong",85)}, {1074:(a.JOHTO_MAPS[1074][2],50)}):
            with self.assertRaises(ValueError):
                a.render_johto(source, invalid)

    def test_sinnoh_first_validates_immutable_inventory(self):
        with TemporaryDirectory() as tmp:
            game = Path(tmp)/"game"
            (game/"Data").mkdir(parents=True)
            (game/"Audio"/"BGM").mkdir(parents=True)
            overrides = {"Data/Map1002.rxdata": b"untouched"}
            delta = {a.map_path(mid):b"map" for mid in a.SINNOH_MAPS}
            delta.update({rel:b"verified fixture" for rel in a.member_specs()})
            with patch.object(a, "propose_sinnoh", return_value=(dict(delta, attacker=b"x"), {})):
                with self.assertRaises(ValueError):
                    a.stage_sinnoh(game, Path(tmp), overrides)
            self.assertEqual(overrides, {"Data/Map1002.rxdata": b"untouched"})
            self.assertEqual(list((game/"Audio"/"BGM").iterdir()), [])
            proof = {"credits":"Example", "sources":("https://example.org/",)}
            with patch.object(a, "propose_sinnoh", return_value=(delta, proof)):
                self.assertIs(a.stage_sinnoh(game, Path(tmp), overrides), proof)
                with self.assertRaises(ValueError):
                    a.stage_sinnoh(game, Path(tmp), overrides)
            self.assertEqual(overrides["Data/Map1002.rxdata"], b"untouched")
            self.assertIn(a.map_path(3002),overrides)
            self.assertEqual(len(list((game/"Audio"/"BGM").iterdir())), 7)

    def test_optional_invalid_audio_does_not_change_geography(self):
        overrides = {"Data/Map3002.rxdata":b"authored"}
        with patch.object(a,"propose_sinnoh",side_effect=ValueError("bad donor")):
            self.assertIsNone(a.stage_sinnoh(Path("unused"),Path("unused"),overrides))
        self.assertEqual(overrides, {"Data/Map3002.rxdata":b"authored"})
