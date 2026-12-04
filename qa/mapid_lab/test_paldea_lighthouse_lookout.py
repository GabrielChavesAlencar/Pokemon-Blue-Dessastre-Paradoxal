import unittest
from copy import deepcopy

import paldea_lighthouse_lookout as a03g


class Lookout(unittest.TestCase):
    def setUp(self):
        self.layout,self.pal,self.actor=a03g.inputs()
        self.spec=a03g.kanto.json_read(a03g.kanto.HERE/a03g.SPEC)

    def trace(self,observations,edition="scarlet"):
        return a03g.shadow_trace(observations,edition,self.spec,self.layout,self.pal,self.actor)

    def test_only_strict_prefixes_of_two_versioned_sequences(self):
        for edi in a03g.VERSIONS:
            expected=a03g.expect(edi)
            for size in range(5):
                with self.subTest(edi=edi,size=size):
                    proof=self.trace(expected[:size],edi)
                    self.assertEqual(proof["matched_observations"],size)
                    self.assertEqual(proof["matched_entire_source_model"],size==4)
                    self.assertFalse(proof["runtime_north_road_allowed"])
                    self.assertFalse(proof["native_scene_observed"])
                    self.assertEqual([proof[k] for k in
                        ("sprites_written","active_events","active_transfers","save_writes")],[0,0,0,0])

    def test_ordering_and_replay(self):
        a,b,c,d=a03g.expect("scarlet")
        for attempt in ((b,), (a,c), (a,b,d), (a,b,c,c), (a,b,c,d,d)):
            with self.subTest(attempt=[r["role"] for r in attempt]):
                with self.assertRaises(ValueError):
                    self.trace(attempt)

    def test_no_wrong_actor_edition_original_map_or_teleport(self):
        a,b,c,d=a03g.expect("scarlet")
        proposals=[
            (dict(a,partner="MIRAIDON"),b,c,d),
            (dict(a,observable="A04r_native_nemona_win"),b,c,d),
            (a,dict(b,arrived=[8002,16,6,8]),c,d),
            (a,dict(b,owner="npc_teleport"),c,d),
            (a,b,dict(c,actor="ARVEN"),d),
            (a,b,dict(c,sprite_sha256="0"*64),d),
            (a,b,dict(c,topic="treasure_hunt"),d),
            (a,b,dict(c,player_interaction=[8030,15,1,2]),d),
            (a,b,c,dict(d,arrived=[8012,23,20,2])),
            (a,b,c,dict(d,force_open_road=True)),
        ]
        for candidate in proposals:
            with self.assertRaisesRegex(ValueError,"unexpected source observation"):
                self.trace(candidate)

    def test_scene_cannot_consume_another_sprite_or_existing_save_flag(self):
        actor=deepcopy(self.actor)
        actor["assets"][0]["path"]="Graphics/Characters/NPC_SV_Carmine.png"
        with self.assertRaisesRegex(ValueError,"exact Nemona"):
            a03g.shadow_trace((),"scarlet",self.spec,self.layout,self.pal,actor)
        self.spec["accepts_existing_saves_as_proof"]=True
        with self.assertRaisesRegex(ValueError,"activation intended"):
            self.trace(())


if __name__=="__main__":
    unittest.main()
