from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_r14_scary_house_windows','qa/kalos_fossil_windows','scripts/regions')]
import r14_scary_house_case as c

class R14ScaryHouseProof(unittest.TestCase):
    def test_aliases_exclude_stock_and_compiled_refs(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),
            {c.TRAIL:4,c.ROOM:6})
        with self.assertRaises(ValueError):
            c.aliases(index,['Map002.rxdata'],set())

    def test_actual_house_layout_preserves_original_route_links_and_pools(self):
        original=c.w.opening_layouts(laverre_trail_mode=True)
        extra=c.house.layouts(original)
        route=extra[c.TRAIL]
        self.assertEqual(set(route["links"])-set(original[c.TRAIL]["links"]),{c.ROOM})
        self.assertEqual(route["links"][c.ROOM],{"trigger":[11,5],"standing":[11,6]})
        self.assertEqual(extra[c.ROOM]["links"][c.TRAIL]["standing"],[8,12])
        self.assertEqual(c.house.HOST_TILE,(8,4))
        self.assertEqual(len(c.trail.water_cells(c.TRAIL)),124)
        for x,y in c.trail.water_cells(c.TRAIL):
            self.assertEqual(route["local_tile_slots"][y][x],original[c.TRAIL]["local_tile_slots"][y][x])

    def test_door_denies_with_original_condition(self):
        page=c.w.event_page(warp=(31,8,12),touch=True)
        c.house.gate(page)
        result=[(x.attrs["@code"],x.attrs["@indent"],x.attrs["@parameters"]) for x in page.attrs["@list"]]
        self.assertEqual(result[0],(111,0,[12,b"BlueKalosR14ScaryHouse.open?"]))
        self.assertEqual(result[1][:2],(201,1))
        self.assertEqual(result[4],(355,1,[b"BlueKalosR14ScaryHouse.closed"]))
        self.assertEqual(sum(code==201 for code,_,_ in result),1)

    def test_native_scope_source_and_exact_marker(self):
        harness=c.native_harness()
        for part in [b"module KalosR14ScaryHouseWindowsProof",b"def self.blocked_port",b"house::READY_MARK",
                     b"flags[receipt]=rival_value",b"$player.money==money-tip"]:
            self.assertIn(part,harness)
        self.assertIn(c.PROOF.encode("ascii"),harness)
        self.assertIn("KalosR14ScaryHouseWindowsProof.run",c.HOOK)
        self.assertNotIn("KalosBallFactory.rb",c.RUNTIME)
