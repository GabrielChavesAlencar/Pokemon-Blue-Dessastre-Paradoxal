from pathlib import Path
import sys
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_laverre_factory_admin_windows','qa/kalos_fossil_windows','scripts/regions')]
import laverre_factory_admin_case as c

class LaverreFactoryAdminProof(unittest.TestCase):
    def test_aliases_exclude_stock_and_compiled_refs(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),
            {c.YARD:4,c.FLOOR:6,c.OFFICE:11})
        with self.assertRaises(ValueError): c.aliases(index,['Map002.rxdata'],set())

    def test_original_floor_gate_and_limited_layout(self):
        self.assertEqual(c.SCOPE,('FABRICA_POKEBOLAS_PATIO','FABRICA_POKEBOLAS_PRODUCAO','FABRICA_POKEBOLAS_COMANDO'))
        lay=c.w.opening_layouts(ball_factory_mode=True)
        self.assertEqual(lay[c.YARD]['links'][c.FLOOR]['trigger'],[14,9])
        self.assertEqual(lay[c.FLOOR]['links'][c.YARD]['trigger'],[15,20])
        self.assertEqual(c.factory.GATES[c.YARD,c.FLOOR][0],"factory")
        self.assertEqual(c.factory.ACTIONS[c.FLOOR][-1],(3405,(13,17),"PAINEL_PRODUCAO","floor_status"))
        self.assertEqual(c.factory.GATES[c.FLOOR,"FABRICA_POKEBOLAS_COMANDO"][0],"office")
        self.assertEqual(lay[c.FLOOR]["links"][c.OFFICE]["trigger"],[15,0])

    def test_native_author_gate_condition_and_refusal_body(self):
        page=c.w.event_page(warp=(21,15,19),touch=True)
        c.factory.gate(page,"factory")
        commands=[(cmd.attrs['@code'],cmd.attrs['@indent'],cmd.attrs['@parameters']) for cmd in page.attrs['@list']]
        self.assertEqual(commands[0],(111,0,[12,b'BlueKalosBallFactory.factory_open?']))
        self.assertEqual(commands[1][0:2],(201,1))
        self.assertEqual(commands[4],(355,1,[b'BlueKalosBallFactory.factory_blocked']))
        self.assertEqual(sum(op==201 for op,_,_ in commands),1)

    def test_exact_sparse_native_harness_preserves_isolation_guards(self):
        harness=c.native_harness()
        for part in [b"module KalosLaverreFactoryAdminWindowsProof",b"def self.fly_disabled?(route)",
                     b"BlueKalosBallFactory.#{scope}_blocked",b"def self.verify_direct",b"module LoaderWitness",b"module SceneWitness",b"factory.office_open?"]:
            self.assertIn(part,harness)
        self.assertIn(c.PROOF.encode("ascii"),harness)


    def test_admin_uses_exact_generated_pbs_and_excludes_other_foes(self):
        t,p=c.factory.PBS_NAMES
        selected_type=b"[BLUE_KALOS_FACTORY_ADMIN]\nGender = Female\nBaseMoney = 80\n"
        selected=b"[BLUE_KALOS_FACTORY_ADMIN,Comando,0]\nPokemon = SCRAGGY,37\nPokemon = HOUNDOOM,38\n"
        extras=b"[BLUE_KALOS_FACTORY_SCIENTIST,Celosia,0]\nPokemon = MANECTRIC,41\n"
        source={t:selected_type+b"[OTHER]\nGender = Male\n",p:extras+selected}
        with patch.object(c.factory,"fragments",return_value=source):
            self.assertEqual(c.admin_pbs(Path(".")),{t:selected_type,p:selected})
            source[p]=extras+selected+selected
            with self.assertRaises(ValueError): c.admin_pbs(Path("."))
        self.assertEqual(c.factory.ACTIONS[c.OFFICE][0],(3401,(12,10),"FLARE_COMANDO","battle(:admin)"))
        self.assertEqual(c.factory.ACTIONS[c.OFFICE][-1],(3404,(12,4),"PRESIDENCIA","president"))

    def test_native_office_gate_uses_authored_predicate_and_no_early_warp(self):
        page=c.w.event_page(warp=(21,12,13),touch=True)
        c.factory.gate(page,"office")
        commands=[(cmd.attrs['@code'],cmd.attrs['@indent'],cmd.attrs['@parameters']) for cmd in page.attrs['@list']]
        self.assertEqual(commands[0],(111,0,[12,b'BlueKalosBallFactory.office_open?']))
        self.assertEqual(commands[1][0:2],(201,1))
        self.assertEqual(commands[4],(355,1,[b'BlueKalosBallFactory.office_blocked']))
