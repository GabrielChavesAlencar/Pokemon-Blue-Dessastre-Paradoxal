"""Run with synthetic rows; never fetch an installer or inspect runtime bytes."""
import contextlib
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"qa/kalos_r12_corridor"))
import physical_991_mismatch_diagnostic as d

R="0"*40
D="e"*64
ROW={"size":5,"sha256":D}
BGM="MAPID_HOENN_AUTHORED_BGM_STAGED maps=195/211 source_cues=195 tracks=37/37 littleroot=1 route101=1 generated_maps=0"
PR="MAPID_SETUP_PHYSICAL_PORTABLE_READY maps=991 connections=110 receipt_sha256="+D

def doc(rows):
    return d.wire({"schema":"blue-mapid-lab-deployment-v1","revision":R,"files":rows})

class Diagnostic(unittest.TestCase):
    def test_only_allowlisted_whole_lines(self):
        self.assertEqual(d.stdout_witness([BGM,PR,"bad path secret"]),((195,195,37,1,1),D))
        self.assertEqual(d.stdout_witness(["prefix "+BGM, BGM.replace("37/37", "98/37"),PR+" suffix"]),((),""))
        self.assertEqual(d.stdout_witness([BGM,BGM,PR,PR]),((),""))

    def test_manifest_domains_separate_plugin_audio_and_map(self):
        initial = {"Audio/BGM/BLUE_HOENN_Littleroot.ogg":ROW,"Data/Map5042.rxdata":ROW,"Data/PluginScripts.rxdata":ROW}
        old = dict((r[0],r[1:]) for r in d.summarize_manifest(doc(initial),R))
        changed = dict(initial)
        changed["Audio/BGM/BLUE_HOENN_Littleroot.ogg"]={"size":5,"sha256":"f"*64}
        new = dict((r[0],r[1:]) for r in d.summarize_manifest(doc(changed),R))
        self.assertEqual(new.keys(),{"hoenn_bgm","maps","pluginscripts_rxdata"})
        self.assertEqual(new["maps"],old["maps"])
        self.assertNotEqual(new["hoenn_bgm"],old["hoenn_bgm"])

    def test_private_paths_and_noncanonical_documents_refused(self):
        for rows in ({"../secret":ROW},{"A":ROW,"a":ROW},{"x":dict(ROW,size=True)}):
            with self.assertRaises(ValueError):
                d.summarize_manifest(doc(rows),R)
        with self.assertRaises(ValueError):
            d.summarize_manifest(doc({"Secret":ROW})+b" ",R)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            d.emit_untrusted(doc({"Graphics/private filename.png":ROW}),R,[PR,"FAKE_USER_PATH"])
        self.assertNotIn("private filename",output.getvalue())
        self.assertNotIn("FAKE_USER_PATH",output.getvalue())
        self.assertIn("trusted=0",output.getvalue())

if __name__=="__main__":
    unittest.main()
