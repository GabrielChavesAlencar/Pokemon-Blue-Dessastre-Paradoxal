from copy import deepcopy
import unittest
import galar_hero_pair_contract as heroes

SUMMIT = "energy_plant_summit"
CAMPAIGN = "galar.heroes.campaign"
RETURN = "galar.heroes.post_league"


class GalarHeroPairTests(unittest.TestCase):
    def test_planning_only_reserved_and_zero_activation(self):
        doc = heroes.read("galar_hero_pair_plan.json")
        ledger = heroes.read("extended_registry.json")
        candidate = heroes.read("galar_lab_candidate.json")
        self.assertEqual(heroes.verify(doc,ledger,candidate),2)
        for field,value in (("active_encounters",1),("new_ids",1),("publication",True)):
            with self.subTest(field=field),self.assertRaises(ValueError):
                heroes.verify(dict(doc,**{field:value}),ledger,candidate)
        drift = deepcopy(ledger)
        drift["maps"]["galar:test:unapproved"] = {"id":7035}
        with self.assertRaises(ValueError):
            heroes.verify(doc,drift,candidate)

    def test_first_variant_choices_remain_opposite(self):
        for choice,first in (("sword","ZACIAN"),("shield","ZAMAZENTA")):
            self.assertEqual(heroes.fixture_opportunity(choice,"campaign",site=SUMMIT,darkest_day=True),first)
        self.assertIsNone(heroes.fixture_opportunity("both","campaign",site=SUMMIT,darkest_day=True))
        self.assertIsNone(heroes.fixture_opportunity("sword","campaign",site=SUMMIT))
        self.assertIsNone(heroes.fixture_opportunity("sword","campaign",site="early_weald",darkest_day=True))

    def test_other_is_a_distinct_slot_with_exact_title_and_same_site(self):
        for choice,second in (("sword","ZAMAZENTA"),("shield","ZACIAN")):
            opt = dict(site=SUMMIT,darkest_day=True,local_final=heroes.PROOF.copy(),
                       epilogue_return=True,completed=frozenset({CAMPAIGN}))
            self.assertEqual(heroes.fixture_opportunity(choice,"post_league",**opt),second)
            for key,bad in (("site","deep_altar"),("darkest_day",False),
                            ("epilogue_return",False),("completed",frozenset()),
                            ("completed",frozenset({CAMPAIGN,RETURN})),
                            ("local_final",None)):
                with self.subTest(key=key,bad=bad):
                    self.assertIsNone(heroes.fixture_opportunity(choice,"post_league",**(opt|{key:bad})))
            for key,value in (("region","kanto"),("battle","wyndon_rematch"),
                              ("map_identity","galar:swsh:energy_plant"),("result","loss"),
                              ("title","none")):
                wrong = dict(opt["local_final"],**{key:value})
                self.assertIsNone(heroes.fixture_opportunity(choice,"post_league",**(opt|{"local_final":wrong})))
            self.assertIsNone(heroes.fixture_opportunity(choice,"campaign",site=SUMMIT,darkest_day=True,
                                                        completed=frozenset({CAMPAIGN})))
