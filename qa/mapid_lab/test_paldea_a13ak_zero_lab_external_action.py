"""Test fixture permutations are not captured gameplay or native evidence."""
import argparse
from dataclasses import replace
from itertools import permutations
import json
from pathlib import Path
import unittest

import paldea_a13aj_lower_shoreline as bank
import paldea_a13ak_zero_lab_external_action as gate
import test_paldea_a13n_zero_gate_expedition as base

BANK_SHA="f9462db91f567820ec3b032984f61d251d9462ee15f4d8a8799e9197937f810e"


def prior(ed):
    c=gate.station
    return (*c.PRIOR,c.FOURTH,c.recovered_voice(ed),c.LAB)


def compare(ed,facts,history=None):
    return gate.compare(base.opening(),ed,base.exact(ed),gate.station.landing.expected_landing(ed),
                        prior(ed) if history is None else history,facts)


class ExternalAction(unittest.TestCase):
    def test_both_editions_one_strict_order_each(self):
        for ed in gate.Edition:
            seq=gate.expected(ed)
            matched=[x for x in permutations(seq) if compare(ed,x).outside_gate_wait_seen]
            self.assertEqual(matched,[seq])
            self.assertEqual(compare(ed,seq),gate.Comparison(6,False,True,True,True))

    def test_existing_station_comparator_remains_required(self):
        ed=gate.Edition.SCARLET
        seq=gate.expected(ed)
        prev=prior(ed)
        for bad in ((),prev[:-1],(*prev[:2],*prev[3:]),(*prev[:4],prev[-1]),True):
            self.assertEqual(compare(ed,seq,bad),gate.Comparison())
        self.assertEqual(gate.compare(),gate.Comparison())

    def test_warning_or_panel_is_not_permission_to_enter(self):
        ed=gate.Edition.VIOLET
        seq=gate.expected(ed)
        self.assertEqual(compare(ed,seq[:1]),gate.Comparison(1,False,False,False,False))
        self.assertEqual(compare(ed,seq[:2]),gate.Comparison(2,False,True,False,False))
        fields=gate.Comparison.__dataclass_fields__
        for key in ("gate_open","permission","entry_allowed","battle_started"):
            self.assertNotIn(key,fields)

    def test_documented_partner_decline_is_not_affirmative(self):
        ed=gate.Edition.SCARLET
        seq=gate.expected(ed)
        self.assertEqual(compare(ed,(*seq[:3],gate.NO_REPLY)),gate.Comparison(3,True,True,False,False))
        self.assertEqual(compare(ed,(*seq[:3],gate.NO_REPLY,*seq[4:])),gate.Comparison())
        matched=compare(ed,(*seq[:3],gate.NO_REPLY,*seq[3:]))
        self.assertTrue(matched.partner_no_reply_seen)
        self.assertTrue(matched.outside_gate_wait_seen)
        for bad in ((*seq[:2],gate.NO_REPLY,*seq[2:]),(*seq[:3],gate.NO_REPLY,gate.NO_REPLY,*seq[3:])):
            self.assertEqual(compare(ed,bad),gate.Comparison())

    def test_wrong_voice_edition_partner_companion_or_types_fail(self):
        a,b=tuple(gate.Edition)
        seq=gate.expected(a)
        other=gate.expected(b)
        fake=(
            (0,replace(seq[0],speaker=other[0].speaker)),
            (2,replace(seq[2],partner=other[2].partner)),
            (2,replace(seq[2],speaker=gate.Person.NEMONA)),
            (3,replace(seq[3],party=gate.GROUP-{gate.Person.PENNY})),
            (4,replace(seq[4],partner=other[4].partner)),
            (5,replace(seq[5],party=set(gate.GROUP))),
        )
        for i,f in fake:
            self.assertEqual(compare(a,(*seq[:i],f,*seq[i+1:])),gate.Comparison())

    def test_wrong_location_station_panel_or_automatic_step_not_action(self):
        ed=gate.Edition.VIOLET
        seq=gate.expected(ed)
        for i,f in ((0,replace(seq[0],place=gate.Place.ZERO_GATE)),
                    (1,replace(seq[1],place=gate.Place.STATION_FOUR)),
                    (1,replace(seq[1],surface=gate.Surface.PARTY_PROMPT))):
            self.assertEqual(compare(ed,(*seq[:i],f,*seq[i+1:])),gate.Comparison())
        self.assertEqual(compare(ed,(seq[0],*seq[2:])),gate.Comparison())

    def test_previous_water_boundary_unchanged(self):
        b,r=bank.proof()
        self.assertEqual(bank.cabo.sha(b),BANK_SHA)
        self.assertEqual((r["blocked_water_tiles"],r["sealed_caps"],r["zero_lab_reference_only"]),(561,2,8056))
        for x in ("water_crossing","lab_gate_built","paired_seam","installed"):
            self.assertFalse(r[x])


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path)
    opt=cli.parse_args()
    t=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ExternalAction))
    if not t.wasSuccessful() or t.testsRun!=7:
        raise SystemExit(1)
    r={"editions":2,"synthetic_confirmative_orderings_checked":1440,"matching_orders":2,"first_panel_cancel_behavior_asserted":False,
       "partner_no_reply_sourced":True,"refusal_alone_does_not_certify_wait":True,"party_members_observed":4,
       "prior_A13ae_required":True,"outside_gate_wait_is_last_source_state":True,"A13aj_geometry_unchanged":BANK_SHA,
       "blocked_water_tiles_preserved":561,"water_crossing_proven":False,"gate_opened":False,
       "rival_encounter":False,"battles_advanced":False,"lab_entrance_authorized":False,"abilities_changed":False,
       "ids_allocated":0,"actors_written":0,"events_written":0,"save_writes":0,"installed":False,
       "fixtures_are_not_native_proof":True}
    if opt.out:
        opt.out.mkdir(parents=True,exist_ok=False)
        (opt.out/"Paldea-A13ak-painel-externo-zero-lab-qa.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PALDEA_A13AK_ZERO_LAB_EXTERNAL_ACTION_OK "+json.dumps(r,sort_keys=True))
