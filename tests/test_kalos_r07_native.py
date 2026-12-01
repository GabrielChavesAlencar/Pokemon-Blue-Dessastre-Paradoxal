"""Source geometry and gates only; not an encounter or release proof."""
import importlib.util
import os
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("r07",ROOT/"qa/kalos_r07_native/overlay.py")
q=importlib.util.module_from_spec(spec)
spec.loader.exec_module(q)
r04=importlib.util.spec_from_file_location("r04_structural",Path(__file__).with_name("test_kalos_r04_native_overlay.py"))
reference=importlib.util.module_from_spec(r04)
r04.loader.exec_module(reference)


class R07Contract(unittest.TestCase):
    def verify(self,sheets,physical=False):
        names=q.aliases({1,2},{"Map001.rxdata","Map002.rxdata","Map003.rxdata"})
        maps,steps,summary=q.graph(sheets,names,"Object ball")
        self.assertEqual(len(maps),21)
        self.assertNotIn(3,names.values())
        self.assertEqual(summary["transfers"],["R07_OESTE","R07_LESTE"])
        self.assertEqual({k:summary["steps"][k] for k in ("D","A","T","B")},{"D":3,"A":8,"T":2,"B":1})
        if physical:
            self.assertEqual(summary["steps"]["W"],116)
        east=q.r04.loads(maps[f"Map{names['R07_LESTE']:03d}.rxdata"]).attrs
        west=q.r04.loads(maps[f"Map{names['R07_OESTE']:03d}.rxdata"]).attrs
        self.assertEqual((west["@width"],west["@height"]),(37,23))
        self.assertEqual((east["@events"][501].attrs["@x"],east["@events"][501].attrs["@y"]),(6,9))
        page=east["@events"][501].attrs["@pages"][0].attrs
        self.assertEqual(page["@trigger"],0)
        self.assertEqual(page["@list"][0].attrs["@parameters"],[b"BlueKalosRouteSeven.play_flute"])
        gate=east["@events"][3].attrs["@pages"][0].attrs
        self.assertEqual(gate["@list"][0].attrs["@parameters"],[12,b"BlueKalosRouteSeven.bridge_open?"])
        self.assertEqual(gate["@list"][1].attrs["@parameters"][1],names["R07_OESTE"])
        portals=[x.attrs for x in west["@events"][1].attrs["@pages"][0].attrs["@list"]]
        self.assertEqual([c["@code"] for c in portals],[201,0])
        self.assertEqual(portals[0]["@parameters"][1],names["R07_LESTE"])
        self.assertEqual([row for row in steps if row[0]=="B"],[("B",names["R07_OESTE"],1,13,4)])

    def test_authored_two_way_gate(self):
        self.verify(reference.structural_sheets())

    @unittest.skipUnless(os.getenv("KALOS_AUTHOR_QA"),"canonical local donor unavailable")
    def test_original_kanto_art_routes(self):
        root=Path(os.environ["KALOS_AUTHOR_QA"]).resolve(strict=True)
        tiles=q.r04.loads(q.r04.read(root,"Data/Tilesets.rxdata"))
        self.verify({role:q.r04.native_role(root,role,int(role),tiles)[0] for role in ("5","7")},True)
