from pathlib import Path
import sys
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_laverre_factory_dock_windows','qa/kalos_fossil_windows','scripts/regions')]
import laverre_factory_dock_case as c

class LaverreFactoryDockProof(unittest.TestCase):
    def test_aliases_exclude_stock_and_compiled_refs(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,['Map002.rxdata','Map005.rxdata','Map010.rxdata'],{1,3,7,8,9}),
            {c.YARD:4,c.FLOOR:6})
        with self.assertRaises(ValueError): c.aliases(index,['Map002.rxdata'],set())

    def test_original_floor_gate_and_limited_layout(self):
        self.assertEqual(c.SCOPE,('FABRICA_POKEBOLAS_PATIO','FABRICA_POKEBOLAS_PRODUCAO'))
        lay=c.w.opening_layouts(ball_factory_mode=True)
        self.assertEqual(lay[c.YARD]['links'][c.FLOOR]['trigger'],[14,9])
        self.assertEqual(lay[c.FLOOR]['links'][c.YARD]['trigger'],[15,20])
        self.assertEqual(c.factory.GATES[c.YARD,c.FLOOR][0],"factory")
        self.assertEqual(c.factory.ACTIONS[c.FLOOR][-1],(3405,(13,17),"PAINEL_PRODUCAO","floor_status"))
        self.assertEqual(c.factory.GATES[c.FLOOR,"FABRICA_POKEBOLAS_COMANDO"][0],"office")
        self.assertNotIn("FABRICA_POKEBOLAS_COMANDO",c.SCOPE)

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
        for part in [b"module KalosLaverreFactoryDockWindowsProof",b"def self.fly_disabled?(route)",
                     b"BlueKalosBallFactory.factory_blocked",b"module LoaderWitness",b"module SceneWitness",b"factory.office_open?"]:
            self.assertIn(part,harness)
        self.assertIn(c.PROOF.encode("ascii"),harness)

    def test_only_exact_generated_dock_pbs_is_selected(self):
        types,trainers=c.factory.PBS_NAMES
        typebody=b"[BLUE_KALOS_FACTORY_GRUNT_M]\nName = Recruta Flare\nGender = Male\nBaseMoney = 40\n"
        dock=b"[BLUE_KALOS_FACTORY_GRUNT_M,Doca,0]\nLoseText = A opera\xc3\xa7\xc3\xa3o falhou.\nPokemon = TOXICROAK,37\n"
        extras=b"[BLUE_KALOS_FACTORY_GRUNT_M,Esteira,0]\nPokemon = MIGHTYENA,36\n"
        candidate={types:typebody+b"[OTHER]\nGender = Female\n",trainers:extras+dock}
        with patch.object(c.factory,"fragments",return_value=candidate):
            self.assertEqual(c.dock_pbs(Path(".")),{types:typebody,trainers:dock})
            candidate[trainers]=extras+dock+dock
            with self.assertRaises(ValueError): c.dock_pbs(Path("."))
        self.assertEqual(c.factory.ACTIONS[c.FLOOR][0],(3401,(6,15),"FLARE_DOCA","battle(:dock)"))
