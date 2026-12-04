import unittest
from un02_bianca_mount import verify_snapshot, touch, CANDIDATE_ID
from build_johto_events import ruby

class BiancaStageGuard(unittest.TestCase):
    def setUp(self):
        self.index=dict.fromkeys(range(1,208))
        self.ids=set(self.index)

    def test_accepts_only_free_test_candidate(self):
        verify_snapshot(self.index,self.ids,set(range(4000,4078)),{1,2})

    def test_rejects_integrated_or_orphan_file(self):
        with self.assertRaisesRegex(ValueError,"index/files mismatch"):
            verify_snapshot(self.index,self.ids | {CANDIDATE_ID},set(),set())
        expanded=dict.fromkeys(range(1,991))
        with self.assertRaisesRegex(ValueError,"integrated profile refused"):
            verify_snapshot(expanded,set(expanded),set(),set())

    def test_rejects_indexed_collision(self):
        occupied={i:None for i in range(1,207)}
        occupied[CANDIDATE_ID]=None
        with self.assertRaisesRegex(ValueError,"physically occupied"):
            verify_snapshot(occupied,set(occupied),set(),set())

    def test_rejects_reserved_and_referenced_id(self):
        with self.assertRaisesRegex(ValueError,"already reserved"):
            verify_snapshot(self.index,self.ids,{CANDIDATE_ID},set())
        with self.assertRaisesRegex(ValueError,"already referenced"):
            verify_snapshot(self.index,self.ids,set(),{CANDIDATE_ID})

    def test_uses_standard_player_touch_code_and_never_overwrites(self):
        w=ruby("RPG::Map",events={})
        n=touch(w,(4,16),CANDIDATE_ID,(7,9),8)
        p=w.attrs["@events"][n].attrs["@pages"][0]
        self.assertEqual(p.attrs["@trigger"],1)
        cmd=p.attrs["@list"][0].attrs
        self.assertEqual((cmd["@code"],cmd["@parameters"]),(201,[0,CANDIDATE_ID,7,9,8,0]))
        with self.assertRaisesRegex(ValueError,"overlaps"):
            touch(w,(4,16),4002,(1,2),2)
