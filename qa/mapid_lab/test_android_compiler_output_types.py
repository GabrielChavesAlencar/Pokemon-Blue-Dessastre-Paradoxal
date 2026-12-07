"""Detached negative controls only; native output shape comes from official blobs."""
from hashlib import sha256
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts/regions"))

from qa.mapid_lab.android_compiler_output_types import same_shape, verify_output_family
from scripts.regions.stage import serialize
from server.ruby_marshal import RubyObject


def rec(blob):
    return {"size":len(blob),"sha256":sha256(blob).hexdigest()}


class OutputPolicy(unittest.TestCase):
    def test_shape_receipts_require_exact_scope_owner_and_digest(self):
        rel = "Data/types.dat"
        raw = serialize({1:RubyObject("GameData::Type",{"@id":1})},{"GameData::Type"})
        self.assertTrue(same_shape({rel:None},{rel:rec(raw)},{rel:raw},expected_paths=frozenset((rel,))))
        with self.assertRaisesRegex(ValueError,"match exactly"):
            same_shape({},{rel:rec(raw)},{rel:raw},expected_paths=frozenset((rel,)))
        with self.assertRaisesRegex(ValueError,"digest mismatch"):
            same_shape({rel:None},{rel:rec(raw)},{rel:raw[:-1]},expected_paths=frozenset((rel,)))

    def test_valid_marshal_does_not_authorize_shared_save_or_unknown_paths(self):
        for rel in ("Data/Map4002.rxdata","Data/MapInfos.rxdata","Data/System.rxdata","Data/shadow_pokemon.dat",
                    "Data/blue-mapid-nuvema-metadata.txt","Data/Game.rxdata","Data/random.dat"):
            with self.assertRaisesRegex(ValueError,"not an exact statically audited"):
                verify_output_family(rel,serialize([]))

    def test_wrong_kind_false_type_wrapper_or_trailing_content(self):
        p = "Data/types.dat"
        with self.assertRaisesRegex(ValueError,"wrong GameData::Type"):
            verify_output_family(p,serialize({1:RubyObject("GameData::Move",{"@id":1})},{"GameData::Move"}))
        with self.assertRaisesRegex(ValueError,"wrapper"):
            verify_output_family("Data/regional_dexes.dat", b"\x04\x08C:\x06X[\x00")
        with self.assertRaisesRegex(ValueError,"trailing"):
            verify_output_family("Data/regional_dexes.dat",serialize([])+b"N")

    def test_arbitrary_array_is_not_the_pinned_animation_family(self):
        with self.assertRaisesRegex(ValueError,"unexpected PBAnimations"):
            verify_output_family("Data/PkmnAnimations.rxdata", serialize([]))
