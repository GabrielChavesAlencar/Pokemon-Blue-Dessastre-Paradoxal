import struct
import unittest
from unittest.mock import patch
from qa.unified_campaign import johto_native_ci as ci
from qa.unified_campaign import johto_native_overlay as ov
from qa.unified_campaign import johto_author_new_bark as opening
from qa.unified_campaign import johto_author_source as source
from qa.unified_campaign import johto_union_cave_trial as u
from server.ruby_marshal import RubyData, loads

TOKEN="f"*24
MAIN="""def main
    PluginManager.runPlugins
    Compiler.main
    Game.set_up_system
    $scene = pbCallTitle
end
"""


class UnionContract(unittest.TestCase):
    def test_proposal_not_executed_by_other_labels_or_compile(self):
        opts=(dict(),{"gatehouse_only":True},{"coast_only":True})
        for kwargs in opts:
            self.assertNotIn(u.HARNESS,ci.patch_main(MAIN,compile_only=False,token=TOKEN,**kwargs))
        self.assertNotIn(u.HARNESS,ci.patch_main(MAIN,compile_only=True,token=TOKEN,union_only=True))
        test=ci.patch_main(MAIN,compile_only=False,token=TOKEN,union_only=True)
        self.assertIn(u.HARNESS,test)
        self.assertIn("isolate_save_directory",test)
        self.assertNotIn("JohtoOpeningNativeCheck.run",test)
        for kwargs in opts[1:]:
            with self.assertRaises(source.SourceError):
                ci.patch_main(MAIN,compile_only=False,token=TOKEN,union_only=True,**kwargs)

    def test_four_exact_doors_and_complete_round_trip(self):
        trial={"spawn":[830,49,17],"ids":[830,831],"doors":u.door_plan(830,831),"steps":u.STEPS}
        self.assertEqual(u.config(TOKEN,trial).splitlines()[-1],b"830,831")
        proof=("JOHTO_UNION_PROPOSAL_RESULT_V1\n"+TOKEN+
          "\n830,49,17\n830,1,49,16,831,46,26,8,1\n831,2,46,72,830,12,31,2,112\n"
          "830,2,12,30,831,46,71,8,1\n831,1,46,27,830,49,17,2,112\n830,49,17\n226\n").encode()
        self.assertEqual(u.proof(proof,TOKEN,trial)["native_steps"],226)
        for broken in (proof[:-1],proof.replace(b"226",b"225"),proof.replace(b"46,26",b"46,71",1),
                       proof.replace(b"12,31",b"49,17",1),proof.replace(b"8,1\n",b"2,1\n",1),
                       proof.replace(b"49,16",b"48,16",1),proof.replace(b",112\n",b",111\n",1)):
            with self.assertRaises(source.SourceError):
                u.proof(broken,TOKEN,trial)

    def test_contract_refuses_existing_or_duplicate_pbs_pair(self):
        normal=b"830,East,0,819,West,0\n"
        u.pbs_preserved(normal,831)
        for edge in (b"830,East,0,831,West,0",b"831,East,0,830,West,0"):
            with self.assertRaises(source.SourceError):
                u.pbs_preserved(normal+edge+b"\n",831)

    def test_mount_owns_only_events_and_disposable_system(self):
        tools=opening.gate.tools(ci.ROOT)
        classes,page,_,ruby,marshal,_=tools
        sample=ruby("RPG::Map",width=2,height=2,tileset_id=1,events={},
                    data=RubyData("Table",struct.pack("<5I12H",3,2,2,3,12,*([1]*12))))
        system=ruby("RPG::System",start_map_id=805,start_x=2,start_y=3)
        x,y="Data/Map830.rxdata","Data/Map831.rxdata"
        raw=marshal(sample,classes)
        payload={x:raw,y:raw,ov.TILES:marshal([],classes),
                 ov.CONNECTIONS:b"830,East,0,819,West,0\n",
                 ov.SYSTEM:marshal(system,ov.NATIVE_SYSTEM_CLASSES)}
        base=dict(payload)
        cfg={"runtime_ids_only":True,"map_ids":{u.coast.R33:830,u.SYMBOL:831}}
        with patch.object(u.geo,"Ground"),patch.object(u,"checked_geometry"),              patch.object(u,"SOURCE_GROUND",(ov.sha(sample.attrs["@data"].data),)*2):
            out,t=u.mount(payload,cfg,tools)
        self.assertEqual(payload,base)
        self.assertEqual(set(out),{x,y,ov.SYSTEM})
        for f in [x,y]:
            row=loads(out[f]).attrs
            self.assertEqual(row["@data"].data,sample.attrs["@data"].data)
            self.assertEqual(set(row["@events"]),{1,2})
        self.assertEqual(loads(out[ov.SYSTEM]).attrs,
                         {"@start_map_id":830,"@start_x":49,"@start_y":17})
        with self.assertRaises(source.SourceError):
            u.mount(payload,{**cfg,"runtime_ids_only":False},tools)

    def test_trial_is_protected_label_and_receipt_is_not_release(self):
        w=(ci.ROOT/".github/workflows/johto-opening-windows-smoke.yml").read_text()
        self.assertIn("github.event.number == 465",w)
        self.assertIn("github.event.pull_request.head.repo.full_name == github.repository",w)
        self.assertIn("github.event.label.name == 'johto-union-cave-trial'",w)
        self.assertIn("johto_native_ci --union-cave-trial",w)
        self.assertIn("/"+u.RECEIPT,w)
        self.assertNotIn("contents: write",w)
        self.assertNotIn("pull_request_target",w)


if __name__=="__main__":
    unittest.main()
