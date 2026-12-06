import json
import unittest

from johto_cue_coverage import audit, checked, HERE, CATALOG, PLAN


class JohtoCueCoverage(unittest.TestCase):
    def test_75_ids_and_no_publication(self):
        a=checked()
        self.assertEqual((a["indexed"],a["opening_refs"],a["additional_cue_refs"],a["named_recordings"]),(75,6,41,15))
        self.assertEqual((len(a["pending_identity"]),len(a["pending_variant"])),(16,11))
        self.assertEqual(a["intentional_silence"],[1025])
        self.assertFalse(a["game_launched"])
        self.assertEqual(a["assets_included"],0)

    def test_renumbered_or_reassigned_cues_fail(self):
        plan=(HERE/PLAN).read_bytes()
        c=json.loads((HERE/CATALOG).read_bytes())
        c["maps"][0]["title"]="Not New Bark Town"
        with self.assertRaisesRegex(ValueError,"different map identity"):
            audit(plan,c)

    def test_edited_cue_manifest_refused(self):
        plan=(HERE/PLAN).read_bytes()
        c=json.loads((HERE/CATALOG).read_bytes())
        with self.assertRaisesRegex(ValueError,"manifest changed"):
            audit(plan+b" ",c)
