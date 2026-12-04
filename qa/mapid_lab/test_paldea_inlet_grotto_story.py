"""Detached Inlet Grotto chapter-order, version isolation and terrain checks."""
from copy import deepcopy
import os
from pathlib import Path
import unittest

import paldea_inlet_grotto_story as story


class StoryFixture(unittest.TestCase):
    def setUp(self):
        self.recipe=story.cabo.json_read(story.cabo.HERE/story.SPEC)
        self.layout=story.cabo.json_read(story.cabo.HERE/"paldea_inlet_grotto_layout.json")
        self.model=[15 if i in {96,*story.grotto.ROCK} else 0 for i in range(4400)]

    def build(self,edition,count,mask=None,palette=1):
        return story.make_version_fixture(edition,story.fixture_trace(edition,count),
            self.recipe,self.layout,palette,self.model if mask is None else mask)

    def test_both_versions_open_only_after_their_ordered_cue(self):
        for edition in story.GUIDES:
            for count in range(7):
                with self.subTest(edition=edition,count=count):
                    blob, result=self.build(edition,count)
                    expected=["lower"]+["middle"]*(count>=2)+["upper"]*(count>=4)
                    self.assertEqual(result["walkable_chambers"],expected)
                    self.assertEqual(result["rock_tiles_removed"],3*(count>=2)+3*(count>=4))
                    self.assertEqual(result["upper_ledge_eligible_in_model"],count==6)
                    self.assertFalse(result["live_warp_activated"])
                    self.assertFalse(story.cabo.loads(blob).attrs["@events"])

    def test_edition_mixed_or_sequence_skipped_rejected(self):
        violet=story.fixture_trace("violet",4)
        with self.assertRaisesRegex(ValueError,"out-of-order"):
            story.audit_trace("scarlet",violet)
        with self.assertRaisesRegex(ValueError,"out-of-order"):
            story.audit_trace("violet",violet[:2]+violet[3:])
        with self.assertRaisesRegex(ValueError,"out-of-order"):
            story.audit_trace("violet",violet[:2]+violet[1:2])

    def test_wrong_witness_rejected_even_if_rehashed(self):
        trace=story.fixture_trace("scarlet",5)
        row=trace[-1]
        row["observed"]="player_wins_and_gets_mount"
        row["sha256"]=story.seal({k:v for k,v in row.items() if k!="sha256"})
        with self.assertRaisesRegex(ValueError,"out-of-order"):
            story.audit_trace("scarlet",trace)

    def test_rock_footprint_remains_bound_to_authored_grotto(self):
        altered=deepcopy(self.layout)
        altered["story_walls"][0]["span"][0]+=1
        with self.assertRaisesRegex(ValueError,"rock footprint"):
            story.make_version_fixture("scarlet",story.fixture_trace("scarlet",2),
                self.recipe,altered,1,self.model)

    def test_final_source_fixture_does_not_award_anything(self):
        raw,evidence=self.build("violet",6)
        self.assertEqual(raw,self.build("violet",6)[0])
        self.assertEqual(evidence["guide_identity_only"],"MIRAIDON")
        for state in ("native_gameplay_tested","battle_won","party_or_reward_changed",
                      "save_written","live_warp_activated","live_actor_spawned"):
            self.assertFalse(evidence[state])

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_FRLG_ROOT"),"official FRLG extraction not provided")
    def test_exact_original_kanto_masks(self):
        root=Path(os.environ["BLUE_PALDEA_FRLG_ROOT"]).resolve(strict=True)
        _,idx,passage,_=story.cabo.anchor_pallet(lambda rel:story.cabo.read(root,rel),"source",
                                               expected_open_id=8029)
        sealed="a2c49fcd0fa63fc18ac2bd9a021966b569efb035eb66edb2ae578b7e47cce45c"
        once="faa3cb1c83bb1c3239bfbc5d4d02dd7381a1e617a38896669909dce81732db74"
        twice="895a7254b4d78c0426a1d6e0e1fe9d6ac020e3fe39c7ab31f8511ba71c726f1f"
        for edition in story.GUIDES:
            for count,pin in enumerate((sealed,sealed,once,once,twice,twice,twice)):
                _,evidence=self.build(edition,count,passage,idx)
                self.assertEqual(evidence["room_sha256"],pin)


if __name__=="__main__":
    unittest.main()
