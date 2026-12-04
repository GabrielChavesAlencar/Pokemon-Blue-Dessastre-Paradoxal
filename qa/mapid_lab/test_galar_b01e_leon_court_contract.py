from dataclasses import replace
import unittest
import galar_b01e_leon_court_contract as court


class LeonCourtTests(unittest.TestCase):
    def setUp(self):
        self.profile = court.ProfileFixture("anon-galar-a",(("PIKACHU",8),),())
        self.meeting = court.ArrivalFixture(court.FIXTURE_ENV,self.profile.profile,court.PHASE,
            (7000,7011,7001,7011,7000),court.MEETING,7001,court.COURT)

    def invite(self,profile=None,arrival=None,site=court.COURT,choice="GROOKEY",yes=True):
        return court.fixture_offer(self.profile if profile is None else profile,
                                   self.meeting if arrival is None else arrival,
                                   site,choice,confirmed=yes)

    def test_exact_owned_and_inactive_court(self):
        self.assertEqual(court.check_candidate(),(7000,27,19))

    def test_all_choices_preserve_existing_team_and_add_exactly_one_receipt(self):
        for choice in sorted(court.CHOICES):
            reason,after = self.invite(choice=choice)
            self.assertEqual(reason,"granted_fixture_only")
            self.assertEqual(after.party,(("PIKACHU",8),(choice,5)))
            self.assertEqual(after.receipts,(court.InitialReceipt(self.profile.profile,court.OFFER_SLOT,choice,1),))
            self.assertEqual(self.invite(profile=after,choice="SOBBLE"),("already_granted",after))
        self.assertEqual(self.profile.party,(("PIKACHU",8),))
        self.assertEqual(self.profile.receipts,())

    def test_wrong_receipt_wrong_order_and_other_profile_leave_state_unmodified(self):
        for field,value in (("witness_scope","production"),("profile","anon-galar-b"),
                            ("phase","random"),("visits",(7000,7001,7000)),("meeting","only_arrived"),
                            ("meeting_map",7023),("local_return",(7000,8,12))):
            m = replace(self.meeting,**{field:value})
            self.assertEqual(self.invite(arrival=m),("missing_ordered_leon_meeting_and_return",self.profile))
        self.assertEqual(court.fixture_offer(self.profile,None,court.COURT,"GROOKEY",confirmed=True),
                         ("missing_ordered_leon_meeting_and_return",self.profile))

    def test_wrong_site_decline_unsupported_and_full_party_do_not_grant(self):
        self.assertEqual(self.invite(site=(7000,8,12)),("wrong_site",self.profile))
        self.assertEqual(self.invite(yes=False),("not_confirmed",self.profile))
        self.assertEqual(self.invite(choice="WOOLOO"),("not_confirmed",self.profile))
        self.assertEqual(self.invite(yes=1),("not_confirmed",self.profile))
        other = replace(self.profile,campaign="kalos")
        self.assertEqual(self.invite(profile=other),("wrong_campaign",other))
        full = replace(self.profile,party=tuple((f"MON{i}",i+5) for i in range(6)))
        self.assertEqual(self.invite(profile=full),("party_full",full))
        forged = replace(self.profile,receipts=(court.InitialReceipt("anon-galar-b",court.OFFER_SLOT,"GROOKEY",1),))
        self.assertEqual(self.invite(profile=forged),("unverified_slot_receipt",forged))
