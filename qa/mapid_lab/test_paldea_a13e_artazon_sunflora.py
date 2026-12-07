import itertools
import json
import unittest

import paldea_a13e_artazon_sunflora as game
import paldea_artazon as art
import paldea_a13d_dalizapa_shelter as dol

C=game.Context
F=game.Phase
O=game.Outcome
LABELS=tuple(f"slot_{i}" for i in range(10))
DOL_SHA="e2305b4dadb7d981993cd4e2f0c5e6743c698af49fe9daa3b856411d6f72776c"
ART_SHA="b35ba5d0d91a7728b3f481cebb85ed592c18fe8a7815f8dc51de2cf507c3b105"


def start(s):
    return game.start_at_lawn(s,C.LAWN_START,ready=True)


def reg(s):
    return game.register(s,C.GYM_REQUEST)


def follow(s,k,where=C.ARTAZON_SEARCH,outcome=O.FOLLOWER_CONFIRMED):
    return game.record_follower(s,where,game.FollowerReceipt(k,outcome))


def back(s):
    return game.return_at_lawn(s,C.LAWN_FINISH,staff_acknowledged=True)


def report(s):
    return game.report_at_gym(s,C.GYM_REPORT)


def collect(s,labels=LABELS):
    for i in labels:
        s=follow(s,i)
    return s


class ArtazonGate(unittest.TestCase):
    def setUp(self):
        self.z=game.State()
        self.active=start(reg(self.z))

    def test_distinct_ten_then_lawn_then_reception(self):
        self.assertEqual(game.REQUIRED_FOLLOWERS,10)
        self.assertIs(self.active.phase,F.SEARCHING)
        full=collect(self.active)
        self.assertIs(full.phase,F.SEARCHING)
        self.assertFalse(game.reception_allows_request(full))
        lawn=back(full)
        self.assertIs(lawn.phase,F.RETURNED_AT_LAWN)
        self.assertFalse(game.reception_allows_request(lawn))
        self.assertTrue(game.reception_allows_request(report(lawn)))

    def test_every_early_lawn_report_refused(self):
        for n in range(10):
            with self.subTest(n=n):
                s=collect(self.active,LABELS[:n])
                self.assertIs(back(s),s)
                self.assertIs(report(s),s)

    def test_duplicate_sighting_or_battle_not_auto_credited(self):
        s=follow(self.active,LABELS[0])
        for _ in range(12):
            self.assertIs(follow(s,LABELS[0]),s)
        for outcome in set(O)-{O.FOLLOWER_CONFIRMED}:
            self.assertIs(follow(s,LABELS[1],outcome=outcome),s)
        self.assertEqual(s.followers,frozenset(LABELS[:1]))

    def test_context_blocks_a_forged_shortcut(self):
        self.assertIs(start(self.z),self.z)
        registration=reg(self.z)
        self.assertIs(game.start_at_lawn(registration,C.OTHER,ready=True),registration)
        self.assertIs(game.start_at_lawn(registration,C.LAWN_START,ready=1),registration)
        self.assertIs(follow(self.active,"some_other_count",C.OTHER),self.active)
        full=collect(self.active)
        self.assertIs(game.return_at_lawn(full,C.GYM_REPORT,staff_acknowledged=True),full)
        self.assertIs(game.return_at_lawn(full,C.LAWN_FINISH,staff_acknowledged=False),full)
        lawn=back(full)
        self.assertIs(game.report_at_gym(lawn,C.LAWN_FINISH),lawn)

    def test_all_five_step_permutations(self):
        accepted=[]
        for order in itertools.permutations((reg,start,collect,back,report)):
            s=self.z
            for f in order:
                s=f(s)
            if game.reception_allows_request(s):
                accepted.append(order)
        self.assertEqual(accepted,[(reg,start,collect,back,report)])

    def test_order_of_distinct_followers_not_assumed(self):
        results={collect(self.active,first+LABELS[4:]) for first in itertools.permutations(LABELS[:4])}
        results.add(collect(self.active,tuple(reversed(LABELS))))
        self.assertEqual(len(results),1)

    def test_replay_identity_and_malformed_receipts(self):
        for label in (None,1,"","t\n","WITH_SPACE ","foo"*12):
            self.assertIs(follow(self.active,label),self.active)
        s=report(back(collect(self.active)))
        self.assertIs(reg(s),s)
        self.assertIs(start(s),s)
        self.assertIs(report(s),s)
        self.assertIs(follow(collect(self.active),"noncanonical_addition").phase,F.SEARCHING)
        self.assertEqual(len(follow(collect(self.active),"noncanonical_addition").followers),10)
        with self.assertRaises(ValueError):
            game.State(F.REPORTED_AT_GYM)

    def test_artazon_original_geometry_and_latest_paldea_unchanged(self):
        g=dol.proof()
        self.assertEqual(g["geometry_sha256"],DOL_SHA)
        p=art.cabo.json_read(art.cabo.HERE/"paldea_artazon_palette_receipt.json")["proof"]
        self.assertEqual(p["map_sha256"],ART_SHA)
        blob=art.cabo.pack({"width":art.W,"height":art.H},1,art.geometry())
        live=art.cabo.loads(blob).attrs
        self.assertEqual(art.cabo.sha(blob),ART_SHA)
        self.assertFalse(live["@events"] or live["@encounter_list"])
        self.assertEqual((p["events"],p["transfers"],p["closed_caps"]),(0,0,1))


if __name__=="__main__":
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ArtazonGate))
    if not r.wasSuccessful() or r.testsRun!=8:
        raise SystemExit(1)
    print("MAPID_PALDEA_A13E_ARTAZON_SUNFLORA_SOURCE_OK "+json.dumps(
        {"required_distinct_followers":game.REQUIRED_FOLLOWERS,"order_permutations":120,
         "accepted_order_count":1,"partial_counts_rejected":10,"lawn_then_separate_reception":True,
         "runtime":False,"actors":0,"new_map_ids":0,"rewards_granted":0},sort_keys=True))
