from dataclasses import replace
from pathlib import Path
import os
import unittest

from alola_bridge_rescue_rule import Refused
import alola_festival_hau_gate_test as helpers
from alola_festival_ring_binding import (
    BagMoment, HISTORICAL_REWARD, STOCK_RINGS, observe_ring_delivery, verify_stock
)


class RingChecks(unittest.TestCase):
    def setUp(self):
        self.source = helpers.TestFestivalWitness()
        self.source.setUp()
        self.cue = self.source.pre.mark("HALA","crafted_ring_from_borrowed_stone")
        self.owner = object()
        self.before = BagMoment(self.owner,self.source.pre.player,self.source.pre.c,object(),
                                "before", STOCK_RINGS|{"ANOTHERRING"}, (("POTION",2),))
        self.after = replace(self.before,moment="after",quantities=(("POTION",2),(HISTORICAL_REWARD,1)))

    def ready(self):
        self.source.arrive()
        self.source.heal()
        self.source.fight()
        self.source.won()
        self.source.p.approval(self.source.pre.mark("TAPU_KOKO","heard_after_festival_win"))

    def deliver(self,before=None,after=None,cue=None,owner=None):
        return observe_ring_delivery(self.source.p,cue or self.cue,
                                     inventory_owner=owner or self.owner,
                                     before=before or self.before,after=after or self.after)

    def test_stock_pair_and_native_preconditions(self):
        p = Path(os.environ["ALOLA_PINNED_STOCK"])
        items, mechanics = ((p / file).read_bytes() for file in ("items.pbs","mechanics.rb"))
        self.assertEqual(verify_stock(items,mechanics),{
            "reward":"ZPOWERRING","stock_ring_family":["ZPOWERRING","ZRING"],
            "item_blob":"246538802c2cffd8be2630d14cb0539bce421084",
            "rules_blob":"b09b0d5586aa1f7d5aad67bb45de91d5130512d3",
            "installed":False,"native":False})
        for corrupt in ((items+b"\n",mechanics),(items,mechanics+b"\n")):
            with self.assertRaises(Refused):
                verify_stock(*corrupt)

    def test_only_after_approval_and_only_once(self):
        with self.assertRaises(Refused): self.deliver()
        self.ready()
        self.deliver()
        self.assertEqual(self.source.p.stage,"ceremony_completed")
        with self.assertRaises(Refused): self.deliver()

    def test_already_owned_any_flagged_ring_is_not_replaced(self):
        self.ready()
        for key in self.before.flagged_z_rings:
            if key == HISTORICAL_REWARD:
                prior = replace(self.before,quantities=self.after.quantities)
                later = replace(self.after,quantities=(("POTION",2),(key,2)))
            else:
                prior = replace(self.before,quantities=self.before.quantities+((key,1),))
                later = replace(self.after,quantities=self.after.quantities+((key,1),))
            with self.subTest(key=key),self.assertRaises(Refused):
                self.deliver(before=prior,after=later)
        self.assertEqual(self.source.p.stage,"may_offer_z_power_ring")

    def test_wrong_item_count_and_unrelated_edits_do_not_consume_ceremony(self):
        self.ready()
        for journal in (
            (("POTION",2),("ZRING",1)),
            (("POTION",2),(HISTORICAL_REWARD,2)),
            (("POTION",1),(HISTORICAL_REWARD,1)),
            (("POTION",2),(HISTORICAL_REWARD,1),("NORMALIUMZ",1)),
            (("POTION",2),(HISTORICAL_REWARD,True)),
            (("POTION",2),(HISTORICAL_REWARD,1),(HISTORICAL_REWARD,1)),
            self.before.quantities
        ):
            with self.subTest(journal=journal),self.assertRaises(Refused):
                self.deliver(after=replace(self.after,quantities=journal))
        self.deliver()

    def test_receiver_scene_and_bag_transaction_are_bound(self):
        self.ready()
        for field,bad in (("issuer",object()),("campaign",object()),("player",object()),
                          ("transaction",object()),("moment","before"),
                          ("flagged_z_rings",frozenset({HISTORICAL_REWARD}))):
            with self.subTest(field=field),self.assertRaises(Refused):
                self.deliver(after=replace(self.after,**{field:bad}))
        other = object()
        with self.assertRaises(Refused):
            self.deliver(before=replace(self.before,player=other),after=replace(self.after,player=other))
        with self.assertRaises(Refused):
            self.deliver(cue=self.source.pre.mark("KUKUI","crafted_ring_from_borrowed_stone"))
        self.assertEqual(self.source.p.stage,"may_offer_z_power_ring")
