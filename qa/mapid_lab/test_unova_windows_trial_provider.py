import sys
import tempfile
from pathlib import Path
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"qa/mapid_lab"), str(ROOT/"scripts/regions")]
from physical_prologue_native_stage import append_verified_provider
from qa.mapid_lab.unova_windows_trial_provider import rebind_windows_provider, CURRENT, REBOUND
from qa.mapid_lab.unova_windows_trial_scope import OPTION, baseline


class TestUnovaWindowsTrialProvider(TestCase):
    def test_current_windows_provider_has_only_two_changes(self):
        root=Path.cwd()
        before=baseline(root)
        after=before|{4078}
        with tempfile.TemporaryDirectory() as tmp:
            game=Path(tmp).resolve()
            plug=game/"Plugins/ZZZZ Blue Story and Presentation"
            plug.mkdir(parents=True)
            stage=game/"Data"
            stage.mkdir()
            (stage/"blue-mapid-johto-elm-prologue.rb").write_text("# fixture Elm script",encoding="utf-8")
            start=plug/"RegionStart.rb"
            travel=plug/"RegionTravel.rb"
            start.write_text("# existing start/preserved music controls",encoding="utf-8")
            names=("lab_johto_points","lab_hoenn_points","sinnoh_points","unova_points","kalos_points")
            travel.write_text("".join("  def self."+m+"\n    index.is_a?(Hash) && index.size == 990\n  end\n" for m in names),encoding="utf-8")
            report={"regions":{k:{"spawn":v} for k,v in
                              {"JOHTO":[1002,13,34,2],"HOENN":[2004,25,6,2],"SINNOH":[3000,9,8,2]}.items()}}
            append_verified_provider(game,report,sorted(before),installed=True)
            initial=start.read_bytes()
            old_travel=travel.read_bytes()
            result=rebind_windows_provider(initial,old_travel,before,after,after,opt_in=OPTION)
            self.assertEqual(result,initial.replace(
                b"  IDS = "+str(sorted(before)).encode()+b".freeze",
                b"  IDS = "+str(sorted(after)).encode()+b".freeze",1).replace(CURRENT,REBOUND,1))
            self.assertEqual(start.read_bytes(),initial)
            self.assertEqual(travel.read_bytes(),old_travel)
            with self.assertRaises(ValueError):
                rebind_windows_provider(initial.replace(b"BlueMapIDHoennPhysicalRelease.ready?",b"true",1),
                                        old_travel,before,after,after,opt_in=OPTION)
