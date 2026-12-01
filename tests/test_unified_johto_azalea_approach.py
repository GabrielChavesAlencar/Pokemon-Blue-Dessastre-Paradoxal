import os
import unittest
from pathlib import Path
from unittest.mock import patch

from qa.unified_campaign import johto_azalea_approach_ci as a
from qa.unified_campaign import johto_author_source as source
from server.ruby_marshal import RubyObject

T="c"*24
REF="refs/heads/feature/johto-azalea-approach-qa"
ROW=dict(from_id=109,from_edge="West",from_offset=8,to_id=82,to_edge="East",to_offset=0)


class AzaleaApproachContract(unittest.TestCase):
    def test_regional_guard_refuses_pr_main_and_shared_workflow(self):
        good={"GITHUB_EVENT_NAME":"push","GITHUB_REF":REF,
              "GITHUB_REPOSITORY":"GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal",
              "GITHUB_WORKFLOW_REF":
              "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/.github/workflows/johto-azalea-approach.yml@"+REF}
        with patch.object(a.ci,"only_ci",return_value=Path("/tmp")):
            with patch.dict(os.environ,good,clear=True):
                self.assertEqual(a.require_regional_environment(),Path("/tmp"))
            for bad in ({"GITHUB_EVENT_NAME":"pull_request"},{"GITHUB_REF":"refs/heads/main"},
                        {"GITHUB_REF":"refs/heads/feature/campanha-unica-preflight"},
                        {"GITHUB_WORKFLOW_REF":"other/.github/workflows/blue-story.yml@"+REF},
                        {"GITHUB_REPOSITORY":"fork/project"}):
                with patch.dict(os.environ,{**good,**bad},clear=True),self.assertRaises(source.SourceError):
                    a.require_regional_environment()

    def test_exact_authored_lower_seam_and_no_duplicate_native_pairs(self):
        self.assertEqual(a.exact_author_seam([ROW]),ROW)
        for rows in ([] , [ROW,ROW], [{**ROW,"from_offset":7}],
                     [{**ROW,"from_id":82,"to_id":109,"from_edge":"East","to_edge":"West"}]):
            with self.assertRaises(source.SourceError):
                a.exact_author_seam(rows)
        ids=[800,801]
        got=[[80,b"W",3,81,b"E",0],[800,b"W",8,801,b"E",0]]
        a.compiled_seam(got,ids)
        for fault in (got[:1],got+[[801,b"W",0,800,b"E",8]],got+[[200,b"W",0,801,b"E",0]]):
            with self.assertRaises(source.SourceError):
                a.compiled_seam(fault,ids)

    def test_slots_never_use_collision_or_nominal_id(self):
        self.assertEqual(a.select_pair({800,801,805},{802,803}),[804,806])
        with self.assertRaises(source.SourceError):
            a.select_pair(set(range(800,999)),set())

    def test_witness_is_native_dry_there_back_at_real_lower_tiles(self):
        cfg={"ids":[800,801],"spawn":[800,12,31],"steps":a.LEGS}
        raw=("JOHTO_AZALEA_APPROACH_RESULT_V1\n"+T+
             "\n800,12,31\n800,0,35,4,801,57,27\n801,49,20\n"
             "801,57,27,6,800,0,35\n800,12,31\n16,15,15,16\n64\n").encode()
        out=a.proof(raw,T,cfg)
        self.assertEqual(out["slowpoke_well_exterior_apron"],[49,20])
        self.assertEqual(out["total_native_step_callbacks"],64)
        for one,two in ((b"49,20",b"49,19"),(b"57,27",b"57,7"),(b"35,4",b"35,8"),
                        (b"16,15,15,16",b"15,16,16,15"),(b"64\n",b"63\n")):
            with self.assertRaises(source.SourceError):
                a.proof(raw.replace(one,two),T,cfg)

    def test_new_workflow_has_no_installer_or_other_branch_trigger(self):
        raw=(a.ci.ROOT/a.WORKFLOW).read_text("utf-8")
        self.assertIn("branches: [feature/johto-azalea-approach-qa]",raw)
        self.assertIn("contents: read",raw)
        self.assertIn("/"+a.RECEIPT,raw)
        self.assertNotIn("pull_request",raw)
        self.assertNotIn("workflow_dispatch",raw)
        self.assertNotIn("windows/source",raw)
        self.assertNotIn("install_game.py",raw)
        self.assertNotIn("blue-story",raw.lower())

    def test_exact_main_compile_only_calls_two_regional_native_functions(self):
        vanilla=b"known test Main preimage"
        with self.assertRaises(source.SourceError):
            a.regional_main(vanilla,True,T)
        with patch.object(a,"MAIN_SHA256",a.o.sha(vanilla)):
            compile=a.regional_main(vanilla,True,T).decode()
            game=a.regional_main(vanilla,False,T).decode()
        for mode in (compile,game):
            self.assertIn("$DEBUG = false",mode)
            self.assertIn("PLUGINS_LOADING",mode)
            self.assertIn("prepend(JohtoAzaleaNoModalPluginErrors)",mode)
            self.assertNotIn("Compiler.main",mode)
            self.assertIn("rescue Exception => error",mode)
        self.assertEqual(compile.count("Compiler.send("),2)
        self.assertIn(a.LOCAL_PBS_CONNECTIONS,compile)
        self.assertIn(a.LOCAL_PBS_METADATA,compile)
        self.assertNotIn("Game.initialize",compile)
        self.assertIn("original_metadata.merge(local_metadata)",compile)
        self.assertIn("JohtoAzaleaApproachNativeCheck.run",game)
        self.assertNotIn("Compiler.send(",game)

    def test_compilation_must_preserve_every_base_dataset_and_nonregional_row(self):
        pre={"map_connections.dat":"old","map_metadata.dat":"old","species.dat":"old"}
        post={**pre,"map_connections.dat":"new","map_metadata.dat":"new",
              Path(a.ci.COMPILED).name:"token",Path(a.PHASE).name:"phase"}
        a.compiler_changes(pre,post)
        for changed in ({**post,"species.dat":"unexpected"},{**post,"misc.dat":"other"},
                        {**post,"map_metadata.dat":"old"}):
            with self.assertRaises(source.SourceError):
                a.compiler_changes(pre,changed)
        n=RubyObject("GameData::MapMetadata",{"@real_name":b"Existing"})
        local={i:RubyObject("GameData::MapMetadata",{"@real_name":name.encode(),
                  "@outdoor_map":True}) for i,name in zip((800,801),a.MAP_NAMES)}
        base_rows=[[1,b"W",3,2,b"E",0]]
        qa_rows=base_rows+[[800,b"W",8,801,b"E",0]]
        a.preserve_native_tables(base_rows,qa_rows,{5:n},{5:n,**local},[800,801])
        with self.assertRaises(source.SourceError):
            a.preserve_native_tables(base_rows,qa_rows,{5:n},local,[800,801])
        with self.assertRaises(source.SourceError):
            a.preserve_native_tables(base_rows,qa_rows[1:],{5:n},{5:n,**local},[800,801])
        pbs=a.regional_pbs([800,801])
        self.assertEqual(pbs[a.LOCAL_PBS_CONNECTIONS],b"800,West,8,801,East,0\n")
        self.assertIn(b"[801]\nName = Azalea Exterior Regional QA",pbs[a.LOCAL_PBS_METADATA])



if __name__=="__main__":
    unittest.main()
