"""A04r strict merge of the original town roads with the single nurse."""
from copy import deepcopy
import unittest

import paldea_a04r_los_platos_compound as qa

def prior(kind):
    return qa.cabo.json_read(qa.cabo.HERE/f"paldea_a04r_{kind}_prior_receipt.json")

class PaldeaCompoundTest(unittest.TestCase):
    def maps(self):
        exact=[]
        for role,ae,ac,te,tc,zone in qa.route.roads.FROZEN:
            exact.append(dict(role=role,state="closed",area_one=dict(id=8012,zone=zone,approach=list(ae),cap=list(ac)),
                              los_platos=dict(id=8001,approach=list(te),cap=list(tc))))
        paths=qa.route.roads.plan(dict(marker=qa.route.roads.closed.MARKER,paired_caps=exact,transfers_activated=0,
                                write_files=0,direct_mesagoza_warp=False))
        doors={e["event_id"]:qa.route.roads.event(e) for e in paths if e["source"]==8001}
        nurse=qa.heal.create_nurse()
        def m(events):
            return qa.cabo.serialize(qa.heal.ruby("RPG::Map",width=38,height=30,
                         terrain_proof=b"unchanged",events=events),qa.heal.EVENT_CLASSES)
        return paths,doors,nurse,m

    def test_proves_original_three_transfer_records_and_only_adds_nurse_201(self):
        paths,doors,nurse,m=self.maps()
        merged=qa.merge_town(m(doors),m({201:nurse}),paths)
        final=qa.cabo.loads(merged).attrs
        self.assertEqual(final["@terrain_proof"],b"unchanged")
        self.assertEqual(final["@events"],{**doors,201:nurse})
        for i in (1,2,3):
            self.assertEqual(final["@events"][i],doors[i])

    def test_refuses_overwrite_wrong_sprite_or_unexpected_destination(self):
        paths,doors,nurse,m=self.maps()
        with self.assertRaises(ValueError):
            qa.merge_town(m({**doors,201:nurse}),m({201:nurse}),paths)
        with self.assertRaises(ValueError):
            qa.merge_town(m(doors),m({3:nurse}),paths)
        corrupt=deepcopy(nurse)
        corrupt.attrs["@pages"][0].attrs["@graphic"].attrs["@character_name"]=b"unauthorized"
        with self.assertRaises(ValueError):
            qa.merge_town(m(doors),m({201:corrupt}),paths)
        corrupt=deepcopy(paths)
        next(e for e in corrupt if e["source"]==8001)["destination"]=8002
        with self.assertRaises(ValueError):
            qa.merge_town(m(doors),m({201:nurse}),corrupt)

    def test_proofs_do_not_accept_released_service_or_open_gate(self):
        o,p=prior("road"),prior("nurse")
        qa.accept_proofs(o,p)
        for name in ("external_portals_activated","campaign_advanced","save_files_written"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                qa.accept_proofs({**o,name:1},p)
        with self.assertRaises(ValueError):
            qa.accept_proofs(o,{**p,"altered_wallet_bag_or_respawn":True})

if __name__=="__main__":
    unittest.main()
