"""Synthetic oracle for the proposed integration contract, not real index evidence."""
import unittest
from un01_qa_agent_candidate import verify_candidate

def door(src,event,dst,x):
    return {"source":src,"event":event,"destination":dst,"threshold":[x,0],"arrival":[x,1]}

class IntegrationCandidateTests(unittest.TestCase):
    def setUp(self):
        self.baseline={i:[i] for i in set(range(1,984))|set(range(4000,4007))}
        self.candidate={**self.baseline,4047:[4047],4078:[4078]}
        self.original=[door(x,j,y,j) for j,(x,y) in enumerate(
            [(a,b) for a in range(4000,4007) for b in range(4000,4007) if abs(a-b)==1],1)]
        self.added=[door(4002,41,4078,4), door(4078,42,4002,5),door(4005,43,4047,15),door(4047,44,4005,18)]
    def check(self):
        return verify_candidate(self.baseline,self.candidate,original_doors=self.original,
                 candidate_doors=self.original+self.added,nb_name="Nuvema",nc_name="Nuvema")
    def test_exact_baseline_and_both_reciprocal_pairs(self):
        self.assertEqual(self.check()["legacy_doors_unchanged"],12)
    def test_reject_old_entry_change(self):
        self.candidate[4002]=["changed"]
        with self.assertRaises(ValueError):
            self.check()
    def test_reject_broken_return(self):
        self.added[-1]["destination"]=4002
        with self.assertRaises(ValueError):
            self.check()
    def test_reject_trigger_arrival_overlap(self):
        self.added[-1]["arrival"]=self.added[-2]["threshold"]
        with self.assertRaises(ValueError):
            self.check()
