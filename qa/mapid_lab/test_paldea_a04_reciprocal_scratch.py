"""A04d closed-evidence identity and no activation regressions."""
import os
from copy import deepcopy
from pathlib import Path
import unittest

import paldea_a04_reciprocal_scratch as qa


class PaldeaReciprocalScratch(unittest.TestCase):
    def setUp(self):
        self.spec,self.town,self.area,self.reg,self.catalog=qa.closed.local_inputs()
        self.audit=dict(marker=qa.closed.MARKER,paired_caps=qa.closed.inspect_roles(self.spec,self.town,self.area),
                        transfers_activated=0,write_files=0,direct_mesagoza_warp=False)

    def test_each_road_really_returns_and_arrival_does_not_retouch_cap(self):
        rows=qa.plan(self.audit)
        for n in range(0,6,2):
            a,b=rows[n:n+2]
            self.assertEqual((a["source"],a["destination"]),(b["destination"],b["source"]))
            self.assertEqual((a["arrival"],b["arrival"]),(b["approach"],a["approach"]))
            self.assertEqual(a["arrive_facing"],qa.OPPOSITE[b["direction"]])
            self.assertEqual(b["arrive_facing"],qa.OPPOSITE[a["direction"]])
            self.assertNotEqual(a["arrival"],b["cap"])
            self.assertNotEqual(b["arrival"],a["cap"])
        self.assertEqual([(x["event_id"],x["direction"],x["arrive_facing"]) for x in rows],
                         [(1,8,8),(1,2,2),(2,2,6),(2,4,8),(3,2,2),(3,8,8)])

    def test_reject_crossed_pairs_or_locked_story_bypass(self):
        bad=deepcopy(self.audit)
        bad["paired_caps"][1]["los_platos"],bad["paired_caps"][2]["los_platos"]=(
            bad["paired_caps"][2]["los_platos"],bad["paired_caps"][1]["los_platos"])
        with self.assertRaisesRegex(ValueError,"audited endpoint pairs changed"):
            qa.plan(bad)
        for k,v in (("direct_mesagoza_warp",True),("transfers_activated",1),("write_files",9)):
            with self.subTest(key=k):
                with self.assertRaisesRegex(ValueError,"sealed handoff"):
                    qa.plan(dict(self.audit,**{k:v}))

    def test_emitted_pages_only_contain_unconditional_invisible_direct_touch(self):
        for e in qa.plan(self.audit):
            ev=qa.event(e)
            qa.verify_event(ev,e)
            self.assertEqual(ev.attrs["@pages"][0].attrs["@trigger"],1)
            ev.attrs["@pages"][0].attrs["@list"][0].attrs["@code"]=355
            with self.assertRaisesRegex(ValueError,"unexpected action"):
                qa.verify_event(ev,e)

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_FRLG_ROOT"),"official Kanto extraction not provided")
    def test_actual_masks_protect_every_unrelated_route_and_other_input(self):
        def read(n):
            return qa.closed.cabo.read(Path(os.environ["BLUE_PALDEA_FRLG_ROOT"]),n)
        data,r=qa.prepare(read,"source",self.spec,self.town,self.area,self.reg,self.catalog)
        self.assertEqual(set(data),{"Data/MapInfos.rxdata","Data/Map8001.rxdata","Data/Map8012.rxdata"})
        self.assertEqual(r["unchanged_existing_index_entries"],221)
        self.assertEqual(r["retained_external_caps"],[([28,50],[28,51]),([28,1],[28,0]),([50,47],[51,47])])
        self.assertEqual(r["hashes"]["Data/Map8001.rxdata"],
                         "e23864e81675e06d5d9fe2e7f84363366c8865081b1612471ba0a91f5eb4e377")
        self.assertEqual(r["hashes"]["Data/Map8012.rxdata"],
                         "427ec96f8eefab59128aaf53618107303e998c2eba4e30f7e02d9ab7b2b39195")
        self.assertEqual(r["files_written"],0)
        self.assertFalse(r["installed"])
        self.assertFalse(r["native_crossing_tested"])
        occupied=lambda n:data[n] if n==qa.INDEX else read(n)
        with self.assertRaisesRegex(ValueError,"target map already installed"):
            qa.prepare(occupied,"source",self.spec,self.town,self.area,self.reg,self.catalog)


if __name__=="__main__":
    unittest.main()
