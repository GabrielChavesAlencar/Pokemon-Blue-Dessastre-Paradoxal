"""A04e sealed, owned Mesagoza architecture; no runtime events."""
from copy import deepcopy
import os
from pathlib import Path
import unittest

import paldea_mesagoza as city


class Mesagoza(unittest.TestCase):
    def setUp(self):
        self.d,self.reg,self.catalog=city.local_inputs()

    def fixture(self):
        # Approximate masks only for mutations; the separate extraction test
        # reads the actual FRLG palette and pins the RPG Maker geometry hash.
        p=[0]*4400
        solid={city.STONE,city.CAP,1446,1447}|{x for row in city.TREE for x in row}
        solid|={x for row in city.SHELL[1:] for x in row}
        for x in solid:
            p[x]=15
        return city.terrain(self.d),p

    def test_geography_and_existing_authority(self):
        city.own_slot(self.reg,self.catalog)
        a,p=self.fixture()
        q=city.audit(self.d,a,p)
        self.assertEqual(q["closed_caps"],4)
        self.assertEqual(q["stairs_cells"],30)
        self.assertGreater(q["walkable_cells_static"],1850)

    def test_wrong_region_gate_and_registry_alias_fail(self):
        for mode in ("wrong","occupied"):
            d=deepcopy(self.d)
            reg=deepcopy(self.reg)
            if mode=="wrong":
                d["edges"][1]["target"]="paldea:sv:province_03"
                with self.assertRaisesRegex(ValueError,"wrong geographic neighbor"):
                    city.terrain(d)
            else:
                reg["maps"][city.KEY]["state"]="planned"
                with self.assertRaises(ValueError):
                    city.own_slot(reg,self.catalog)

    def test_widening_lower_terrace_opens_illegal_side_route(self):
        a,p=self.fixture()
        for y in range(12,15):
            a[1][22+y*54]=0
        with self.assertRaisesRegex(ValueError,"side route bypasses"):
            city.audit(self.d,a,p)

    def test_boundary_removal_and_blocked_stairs_fail(self):
        a,p=self.fixture()
        a[1][26+43*54]=0
        with self.assertRaisesRegex(ValueError,"outer border leaked"):
            city.audit(self.d,a,p)
        a,p=self.fixture()
        for x in range(24,29):
            a[1][x+13*54]=city.STONE
        with self.assertRaisesRegex(ValueError,"physically blocked"):
            city.audit(self.d,a,p)

    def test_passable_foreground_over_academy_cap_fails_closed(self):
        a,p=self.fixture()
        a[2][26+8*54]=2026
        self.assertEqual(p[2026],0)
        with self.assertRaisesRegex(ValueError,"passable top layer"):
            city.audit(self.d,a,p)

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_FRLG_ROOT"),"official Kanto extraction not provided")
    def test_source_verified_mask_architecture_has_no_active_event(self):
        root=Path(os.environ["BLUE_PALDEA_FRLG_ROOT"])
        data,r=city.prepare(lambda name:city.cabo.read(root,name),"source",self.d,self.reg,self.catalog)
        self.assertEqual(set(data),{"Data/MapInfos.rxdata","Data/Map8002.rxdata"})
        self.assertEqual(r["walkable_cells_static"],1887)
        self.assertEqual(r["map_sha256"],"b2c7b134a8134ddbd0f5ab7bc25982633b4e76c1571b573e0256d4b864ad7c34")
        self.assertEqual(r["previous_index_entries_preserved"],221)
        self.assertEqual(r["warps"],0)
        self.assertEqual(r["active_services"],0)
        self.assertEqual(r["physical_files_written"],0)
        self.assertFalse(r["native_walk_tested"])


if __name__=="__main__":
    unittest.main()
