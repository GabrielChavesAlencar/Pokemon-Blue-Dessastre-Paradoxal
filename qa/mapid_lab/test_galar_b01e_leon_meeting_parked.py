"""Ensure the native draft itself matches the already verified source trace."""
import json
from pathlib import Path
import unittest
import galar_b01e_leon_meeting_native as native

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


class ParkedMeetingTest(unittest.TestCase):
    def test_ruby_step_strings_match_source_plan(self):
        plan = json.loads((HERE/"galar_b01e_leon_meeting_plan.json").read_bytes())
        rb = (HERE/"galar_b01e_leon_meeting_native.rb").read_text("utf-8")
        for row in plan["segments"]:
            self.assertIn(f'{row["key"].upper()} = "{row["dirs"]}".freeze',rb)
            self.assertIn(f'walk({row["key"].upper()},' + json.dumps([row["id"],*row["end"]],separators=(",",":")) + ")",rb)
        self.assertIn("[7012,7021,7022,7023,7024].none?",rb)
        self.assertIn('File.binwrite(TOWN,initial_bytes)',rb)
        self.assertIn('File.binwrite(GRAPH,original_graph)',rb)
        self.assertIn('Dir.empty?(saves)',rb)
        self.assertEqual(native.SCENARIOS,"7000,7011,7001,7011,7000,172,4,1,2,0")

    def test_parked_predecessor_and_mount_scope(self):
        win = ROOT/"docs/galar/qa/B01E_LEON_MEETING_WINDOWS_DRAFT.yml"
        wf = win.read_text("utf-8")
        plan = json.loads((HERE/"galar_b01e_leon_meeting_plan.json").read_bytes())
        for value in plan["predecessor"].values():
            self.assertIn(str(value),wf)
        self.assertIn(native.BRANCH,wf)
        self.assertFalse((ROOT/".github/workflows/mapid-lab-galar-b01e-leon-meeting-native.yml").exists())
        self.assertEqual(set(native.IDS),{7000,7011,7001})
