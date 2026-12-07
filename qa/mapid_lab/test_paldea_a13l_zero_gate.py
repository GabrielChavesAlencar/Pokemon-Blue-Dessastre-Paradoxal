import itertools
import json
import unittest

import paldea_a13l_zero_gate as z
import paldea_a13k_west_one_turbine_ridge as ridge
import paldea_variant_pair_source as variants

S=z.Source
F=z.Signal
LOCAL=z.Scope.PALDEA_BASE_GAME
A=z.Arc
RIDGE_SHA="dd88e98e016d7341a1581d09bfd771a8ea57b5ea7bda0e9785ff0d95ed6fc466"
LEAGUE=z.Receipt(LOCAL,S.LEAGUE,F.LOCAL_LEAGUE_CLEARED)
CLOSE={
    A.VICTORY:z.Receipt(LOCAL,S.VICTORY_CLOSE,F.VICTORY_END_CARD),
    A.LEGENDS:z.Receipt(LOCAL,S.LEGENDS_CLOSE,F.LEGENDS_END_CARD),
    A.STARFALL:z.Receipt(LOCAL,S.STARFALL_CLOSE,F.STARFALL_END_CARD),
}
TITANS=tuple(z.Receipt(LOCAL,S.TITAN,F.TITAN_SCENE_COMPLETE,t) for t in z.Titan)
SQUADS=tuple(z.Receipt(LOCAL,S.SQUAD,F.SQUAD_SCENE_COMPLETE,s) for s in z.Squad)
CALL=z.Receipt(LOCAL,S.INVITATION,F.INVITATION_WITNESSED)
GATE=z.Receipt(LOCAL,S.ZERO_GATE,F.THE_WAY_HOME_OPENS_AT_GATE)


def play(receipts,ledger=None):
    out=ledger if ledger is not None else z.Ledger()
    for r in receipts:
        out=z.apply(out,r)
    return out


class ZeroGateSource(unittest.TestCase):
    def test_three_arcs_required_before_invitation(self):
        base=play((LEAGUE,*TITANS,*SQUADS))
        for n in (0,1,2):
            for arcs in itertools.combinations(A,n):
                incomplete=play((CLOSE[a] for a in arcs),base)
                self.assertIs(z.apply(incomplete,CALL),incomplete)
                self.assertIs(z.apply(incomplete,GATE),incomplete)
                fixture=variants.ProofFixture(arcs=z.verified_arc_tokens(incomplete))
                self.assertFalse(variants.evaluate(variants.local_inputs(),fixture)["way_home_can_start"])
        self.assertFalse(base.arcs)

    def test_all_arc_orders_and_gate_boundary(self):
        base=play((LEAGUE,*TITANS,*SQUADS))
        for arcs in itertools.permutations(A):
            finished=play((CLOSE[a] for a in arcs),base)
            self.assertEqual(z.verified_arc_tokens(finished),variants.ARCS)
            fixture=variants.ProofFixture(arcs=z.verified_arc_tokens(finished))
            potential=variants.evaluate(variants.local_inputs(),fixture)
            self.assertTrue(potential["way_home_can_start"])
            self.assertFalse(potential["original_area_zero_second_can_be_considered"])
            self.assertFalse(finished.invitation or finished.opening_seen)
            self.assertIs(z.apply(finished,GATE),finished)
            called=z.apply(finished,CALL)
            self.assertTrue(called.invitation)
            self.assertFalse(called.opening_seen)
            self.assertTrue(z.apply(called,GATE).opening_seen)

    def test_league_before_victory_finale(self):
        empty=z.Ledger()
        self.assertIs(z.apply(empty,CLOSE[A.VICTORY]),empty)
        league=z.apply(empty,LEAGUE)
        self.assertFalse(z.verified_arc_tokens(league))
        self.assertIs(z.apply(league,z.Receipt(LOCAL,S.VICTORY_CLOSE,F.BATTLE_WON_UNVERIFIED_CLOSURE)),league)
        self.assertEqual(z.verified_arc_tokens(z.apply(league,CLOSE[A.VICTORY])),{"victory_road"})

    def test_one_missing_or_duplicated_titan_does_not_close_legends(self):
        for missing in TITANS:
            partial=play((*[r for r in TITANS if r!=missing],next(r for r in TITANS if r!=missing)))
            self.assertEqual(len(partial.titans),4)
            self.assertIs(z.apply(partial,CLOSE[A.LEGENDS]),partial)
        full=play(TITANS)
        self.assertFalse(full.arcs)
        self.assertIs(z.apply(full,z.Receipt(LOCAL,S.LEGENDS_CLOSE,F.BATTLE_WON_UNVERIFIED_CLOSURE)),full)

    def test_one_missing_or_duplicated_squad_does_not_close_starfall(self):
        for missing in SQUADS:
            partial=play((*[r for r in SQUADS if r!=missing],next(r for r in SQUADS if r!=missing)))
            self.assertEqual(len(partial.squads),4)
            self.assertIs(z.apply(partial,CLOSE[A.STARFALL]),partial)
        full=play(SQUADS)
        self.assertFalse(full.arcs)
        self.assertIs(z.apply(full,z.Receipt(LOCAL,S.STARFALL_CLOSE,F.BATTLE_WON_UNVERIFIED_CLOSURE)),full)

    def test_out_of_region_dlc_and_postgame_receipts_do_not_mutate(self):
        empty=z.Ledger()
        for scope in set(z.Scope)-{LOCAL}:
            for r in (LEAGUE,*TITANS,*SQUADS,*CLOSE.values(),CALL,GATE):
                self.assertIs(z.apply(empty,z.Receipt(scope,r.source,r.signal,r.identity)),empty)
        self.assertIs(z.apply(empty,z.Receipt(LOCAL,S.SQUAD,F.SQUAD_SCENE_COMPLETE,z.Titan.OPEN_SKY)),empty)
        self.assertIs(z.apply(empty,z.Receipt(LOCAL,S.TITAN,F.TITAN_SCENE_COMPLETE,z.Squad.DARK)),empty)

    def test_call_and_gate_are_distinct_and_replay_has_no_credit(self):
        complete=play((LEAGUE,*TITANS,*SQUADS,*CLOSE.values()))
        self.assertIs(z.apply(complete,z.Receipt(LOCAL,S.ZERO_GATE,F.INVITATION_WITNESSED)),complete)
        called=z.apply(complete,CALL)
        self.assertIs(z.apply(called,CALL),called)
        self.assertIs(z.apply(called,z.Receipt(LOCAL,S.INVITATION,F.THE_WAY_HOME_OPENS_AT_GATE)),called)
        arrived=z.apply(called,GATE)
        self.assertTrue(arrived.opening_seen)
        self.assertIs(play((LEAGUE,*TITANS,*SQUADS,*CLOSE.values(),CALL,GATE),arrived),arrived)

    def test_invalid_manual_ledger_and_prior_landscape_preserved(self):
        with self.assertRaises(ValueError):
            z.Ledger(arcs=frozenset(A))
        with self.assertRaises(ValueError):
            z.Ledger(invitation=True)
        with self.assertRaises(ValueError):
            z.Ledger(opening_seen=True)
        with self.assertRaises(TypeError):
            z.Ledger(titans=set())
        old=ridge.proof()
        self.assertEqual((old["geometry_sha256"],old["transfers"]),(RIDGE_SHA,0))


if __name__=="__main__":
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ZeroGateSource))
    if not r.wasSuccessful() or r.testsRun!=8:
        raise SystemExit(1)
    print("MAPID_PALDEA_A13L_ZERO_GATE_SOURCE_OK "+json.dumps(
        {"distinct_titan_requirements":len(z.Titan),"distinct_squad_requirements":len(z.Squad),
         "separate_arc_receipts":len(A),"arc_orders_verified":6,"incomplete_arc_sets_rejected":7,
         "league_not_a_victory_end_card":True,"call_separate_from_gate_opening":True,
         "transfers":0,"runtime_actors":0,"enabled_story":False,"map_allocations":0},sort_keys=True))
