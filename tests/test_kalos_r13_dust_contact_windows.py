from pathlib import Path
from functools import lru_cache
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/p) for p in ("qa/kalos_r13_dust_contact_windows","qa/kalos_fossil_windows","scripts/regions")]
import r13_dust_contact_case as c


class R13DustContactProof(unittest.TestCase):
    def test_alias_does_not_override_stock_or_compiled_ref(self):
        index={2:None,5:None}
        self.assertEqual(c.aliases(index,["Map002.rxdata","Map005.rxdata","Map010.rxdata"],{1,3,7,8,9}),dict(zip(c.SCOPE,(4,6))))
        with self.assertRaises(ValueError):
            c.aliases(index,["Map002.rxdata"],set())

    def test_scoped_exact_binding_requires_all_stock_species(self):
        ids={"COUMARINE_ALTA":6,"R13_NORTE":4}
        with patch.object(c.dust,"catalogue",return_value={"DUGTRIO","TRAPINCH","GIBLE"}):
            binding=c.north_binding(Path("."),ids).decode("ascii")
            self.assertIn("4 => [[8, 10, 12, 12].freeze, [18, 8, 20, 10].freeze, [18, 15, 22, 17].freeze]",binding)
            self.assertIn("[20, :GIBLE, 26, 28]",binding)
            self.assertNotIn("6 =>",binding)
            with self.assertRaises(ValueError):
                c.north_binding(Path("."),dict(ids,R13_SUL=7))
        with patch.object(c.dust,"catalogue",return_value={"DUGTRIO","TRAPINCH"}),self.assertRaises(ValueError):
            c.north_binding(Path("."),ids)

    def test_boot_hook_matches_loaded_ruby_module(self):
        source=c.native_harness().decode("utf-8")
        self.assertIn('load "Data/r13-dust-contact-windows-qa.rb"',c.HOOK)
        calls=[line.strip() for line in c.HOOK.splitlines() if line.strip().endswith(".run")]
        declarations=[line.split()[1] for line in source.splitlines() if line.startswith("module ")]
        self.assertEqual(declarations,["KalosR13DustContactWindowsProof"])
        self.assertEqual(calls,[name+".run" for name in declarations])
        for token in (c.PROOF,"bitmap.get_pixel(1,9).alpha>0","rendered.disposed? && bitmap.disposed?",
                      'dust.route_map.nil?',"@steps"):
            self.assertIn(token,source)
        self.assertNotIn("dust.on_step",source)
        self.assertNotIn("dust.spawn",source)
        self.assertEqual(len(c.dust.cells(c.NORTH)),39)

    def test_exhaustive_author_first_zone_natural_pursuit_and_return(self):
        cells={(x,y) for x in range(8,13) for y in range(10,13)}
        d=lambda p,q:abs(p[0]-q[0])+abs(p[1]-q[1])
        author_order=((1,0),(0,1),(-1,0),(0,-1))
        step_order=((0,1),(-1,0),(1,0),(0,-1))
        def adjacent(point,order):
            return [(point[0]+x,point[1]+y) for x,y in order if (point[0]+x,point[1]+y) in cells]
        @lru_cache(None)
        def chase(player,mound,life):
            self.assertGreater(life,0)
            new=min(adjacent(player,step_order),key=lambda pos:d(pos,mound))
            self.assertLess(d(new,mound),d(player,mound))
            if new==mound:
                return {(1,new)}
            options=adjacent(mound,author_order)
            if d(mound,new)<=4:
                better=[point for point in options if d(point,new)<d(mound,new)]
                options=[min(better,key=lambda point:d(point,new))] if better else [mound]
            result=set()
            for pos in options:
                if pos==new:
                    result.add((1,new))
                else:
                    result.update((n+1,end) for n,end in chase(new,pos,life-1))
            return result
        start=(12,10)
        spawns=[mound for mound in cells if d(mound,start)>=2]
        self.assertEqual(len(spawns),12)
        contacts=set().union(*(chase(start,mound,11) for mound in spawns))
        self.assertEqual(max(n for n,_ in contacts),3)
        self.assertEqual(max(d(pos,(12,9)) for _,pos in contacts),4)

    def test_walk_budget_excludes_only_observed_native_battle_time(self):
        source=c.native_harness().decode("utf-8")
        self.assertIn("answer=super\n      KalosR13DustContactWindowsProof.record_result(answer,System.uptime-started)",source)
        self.assertIn("elapsed>0 && elapsed<=100",source)
        self.assertIn("elapsed=System.uptime-started-(@native_battle_seconds-native_before)",source)
        self.assertIn("check(elapsed<3",source)
        self.assertIn("@return_code==3 && @commands==1",source)
        self.assertIn("KALOS_NATIVE_R13_DUST_SCENE_END",source)

    def test_post_flee_witness_names_exact_guard_failures_without_waiving_party_bytes(self):
        source=c.native_harness().decode("utf-8")
        for token in ("party: Marshal.dump($player.party)==party",
                      "story: state.eql?(state_copy)",
                      "post_flee: @return_code",
                      "failed=guards.reject { |_,ok| ok }.keys",
                      "party_delta: failed.include?(:party) ? party_delta(party) : nil",
                      "check(failed.empty?"):
            self.assertIn(token,source)

    def test_native_flee_party_snapshot_allows_only_one_stock_retreat(self):
        source=c.native_harness().decode("utf-8")
        for token in ("lead.gender", "lead.shiny?", "lead.super_shiny?", "lead.ability_index", "lead.ability_id",
                      "detached=Marshal.load(before)",
                      "detached.first.legacy_data[:retreat_count]+=1",
                      "party=(@return_code==3 ? party_after_flee : party_before)",
                      "Marshal.dump($player.party)==party_after_flee"):
            self.assertIn(token,source)
        self.assertNotIn("lead.legacy_data[:retreat_count]+=",source)
