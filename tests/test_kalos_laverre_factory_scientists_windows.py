from pathlib import Path
import sys
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ('qa/kalos_laverre_factory_scientists_windows','qa/kalos_fossil_windows','scripts/regions')]
import laverre_factory_scientists_case as c

class LaverreFactoryScientistsProof(unittest.TestCase):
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
        for part in [b"module KalosLaverreFactoryScientistsWindowsProof",b"def self.fly_disabled?(route)",
                     b"BlueKalosBallFactory.#{scope}_blocked",b"def self.verify_direct",b"module LoaderWitness",b"module SceneWitness",b"def pbUpdate(cw=nil)",b"cw.resume",b"factory.office_open?"]:
            self.assertIn(part,harness)
        self.assertIn(c.PROOF.encode("ascii"),harness)


    def test_exact_source_candidate_hunks_are_local_and_reversible(self):
        raw=c.read(c.ROOT,c.HISTORICAL_FACTORY_RUNTIME)
        production=c.read(c.ROOT,"scripts/regions/KalosBallFactory.rb")
        self.assertEqual(c.w.git_blob(raw),c.SOURCE_PAIR_BLOB)
        self.assertNotEqual(c.w.git_blob(production),c.SOURCE_PAIR_BLOB)
        after=c.pair_candidate(raw)
        self.assertNotEqual(after,raw)
        self.assertIn(b'KALOS_FACTORY_FLARE_CELOSIA',after)
        self.assertIn(b'KALOS_FACTORY_FLARE_BRYONY',after)
        self.assertIn(b'current.equal?(registered)',after)
        self.assertIn(b'party.all? { |pokemon| pokemon.is_a?(Pokemon) }',after)
        self.assertIn(b'TrainerBattle.start_core(TRAINERS.fetch(:celosia) + [0], TRAINERS.fetch(:bryony) + [0])',after)
        for before,new in reversed(c.CONTACT_FIX+((c.REGISTRATION_BEFORE,c.REGISTRATION_AFTER),
            (c.REGISTER_BEFORE,c.REGISTER_AFTER),(c.CLEANUP_BEFORE,c.CLEANUP_AFTER))):
            self.assertEqual(after.count(new),1)
            after=after.replace(new,before,1)
        self.assertEqual(after,raw)
        with self.assertRaises(ValueError): c.pair_candidate(raw+b"# changed\n")
        self.assertEqual(c.factory.ACTIONS[c.OFFICE][1:3],(
            (3402,(7,6),"FLARE_CELOSIA","battle(:celosia)"),
            (3403,(17,6),"FLARE_BRYONY","battle(:bryony)")))

    def test_exact_original_serena_and_scientist_fragments_are_required(self):
        t,p=c.factory.PBS_NAMES
        s="BLUE_KALOS_FACTORY_SCIENTIST"
        a="BLUE_KALOS_FACTORY_ALLY_F"
        opponent1=f"[{s},Celosia,0]\nPokemon = MANECTRIC,41\n"
        opponent2=f"[{s},Bryony,0]\nPokemon = LIEPARD,41\n"
        partner=f"[{a},Serena,0]\nPokemon = MEOWSTIC,37\n    Form = 1\n    Gender = Female\nPokemon = ABSOL,37\nPokemon = DELPHOX,39\n"
        extra=f"[{a},Serena,1]\nPokemon = GRENINJA,39\n"
        allowed=(opponent1+opponent2+partner).encode()
        declared=(f"[{s}]\nGender = Female\nBaseMoney = 140\n"+f"[{a}]\nBaseMoney = 0\n").encode()
        fragments={t:declared,p:allowed+extra.encode()}
        with patch.object(c.factory,"fragments",return_value=fragments):
            self.assertEqual(c.pair_pbs(Path(".")),{t:declared,p:allowed})
            fragments[p]=(opponent1+opponent2).encode()
            with self.assertRaises(ValueError): c.pair_pbs(Path("."))

    def test_native_office_gate_uses_authored_predicate_and_no_early_warp(self):
        page=c.w.event_page(warp=(21,12,13),touch=True)
        c.factory.gate(page,"office")
        commands=[(cmd.attrs['@code'],cmd.attrs['@indent'],cmd.attrs['@parameters']) for cmd in page.attrs['@list']]
        self.assertEqual(commands[0],(111,0,[12,b'BlueKalosBallFactory.office_open?']))
        self.assertEqual(commands[1][0:2],(201,1))
        self.assertEqual(commands[4],(355,1,[b'BlueKalosBallFactory.office_blocked']))
