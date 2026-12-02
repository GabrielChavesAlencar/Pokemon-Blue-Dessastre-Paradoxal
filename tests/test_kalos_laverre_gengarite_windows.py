from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_laverre_gengarite_windows','qa/kalos_fossil_windows','scripts/regions')]
import laverre_gengarite_case as c

class LaverreGengariteProof(unittest.TestCase):
    def test_aliases_exclude_stock_and_compiled_refs(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),
            {c.PLAZA:4,c.DISTRICT:6})
        with self.assertRaises(ValueError): c.aliases(index,['Map002.rxdata'],set())

    def test_authored_medium_and_district_scope(self):
        self.assertEqual(c.SCOPE,('LAVERRE_ENTRADA','LAVERRE_CENTRO'))
        layout=c.w.opening_layouts(laverre_services_mode=True)
        self.assertEqual(layout[c.PLAZA]['links'][c.DISTRICT],{'event':2,'trigger':[12,0],'standing':[12,1]})
        self.assertEqual(layout[c.DISTRICT]['links'][c.PLAZA]['trigger'],[17,24])
        self.assertEqual(c.services.ACTIONS[c.DISTRICT][0],(3201,(10,9),"KALOS_LAVERRE_GENGARITE","gengarite"))
        self.assertNotIn('LAVERRE_CLUBE',c.SCOPE)
        self.assertNotIn('CENTRO_POKEMON_LAVERRE',c.SCOPE)
        self.assertNotIn("KalosLaverreGym.rb",c.RUNTIME)

    def test_sparse_native_harness_has_original_bound_service_and_guards(self):
        harness=c.native_harness()
        for part in [b"module KalosLaverreGengariteWindowsProof",b"def self.ghost_seen(dex)",b"dex.register(ghost)",
                     b"receiver.owner==Object",b"def self.bag_matches?(baseline,expected)",
                     b"def self.fly_disabled?(route)",b"BlueKalosLaverreServices.#{handler}",
                     b"native_action(scene,row,\"KALOS_LAVERRE_GENGARITE\",\"gengarite\")"]:
            self.assertIn(part,harness)
        self.assertIn(c.PROOF.encode("ascii"),harness)
        self.assertIn("KalosLaverreGengariteWindowsProof.run",c.HOOK)
