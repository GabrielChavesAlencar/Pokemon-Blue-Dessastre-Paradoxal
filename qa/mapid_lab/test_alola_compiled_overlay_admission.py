import unittest

from alola_compiled_overlay_admission import ALOLA, DATA_REGISTRY, baseline_index, indexed_files, plan_patch
from alola_route03_meadow import compose,seed
from alola_trainers_school import serialize
from server.ruby_marshal import RubyObject,loads


class CompiledOverlayAdmission(unittest.TestCase):
    def setUp(self):
        keys=set(range(1,991))|{1074}
        self.old={i:RubyObject("RPG::MapInfo",{"@name":f"record {i}".encode("ascii"),"@parent_id":0,"@order":i,
                 "@expanded":False,"@scroll_x":0,"@scroll_y":0}) for i in keys}
        self.base=serialize(self.old)
        self.bundle=compose(seed())

    def test_proposal_keeps_all_991_and_only_adds_the_native_set(self):
        out=plan_patch(self.base,self.bundle)
        self.assertEqual(set(out),{DATA_REGISTRY,*(f"Data/Map{i}.rxdata" for i in ALOLA)})
        resolved=loads(out[DATA_REGISTRY])
        self.assertEqual(len(resolved),994)
        self.assertEqual({i:resolved[i] for i in self.old},self.old)
        self.assertNotIn(6038,resolved)

    def test_rejects_occupied_registry_slot_and_wrong_archive_count(self):
        missing=dict(self.old)
        missing.pop(614)
        with self.assertRaisesRegex(ValueError,"991-map"):
            baseline_index(missing)
        for i in (*ALOLA,6038):
            case={**missing,i:self.old[614]}
            with self.subTest(i=i),self.assertRaisesRegex(ValueError,"already present"):
                plan_patch(serialize(case),self.bundle)

    def test_requires_all_three_nonempty_exact_event_sets(self):
        wrong=dict(self.bundle)
        wrong.pop(6037)
        with self.assertRaisesRegex(ValueError,"map set"):
            plan_patch(self.base,wrong)
        altered=loads(self.bundle[6036])
        altered.attrs["@events"]={}
        from build_johto_events import EVENT_CLASSES
        from stage import serialize as dump_map
        with self.assertRaisesRegex(ValueError,"unexpected event"):
            plan_patch(self.base,{**self.bundle,6036:dump_map(altered,EVENT_CLASSES)})

    def test_physical_filenames_cannot_hide_alternative_spellings_or_ownership(self):
        names=[f"Map{i:03}.rxdata" for i in self.old]
        self.assertEqual(set(indexed_files(names,self.old)),set(self.old))
        with self.assertRaisesRegex(ValueError,"ambiguous"):
            indexed_files(names+["map000276.RXDATA"],self.old)
        with self.assertRaisesRegex(ValueError,"exactly"):
            indexed_files(names+["map06038.rxdata"],self.old)


if __name__=="__main__":
    unittest.main()
