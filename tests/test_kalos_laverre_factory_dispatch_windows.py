from pathlib import Path
import sys
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_laverre_factory_dispatch_windows','qa/kalos_fossil_windows','scripts/regions')]
import laverre_factory_dispatch_case as c

class LaverreFactoryDispatchProof(unittest.TestCase):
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
        for part in [b"module KalosLaverreFactoryDispatchWindowsProof",b"def self.fly_disabled?(route)",
                     b"BlueKalosBallFactory.#{scope}_blocked",b"def self.blocked_port",b"module LoaderWitness",b"module SceneWitness",b"factory.office_open?"]:
            self.assertIn(part,harness)
        self.assertIn(c.PROOF.encode("ascii"),harness)


    def test_dispatch_uses_exact_generated_pbs_and_excludes_other_foes(self):
        t,p=c.factory.PBS_NAMES
        scoped_type=b"[BLUE_KALOS_FACTORY_GRUNT_F]\nGender = Female\nBaseMoney = 40\n"
        scoped_row=b"[BLUE_KALOS_FACTORY_GRUNT_F,Expedicao,0]\nPokemon = SWALOT,37\n"
        extras=b"[BLUE_KALOS_FACTORY_GRUNT_F,Embalagem,0]\nPokemon = SCRAGGY,36\n"
        candidates={t:scoped_type+b"[OTHER]\nGender = Male\n",p:extras+scoped_row}
        with patch.object(c.factory,"fragments",return_value=candidates):
            self.assertEqual(c.dispatch_pbs(Path(".")),{t:scoped_type,p:scoped_row})
            candidates[p]=extras+scoped_row+scoped_row
            with self.assertRaises(ValueError): c.dispatch_pbs(Path("."))
        self.assertEqual(c.factory.ACTIONS[c.FLOOR][3],(3404,(22,7),"FLARE_EXPEDICAO","battle(:dispatch)"))

    def test_native_office_gate_uses_authored_predicate_and_no_early_warp(self):
        page=c.w.event_page(warp=(21,12,13),touch=True)
        c.factory.gate(page,"office")
        commands=[(cmd.attrs['@code'],cmd.attrs['@indent'],cmd.attrs['@parameters']) for cmd in page.attrs['@list']]
        self.assertEqual(commands[0],(111,0,[12,b'BlueKalosBallFactory.office_open?']))
        self.assertEqual(commands[1][0:2],(201,1))
        self.assertEqual(commands[4],(355,1,[b'BlueKalosBallFactory.office_blocked']))
