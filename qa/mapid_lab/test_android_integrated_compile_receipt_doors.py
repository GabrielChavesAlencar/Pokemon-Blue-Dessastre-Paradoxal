"""Synthetic independently pinned preimages; no engine or native claim."""
from copy import deepcopy
import struct
import unittest
import zlib

from qa.mapid_lab import android_integrated_compile_receipt as cr
from qa.mapid_lab import test_android_integrated_compile_receipt as fixture
from qa.mapid_lab.android_integrated_compile_boundary import render
from qa.mapid_lab.android_integrated_compile_receipt_doors import HOENN_SIMPLE_DOORS, command
from scripts.android.early_input import EARLY_BOOTSTRAP
from scripts.regions.stage import serialize
from server.ruby_marshal import RubyData, RubyObject, integer, loads


D_CLASSES = {"RPG::Event", "RPG::Event::Page", "RPG::EventCommand", "RPG::Event::Page::Condition"}
HOUSE, ROAD, STAIRS = HOENN_SIMPLE_DOORS.keys()


def direct(dest, x, y):
    return [command(201,[0,dest,x,y,2,0]), command(0,[])]


def animation(dest, x, y):
    def shade(ch):
        return command(223, [RubyData("Tone", struct.pack("<4d",ch,ch,ch,0)),6])
    sound = RubyObject("RPG::AudioFile", {"@name": b"Exit Door", "@volume": 80, "@pitch": 100})
    return [command(250,[sound]), shade(-255), command(106,[8]),
            command(201,[0,dest,x,y,2,1]), shade(0), command(0,[])]


def script_event(eid, name, ops, *, keyed=False):
    page = {"@list": ops, "@trigger": 1}
    if keyed:
        page["@condition"] = RubyObject("RPG::Event::Page::Condition", {"@switch1_id": 42, "@switch1_valid": True})
    return RubyObject("RPG::Event", {"@id":eid,"@name":name,"@x":10,"@y":9,
                                    "@pages":[RubyObject("RPG::Event::Page", page)]})


def make_map(path, mounted):
    entries = {eid: script_event(eid, name, (animation if mounted else direct)(dest,x,y))
               for eid, (name, dest, x, y) in HOENN_SIMPLE_DOORS[path].items()}
    entries[9] = script_event(9,b"MomLockedExit",direct(2000,2,3),keyed=True)
    return RubyObject("RPG::Map", {"@width":20,"@height":20,"@tileset_id":3, "@events":entries,
                                   "@data":RubyData("Table", struct.pack("<8i", 3,1,1,3,3,0,0,0))})


def page(map_obj, eid):
    return map_obj.attrs["@events"][eid].attrs["@pages"][0].attrs


def wire_ascii(raw, literal):
    old = b'"' + integer(len(literal)) + literal
    assert raw.count(old) == 1
    return raw.replace(old, b'I' + old + integer(1) + b':' + integer(1) + b"ET", 1)


class HoennCompileNormalization(unittest.TestCase):
    def setUp(self):
        original = fixture.CompileReceipt()
        self.base = original
        self.addCleanup(original.doCleanups)
        original.setUp()
        self.preimages = {}
        for relative in HOENN_SIMPLE_DOORS:
            before = serialize(make_map(relative, False), D_CLASSES)
            self.preimages[relative] = before
            original.source["files"][relative] = cr.record(before)
            original.put(relative, before)
        scope = cr.record(cr.canonical_json(original.source))["sha256"]
        plain = serialize([[1, b"Input", zlib.compress((EARLY_BOOTSTRAP + "# fixture\n").encode())],
                           [2, b"Main", zlib.compress(b"    PluginManager.runPlugins\n    Compiler.main\n    Game.set_up_system\n")]])
        compiler, request, _ = render(plain, fixture.ALL_IDS, scope, fixture.NONCE)
        original.owner.update(scope_digest=scope, compiler=cr.record(compiler))
        original.put(cr.SOURCE, cr.canonical_json(original.source))
        original.put(cr.OWNER, cr.canonical_json(original.owner))
        original.put(cr.ARCHIVE, compiler)
        original.put(cr.REQUEST, request)
        original.put(cr.RECEIPT, request + b",42,2,2,1,20")
        original.make_output()

    def verify(self, **opts):
        return cr.verify_compile_receipt(self.base.root, self.base.source, self.base.owner, self.base.output, **opts)

    def test_exact_door_set_and_marshal_only_road_normalization(self):
        variants = {p: serialize(make_map(p, True), D_CLASSES) for p in (HOUSE, STAIRS)}
        variants[ROAD] = wire_ascii(self.preimages[ROAD], b"MomLockedExit")
        for p, raw in variants.items():
            self.base.put(p, raw)
        result = self.verify(hoenn_preimages=self.preimages)
        self.assertEqual(result["verified_hoenn_normalizations"], {p: cr.record(b) for p,b in variants.items()})
        self.assertFalse(result["verifies_native_play"] or result["verifies_engine_provenance"] or result["installable"])

    def test_cannot_supply_retroactive_or_absent_preimages(self):
        after = serialize(make_map(HOUSE, True), D_CLASSES)
        self.base.put(HOUSE, after)
        with self.assertRaisesRegex(ValueError, "attested file"):
            self.verify()
        with self.assertRaisesRegex(ValueError, "exact Source digest"):
            self.verify(hoenn_preimages={HOUSE:after})
        with self.assertRaisesRegex(ValueError, "unreviewed Hoenn preimage"):
            self.verify(hoenn_preimages={"Data/Map2002.rxdata":after})

    def test_guard_page_changes_refused_even_with_exact_door_animations(self):
        after = make_map(STAIRS, True)
        page(after,9)["@condition"].attrs["@switch1_valid"] = False
        self.base.put(STAIRS, serialize(after, D_CLASSES))
        with self.assertRaisesRegex(ValueError, "outside reviewed doors"):
            self.verify(hoenn_preimages=self.preimages)

    def test_changed_door_destination_and_fade_refused(self):
        mutations = [lambda ops: ops[3].attrs["@parameters"].__setitem__(2, 99),
                     lambda ops: ops[1].attrs["@parameters"].__setitem__(1, 7),
                     lambda ops: ops[2].attrs["@parameters"].__setitem__(0, True)]
        for mutate in mutations:
            after = make_map(HOUSE, True)
            mutate(page(after,1)["@list"])
            self.base.put(HOUSE, serialize(after, D_CLASSES))
            with self.assertRaisesRegex(ValueError, "unexpected compiler-generated"):
                self.verify(hoenn_preimages=self.preimages)

    def test_extra_marshal_defaults_are_not_dropped(self):
        plain = self.preimages[ROAD]
        key = b":" + integer(len("@events")) + b"@events"
        stem = key + b"{"
        self.assertEqual(plain.count(stem), 1)
        # General reader would drop a hash default; strict receipt refuses the construct.
        breakage = plain.replace(stem, key + b"}", 1)
        table = b":" + integer(len("@data")) + b"@data"
        breakage = breakage.replace(table, b"T" + table, 1)
        self.assertEqual(loads(plain), loads(breakage))
        self.base.put(ROAD, breakage)
        with self.assertRaisesRegex(ValueError, "unsupported Hoenn Marshal"):
            self.verify(hoenn_preimages=self.preimages)

    def test_other_maps_and_noncanonical_kalos_overlay_keep_exact_hashes(self):
        other = "Data/Map2002.rxdata"
        self.base.put(other, self.base.files[other] + b"sibling rewrite")
        with self.assertRaisesRegex(ValueError, "attested file"):
            self.verify(hoenn_preimages=self.preimages)
        self.base.put(other, self.base.files[other])
        opened = "Data/Map5000.rxdata"
        self.base.put(opened, self.base.files[opened])
        with self.assertRaisesRegex(ValueError, "attested file"):
            self.verify(hoenn_preimages=self.preimages)


if __name__ == "__main__":
    unittest.main()
