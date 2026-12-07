from dataclasses import replace
import itertools
import json
import unittest

import paldea_a13l_zero_gate as z
import test_paldea_a13l_zero_gate as upstream
import paldea_a13m_zero_gate_exterior as exterior
import paldea_a13n_zero_gate_expedition as e

P=e.Place
S=e.Signal
E=e.Edition
G=frozenset((e.Person.PLAYER,e.Person.ARVEN,e.Person.NEMONA,e.Person.PENNY))
EXTERIOR_SHA="34c6f9940021302b655cc0cafd95da6ee1f5efede0df8b15acd99b375f0c74f8"
CARRIERS={E.SCARLET:e.Carrier.KORAIDON,E.VIOLET:e.Carrier.MIRAIDON}


def opening():
    return upstream.play((upstream.LEAGUE,*upstream.TITANS,*upstream.SQUADS,*upstream.CLOSE.values(),
                          upstream.CALL,upstream.GATE))


def exact(ed):
    return (e.Witness(P.INDOOR_REUNION,S.PARTY_PRESENT,G),
            e.Witness(P.ELEVATOR_TO_EXIT,S.REACHED_AFTER_ELEVATOR),
            e.Witness(P.EXIT_PROMPT,S.READY_YES),
            e.Witness(P.LEDGE_BOARDING,S.BOARDING_WITNESSED,G,CARRIERS[ed]),
            e.Witness(P.DEPARTURE_SCENE,S.SCENE_DEPARTURE_WITNESSED,G,CARRIERS[ed]))


def feed(state,receipts):
    for w in receipts:
        state=e.apply(state,w)
    return state


class FirstDescent(unittest.TestCase):
    def test_requires_actual_zero_gate_opening_receipt(self):
        full=opening()
        before_gate=replace(full,opening_seen=False)
        before_call=replace(before_gate,invitation=False)
        for incomplete in (z.Ledger(),before_call,before_gate,None):
            self.assertIsNone(e.audit_opening(incomplete,E.SCARLET))
        with self.assertRaises(ValueError):
            e.Record(before_gate,E.SCARLET)
        self.assertIs(e.audit_opening(full,E.SCARLET).opening,full)

    def test_exact_scene_order_both_editions(self):
        for edition in CARRIERS:
            initial=e.audit_opening(opening(),edition)
            receipts=exact(edition)
            for i in range(len(receipts)+1):
                self.assertIs(feed(initial,receipts[:i]).phase,e.Phase(i))
            valid=[x for x in itertools.permutations(receipts) if e.source_first_departure_seen(feed(initial,x))]
            self.assertEqual(valid,[receipts])

    def test_preserve_wait_on_no_after_lower_exit(self):
        ed=E.VIOLET
        initial=e.audit_opening(opening(),ed)
        receipts=exact(ed)
        before=feed(initial,receipts[:2])
        decline=e.Witness(P.EXIT_PROMPT,S.READY_NO)
        self.assertIs(e.apply(before,decline),before)
        self.assertIs(e.apply(before,receipts[3]),before)
        self.assertTrue(e.source_first_departure_seen(feed(before,(decline,*receipts[2:]))))

    def test_each_missing_human_blocks_reunion_boarding_and_departure(self):
        ed=E.SCARLET
        receipts=exact(ed)
        initial=e.audit_opening(opening(),ed)
        for stage in (0,3,4):
            current=feed(initial,receipts[:stage])
            for member in G:
                self.assertIs(e.apply(current,replace(receipts[stage],people=G-{member})),current)

    def test_opposite_carrier_does_not_substitute(self):
        for ed,carrier in CARRIERS.items():
            other=next(c for c in CARRIERS.values() if c is not carrier)
            initial=e.audit_opening(opening(),ed)
            receipts=exact(ed)
            for stage in (3,4):
                current=feed(initial,receipts[:stage])
                self.assertIs(e.apply(current,replace(receipts[stage],carrier=other)),current)
                self.assertIs(e.apply(current,replace(receipts[stage],carrier=None)),current)

    def test_field_flight_riding_and_postgame_are_not_departure(self):
        initial=e.audit_opening(opening(),E.VIOLET)
        receipts=exact(E.VIOLET)
        for i,w in enumerate(receipts):
            current=feed(initial,receipts[:i])
            for p in (P.EXTERIOR,P.FIELD_MOVEMENT,P.POSTGAME):
                self.assertIs(e.apply(current,replace(w,place=p)),current)
            for s in (S.FIELD_RIDE,S.FIELD_GLIDE):
                self.assertIs(e.apply(current,replace(w,signal=s)),current)

    def test_wrong_actor_types_replays_and_no_other_side_effect(self):
        initial=e.audit_opening(opening(),E.SCARLET)
        receipts=exact(E.SCARLET)
        self.assertIs(e.apply(initial,replace(receipts[0],people=frozenset(("player","arven","nemona","penny")))),initial)
        self.assertIs(e.apply(initial,replace(receipts[0],people=set(G))),initial)
        final=feed(initial,receipts)
        self.assertIs(feed(final,receipts),final)
        self.assertIs(final.opening,initial.opening)
        self.assertFalse(e.source_first_departure_seen(opening()))

    def test_exterior_map_still_sealed(self):
        prior=exterior.proof()
        self.assertEqual(prior["geometry_sha256"],EXTERIOR_SHA)
        self.assertEqual(prior["sealed_caps"],2)
        self.assertFalse(prior["story_or_descent_enabled"])


if __name__=="__main__":
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(FirstDescent))
    if not r.wasSuccessful() or r.testsRun!=8:
        raise SystemExit(1)
    print("MAPID_PALDEA_A13N_ZERO_GATE_EXPEDITION_OK "+json.dumps(
        {"human_party_members":len(G),"edition_carriers_verified":2,"canonical_steps_each":5,
         "source_sequences_tested":240,"accepted_sequences":2,"not_ready_keeps_waiting":True,
         "distinct_from_general_flight_and_landing":True,"events":0,"map_ids":0,"actors_installed":0,
         "runtime":False,"descent_activated":False},sort_keys=True))
