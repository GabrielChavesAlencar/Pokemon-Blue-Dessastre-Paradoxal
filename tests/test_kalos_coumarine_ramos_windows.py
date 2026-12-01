import sys
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_coumarine_ramos_windows','qa/kalos_fossil_windows','scripts/regions')]
import coumarine_ramos_case as c

class CoumarineRamosProof(unittest.TestCase):
    def test_alias_exclusions(self):
        idx={2:None,5:None}
        got=c.aliases(idx,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9})
        self.assertEqual(got,{c.HILL:4,c.GYM:6,c.CANOPY:11})
        with self.assertRaises(ValueError): c.aliases(idx,['Map002.rxdata'],set())

    def test_native_source_sets_rival_gate_at_exact_author_door(self):
        layouts=c.w.opening_layouts(coumarine_gym_mode=True)
        self.assertEqual(layouts[c.HILL]['links'][c.GYM],{'trigger':[28,8],'standing':[28,9],'event':3})
        self.assertEqual(c.gym.GATES[c.HILL,c.GYM][0],'gym')
        self.assertEqual(c.gym.ACTIONS[c.HILL],((2101,(27,10),'KALOS_COUMARINE_RIVAL','rival'),))
        page=c.w.event_page(warp=(4,14,22),touch=True)
        page.attrs['@list'][0].attrs['@parameters'][4]=8
        c.gym.gate(page,'gym')
        self.assertEqual(page.attrs['@trigger'],1)
        self.assertEqual([(p.attrs['@code'],p.attrs['@parameters']) for p in page.attrs['@list']],
          [(111,[12,b'BlueKalosCoumarineGym.gym_open?']),(201,[0,4,14,22,8,0]),(0,[]),(411,[]),
           (355,[b'BlueKalosCoumarineGym.gym_blocked']),(0,[]),(412,[]),(0,[])])

    def test_only_exact_scope_sections_and_duplicate_or_missing_rejected(self):
        source=b"[UNRELATED]\nHidden = 1\n[A,Serena,0]\nPokemon = ABSOL,31\n[B,Calem,1]\nPokemon = BRAIXEN,33\n[C]\nbase = 0\n"
        got=c.scope_sections(source,{"A,Serena,0","B,Calem,1"})
        self.assertEqual(got,b"[A,Serena,0]\nPokemon = ABSOL,31\n[B,Calem,1]\nPokemon = BRAIXEN,33\n")
        self.assertRaises(ValueError,c.scope_sections,source,{"D"})
        self.assertRaises(ValueError,c.scope_sections,source+b"[A,Serena,0]\n",{"A,Serena,0"})

    def test_exact_canopy_door_and_ramos_original_coordinates(self):
        layouts=c.w.opening_layouts(coumarine_gym_mode=True)
        self.assertEqual(layouts[c.GYM]['links'][c.CANOPY],{'trigger':[14,2],'standing':[14,3],'event':2})
        self.assertEqual(c.gym.GATES[c.GYM,c.CANOPY][0],'canopy')
        self.assertIn((2106,(6,4),'KALOS_RAMOS_WEST_LATCH','latch(:west)'),c.gym.ACTIONS[c.GYM])
        self.assertIn((2107,(23,4),'KALOS_RAMOS_EAST_LATCH','latch(:east)'),c.gym.ACTIONS[c.GYM])
        self.assertEqual(c.gym.ACTIONS[c.CANOPY],((2101,(12,5),'KALOS_LEADER_RAMOS','ramos'),))
        self.assertEqual([(m,l) for m,l,*_ in c.gym.RAMOS],[('JUMPLUFF',30),('WEEPINBELL',31),('GOGOAT',34)])
