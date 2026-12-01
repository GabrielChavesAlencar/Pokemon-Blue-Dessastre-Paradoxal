import unittest

from qa.unified_campaign import johto_native_ci as ci
from qa.unified_campaign import johto_native_overlay as ov
from qa.unified_campaign import johto_author_source as source
from qa.unified_campaign import johto_route32_coast as coast
from qa.unified_campaign import johto_route32_gatehouse as house

IDS=(829,819,830)
TOKEN="e"*24
MAIN="""def main
    PluginManager.runPlugins
    Compiler.main
    Game.set_up_system
    $scene = pbCallTitle
end
"""


class CoastCheck(unittest.TestCase):
    def test_stock_source_edges_require_both_exact_orientations_and_no_duplicate(self):
        data=b"829,South,0,819,North,0\n830,East,0,819,West,0\n829,South,0,830,North,60\n"
        coast.pbs_rows(data,IDS)
        for broken in (data.replace(b"829,South,0",b"829,South,1",1),
                       data.replace(b"830,East,0,819,West,0\n",b""),
                       data+b"819,North,0,829,South,0\n", data+b"819,West,1,830,East,0\n"):
            with self.subTest(data=broken), self.assertRaises(source.SourceError):
                coast.pbs_rows(broken,IDS)
        coast.compiled_rows([[829,b"S",0,819,b"N",0],[830,b"E",0,819,b"W",0]],IDS)
        with self.assertRaises(source.SourceError):
            coast.compiled_rows([[829,b"S",0,819,b"N",0],[830,b"E",0,819,b"W",1]],IDS)

    def test_wire_proves_four_native_borders_both_ways_and_exterior_only(self):
        t={"ids":IDS,"marks":coast.landmarks(IDS),"steps":coast.WALKS}
        self.assertEqual(coast.config(TOKEN,t).splitlines()[-1],b"829,819,830")
        wire=("JOHTO_R32_COAST_RESULT_V1\n"+TOKEN+
              "\n829,24,23\n829,23,74,2,819,23,0\n819,0,18,4,830,59,18\n830,49,16\n"
              "830,59,18,6,819,0,18\n819,23,0,8,829,23,74\n829,24,23\n68,41,12,12,41,68\n246\n").encode()
        got=coast.proof(wire,TOKEN,t)
        self.assertEqual((got["native_steps"],got["r33_east_cave_mouth"]),(246,[49,16]))
        self.assertTrue(got["tested_cave_outside_only"])
        for bad in (wire[:-1],wire.replace(b"49,16",b"49,17"),
                    wire.replace(b"830,59,18,6",b"830,59,18,4"),
                    wire.replace(b"819,23,0,8,829",b"819,23,0,2,829"),
                    wire.replace(b"246",b"245"),wire.replace(b"68,41,12,12,41,68",b"69,40,12,12,41,68")):
            with self.subTest(wire=bad), self.assertRaises(source.SourceError):
                coast.proof(bad,TOKEN,t)

    def test_coast_mode_runs_only_its_own_ruby_with_isolation(self):
        normal=ci.patch_main(MAIN,compile_only=False,token=TOKEN)
        gatehouse=ci.patch_main(MAIN,compile_only=False,token=TOKEN,gatehouse_only=True)
        c=ci.patch_main(MAIN,compile_only=False,token=TOKEN,coast_only=True)
        compiler=ci.patch_main(MAIN,compile_only=True,token=TOKEN,coast_only=True)
        self.assertNotIn(coast.HARNESS,normal)
        self.assertNotIn(coast.HARNESS,gatehouse)
        self.assertIn(house.HARNESS,gatehouse)
        self.assertNotIn(house.HARNESS,c)
        self.assertNotIn("JohtoOpeningNativeCheck.run",c)
        self.assertIn(coast.HARNESS,c)
        self.assertIn("isolate_save_directory",c)
        self.assertNotIn(coast.HARNESS,compiler)
        with self.assertRaises(source.SourceError):
            ci.patch_main(MAIN,compile_only=False,token=TOKEN,coast_only=True,gatehouse_only=True)

    def test_only_protected_draft_label_dispatches_coast_and_json(self):
        w=(ci.ROOT/".github/workflows/johto-opening-windows-smoke.yml").read_text()
        self.assertIn("github.event.number == 465",w)
        self.assertIn("github.event.pull_request.head.repo.full_name == github.repository",w)
        self.assertIn("github.event.pull_request.head.ref == 'feature/campanha-unica-preflight'",w)
        self.assertIn("github.event.label.name == 'johto-route32-coast-smoke'",w)
        self.assertIn("github.event.label.name != 'johto-route32-coast-smoke'",w)
        self.assertIn("johto_native_ci --route32-coast",w)
        self.assertIn("/"+coast.RECEIPT,w)
        self.assertNotIn("pull_request_target",w)
        self.assertNotIn("contents: write",w)
        self.assertEqual(ov.SYSTEM,"Data/System.rxdata")


if __name__=="__main__":
    unittest.main()
