"""Independent edition baselines, wrong clocks/contexts/actors and exact chronology."""
import itertools
import json
import unittest

import paldea_a13g_quaking_earth as q
import paldea_a13f_south_four_cascade as south

PAIR={
    q.Edition.SCARLET:(q.Titan.GREAT_TUSK,q.Mount.KORAIDON),
    q.Edition.VIOLET:(q.Titan.IRON_TREADS,q.Mount.MIRAIDON),
}
SOUTH_SHA="205e7dd38d2a731dd09a2b717541618de0154a408fc69b16061de170f73b88f8"
P=q.Phase
C=q.Context
E=q.Evidence


def transcript(edition):
    t,m=PAIR[edition]
    return (
        q.Receipt(C.ASADO_FIRST,E.RETREAT_WITNESSED,t),
        q.Receipt(C.ASADO_FOLLOW,E.RELOCATION_WITNESSED,t),
        q.Receipt(C.ASADO_SECOND,E.SECOND_TEAM_VICTORY,t),
        q.Receipt(C.LAIR_HERB,E.SOUR_HERBA_MYSTICA),
        q.Receipt(C.LAIR_MEAL,E.GLIDE_RECOGNIZED,mount=m),
    )


def fold(init, receipts):
    state=init
    for r in receipts:
        state=q.apply(state,r)
    return state


class QuakingEarth(unittest.TestCase):
    def test_identical_order_but_distinct_editions(self):
        for edition in PAIR:
            with self.subTest(edition=edition):
                initial=q.State(edition)
                receipts=transcript(edition)
                for length in range(6):
                    out=fold(initial,receipts[:length])
                    self.assertIs(out.phase,P(length))
                    self.assertEqual(q.vanilla_provenance_complete(out),length==5)

    def test_exact_order_for_both_editions(self):
        for edition in PAIR:
            items=transcript(edition)
            ok=[order for order in itertools.permutations(items)
                if q.vanilla_provenance_complete(fold(q.State(edition),order))]
            self.assertEqual(ok,[items])

    def test_half_variant_mix_at_each_stage_never_advances(self):
        for edition in PAIR:
            other=next(ed for ed in PAIR if ed is not edition)
            s=q.State(edition)
            own=transcript(edition)
            mixed=transcript(other)
            for i in range(3):
                active=fold(s,own[:i])
                self.assertIs(q.apply(active,mixed[i]),active)
            before_meal=fold(s,own[:4])
            self.assertIs(q.apply(before_meal,mixed[4]),before_meal)

    def test_wrong_context_even_if_receipt_name_right(self):
        t=transcript(q.Edition.SCARLET)
        for i,r in enumerate(t):
            s=fold(q.State(q.Edition.SCARLET),t[:i])
            for context in set(C)-{r.context}:
                self.assertIs(q.apply(s,q.Receipt(context,r.evidence,r.titan,r.mount)),s)

    def test_first_fight_does_not_finish_and_lost_second_does_not_unlock(self):
        t=transcript(q.Edition.VIOLET)
        start=q.State(q.Edition.VIOLET)
        self.assertIs(q.apply(start,q.Receipt(C.ASADO_FIRST,E.SECOND_TEAM_VICTORY,q.Titan.IRON_TREADS)),start)
        s=fold(start,t[:2])
        for outcome in (E.DEFEAT,E.BATTLE_UNVERIFIED,E.RETREAT_WITNESSED):
            self.assertIs(q.apply(s,q.Receipt(C.ASADO_SECOND,outcome,q.Titan.IRON_TREADS)),s)
        self.assertIs(s.phase,P.RELOCATED_TITAN)

    def test_wrong_herb_meal_and_rematch_are_not_an_unlock(self):
        edition=q.Edition.SCARLET
        t=transcript(edition)
        s=fold(q.State(edition),t[:3])
        self.assertIs(q.apply(s,q.Receipt(C.LAIR_HERB,E.WRONG_HERB)),s)
        self.assertIs(q.apply(s,q.Receipt(C.LAIR_HERB,E.SOUR_HERBA_MYSTICA,q.Titan.GREAT_TUSK)),s)
        s=q.apply(s,t[3])
        self.assertIs(q.apply(s,q.Receipt(C.LAIR_MEAL,E.MEAL_ONLY,mount=q.Mount.KORAIDON)),s)
        self.assertIs(q.apply(s,q.Receipt(C.REMATCH,E.GLIDE_RECOGNIZED,mount=q.Mount.KORAIDON)),s)
        self.assertFalse(q.vanilla_provenance_complete(s))

    def test_receipts_are_idempotent_and_no_replayed_credit(self):
        for ed in PAIR:
            s=q.State(ed)
            t=transcript(ed)
            for r in t:
                s=q.apply(s,r)
                self.assertIs(q.apply(s,r),s)
            self.assertIs(fold(s,t),s)

    def test_no_runtime_action_and_prior_landscape_pinned(self):
        baseline=south.proof()
        self.assertEqual(baseline["geometry_sha256"],SOUTH_SHA)
        self.assertEqual((baseline["allocations"],baseline["events"],baseline["transfers"]),(0,0,0))
        with self.assertRaises(TypeError):
            q.State("both")
        self.assertFalse(q.vanilla_provenance_complete(q.State(q.Edition.SCARLET)))


if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(QuakingEarth))
    if not result.wasSuccessful() or result.testsRun!=8:
        raise SystemExit(1)
    print("MAPID_PALDEA_A13G_ASADO_QUAKING_EARTH_SOURCE_OK "+json.dumps(
        {"original_editions":2,"steps_each":5,"permutations_tested":240,"accepted_sequences":2,
         "wrong_edition_blocks":True,"first_retreat_distinct_from_second_victory":True,
         "glide_observed_not_granted":True,"unified_regional_story_enabled":False,
         "actors_installed":0,"transfers":0,"allocated_ids":0,"runtime":False},sort_keys=True))
