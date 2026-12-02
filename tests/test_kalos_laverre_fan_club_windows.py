from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_laverre_fan_club_windows','qa/kalos_fossil_windows','scripts/regions')]
import laverre_fan_club_case as c

class LaverreFanClubProof(unittest.TestCase):
    def test_aliases_exclude_stock_and_compiled_refs(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),
            {c.PLAZA:4,c.DISTRICT:6,c.CLUB:11})
        with self.assertRaises(ValueError): c.aliases(index,['Map002.rxdata'],set())

    def test_authored_fan_club_and_district_scope(self):
        self.assertEqual(c.SCOPE,('LAVERRE_ENTRADA','LAVERRE_CENTRO','LAVERRE_CLUBE'))
        layout=c.w.opening_layouts(laverre_services_mode=True)
        self.assertEqual(layout[c.PLAZA]['links'][c.DISTRICT],{'event':2,'trigger':[12,0],'standing':[12,1]})
        self.assertEqual(layout[c.DISTRICT]['links'][c.CLUB],{'event':2,'trigger':[7,7],'standing':[7,8]})
        self.assertEqual(layout[c.CLUB]['links'][c.DISTRICT]['trigger'],[7,10])
        self.assertEqual(c.services.ACTIONS[c.CLUB][0],(3201,(7,4),"KALOS_LAVERRE_EFFORT","effort_ribbon"))
        self.assertNotIn('CENTRO_POKEMON_LAVERRE',c.SCOPE)
        self.assertNotIn("KalosLaverreGym.rb",c.RUNTIME)

    def test_sparse_native_harness_has_original_bound_service_and_guards(self):
        harness=c.native_harness()
        for part in [b"module KalosLaverreFanClubWindowsProof",b"def self.effort_total(pokemon)",b"Pokemon::EV_LIMIT==512",
                     b"Pokemon::EV_STAT_LIMIT==256",b"base_evs.merge(HP:256,DEFENSE:252,SPEED:amount-508)",
                     b"def self.fly_disabled?(route)",b"BlueKalosLaverreServices.#{handler}",
                     b"native_action(scene,row,\"KALOS_LAVERRE_EFFORT\",\"effort_ribbon\")"]:
            self.assertIn(part,harness)
        self.assertIn(c.PROOF.encode("ascii"),harness)
        self.assertIn("KalosLaverreFanClubWindowsProof.run",c.HOOK)
