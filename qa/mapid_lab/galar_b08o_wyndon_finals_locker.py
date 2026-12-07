"""B08o distinct Wyndon Finals locker room; candidate geometry only.

Actual pre-Bede Finals capture: Kabu and other leaders around benches, with
league screen/recess in the shared room:
https://zzzteatime.hatenablog.jp/entry/2023/05/06/224331#ファイナルトーナメント
https://cdn-ak.f.st-hatena.com/images/fotolife/z/zzzteatime/20230307/20230307173042.jpg
Wyndon semifinals screen and wood lockers corroborate visual motifs only:
https://cdn-ak.f.st-hatena.com/images/fotolife/w/wakamelon/20191125/20191125112648.jpg
North ready door and distinct elevator to leave before battle:
https://www.thonky.com/pokemon-sword-shield/champion-cup-finals
https://www.youtube.com/watch?v=2V-k1pzYw1M
Original authorship, palette role mapping only, not a screenshot/texture rip.
The side facing of the elevator, all grid coordinates, furniture counts and
empty staging slots are 2D design choices, not original actor routing.
"""
import json
from itertools import combinations
import unittest

import galar_b05e_ballonlea_stadium_shell as indoor
import galar_b06e_hotel_ionia_dry_shells as roles
import galar_b07a_spikemuth_dry_alley as model
import galar_b08n_wyndon_pitch as pitch
from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import walk
from galar_b06c_outer_spikemuth_sealed import change
from galar_postwick_pilot import check
from galar_route05 import read

SIZE=(47,35)
PITCH_SHA="7304ac0203b34f48f4d7fb94d9a4fab38d21dc272b401c3b008f96d2cc1c45cd"
CAPS={"north_ready":(23,3),"return_elevator":(2,21)}
STANCE={"north_ready":(23,4),"return_elevator":(3,21),"preparation_center":(23,18)}
MAIN=rectangle(7,9,39,27)
NORTH=rectangle(20,4,26,10)
SIDE=rectangle(3,19,7,23)
BENCHES=rectangle(14,15,18,16)|rectangle(28,15,32,16)|rectangle(20,24,26,25)
LOCKERS=rectangle(7,10,8,17)|rectangle(38,10,39,17)|rectangle(9,26,15,27)|rectangle(31,26,37,27)
SCREEN=rectangle(18,2,28,2)
FIX=BENCHES|LOCKERS|SCREEN
GROUND=(MAIN|NORTH|SIDE)-FIX
SLOTS=((11,12),(13,19),(16,21),(23,13),(30,21),(33,19),(35,12))
ADJ=((1,0),(-1,0),(0,1),(0,-1))


def layout():
    w,h=SIZE
    return ["".join("T" if (x,y) in FIX else "." if (x,y) in GROUND else "B"
                    for x in range(w)) for y in range(h)]


def reservations(reg,cat):
    pitch.reservations(reg,cat)
    locations=set(reg["maps"])|{m["key"] for m in cat["maps"]}
    check(not any(k.startswith("galar:") and "wyndon" in k and ("elevator" in k or "preparation" in k)
                  for k in locations), "no locker/elevator map ID or special destination allocated")


def inspect_room(rows, proof, arena, pitch_rows):
    roles.check_roles(proof)
    f,dry,digest=model.render(rows,SIZE,indoor.ROLE,3)
    w,h=SIZE
    check(all(f[cap]=="B" for cap in CAPS.values()) and
          all(v=="B" for (x,y),v in f.items() if x in (0,w-1) or y in (0,h-1)),
          "both locker caps and the entire shell must remain sealed")
    check({k for k,v in f.items() if v=="T"}==FIX and not FIX&dry and dry==GROUND,
          "screen, benches and two locker banks must not become passable or corrupt floor")
    for key in CAPS:
        cx,cy=CAPS[key];sx,sy=STANCE[key]
        check((sx,sy) in dry and abs(cx-sx)+abs(cy-sy)==1, "a closed cap needs one local safe stance")
    check(CAPS["north_ready"]==(STANCE["north_ready"][0],STANCE["north_ready"][1]-1),
          "north ready gate must face north and not use the elevator stance")
    from_center=walk(STANCE["preparation_center"],dry)
    check(set(from_center)==dry and all(
        from_center[pos]==walk(pos,dry)[STANCE["preparation_center"]] for pos in STANCE.values()),
        "native roles do not provide reversible dry preparation space")
    for key,other,cut in (("north_ready","return_elevator",rectangle(20,6,26,6)),
                          ("return_elevator","north_ready",rectangle(4,19,4,23))):
        path=walk(STANCE["preparation_center"],dry-cut)
        check(cut<=dry and STANCE[key] not in path and STANCE[other] in path,
              "ready-door and elevator approaches are independent and not alternate bypasses")
    slotset=set(SLOTS)
    check(len(slotset)==7 and slotset<=dry and not (slotset&set(STANCE.values())) and
          all(((x+1,y) not in slotset and (x,y+1) not in slotset) for x,y in slotset),
          "exact seven separate static staging cells, not owned actor positions")
    tested=0
    for n in range(8):
        for live in combinations(SLOTS,n):
            floor=dry-set(live)
            reachable=walk(STANCE["preparation_center"],floor)
            check(set(reachable)==floor and set(STANCE.values())<=floor,
                  "waiting-stage occupancy blocks floor or either cap")
            for x,y in live:
                check(sum((x+dx,y+dy) in reachable for dx,dy in ADJ)>=2,
                      "staging cell lacks independent approach room")
            tested+=1
    check(arena["map_sha256"]==PITCH_SHA and arena["stadium_ref_only"]==7036 and
          arena["tunnel_caps"]==1 and arena["events"]==arena["transfers"]==0 and
          not arena["locker_connected"] and not arena["story_trainer_bound"] and
          pitch.TUNNEL_CAP==(pitch.TUNNEL_STANCE[0],pitch.TUNNEL_STANCE[1]+1) and
          pitch_rows[pitch.TUNNEL_CAP[1]][pitch.TUNNEL_CAP[0]]=="B",
          "exact independent pitch must remain unlinked and face its closed tunnel")
    return {"marker":"MAPID_GALAR_B08O_WYNDON_FINALS_LOCKER_GEOMETRY_OK",
            "size":SIZE,"locker_id":None,"stadium_reference_only":7036,"dry":len(dry),
            "blocked_trim":len(FIX),"staging_cells":len(SLOTS),"staging_cases":tested,
            "closed_caps":len(CAPS),"opposing_local_tunnel_facings":["north","south"],
            "dry_steps_center_to_cap":{k:from_center[STANCE[k]] for k in CAPS},
            "pitch_unchanged":True,"reception_to_locker_connected":False,
            "pitch_link":False,"positions_bound_to_people":False,"elevator_enabled":False,
            "cup_started":False,"new_ids":0,"events":0,"transfers":0,
            "native":False,"installed":False,"map_sha256":digest}


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pr=indoor.role_observation()
        cls.pitch_rows=pitch.layout()
        cls.arena=pitch.compile_pitch(cls.pitch_rows,read("galar_route05_source_roles.json"),pitch.previous())

    def inspect(self, rows, proof=None, arena=None, pitch_rows=None):
        return inspect_room(rows,proof or self.pr,arena or self.arena,pitch_rows or self.pitch_rows)

    def test_deterministic_detached_occupancy_pressure(self):
        r=self.inspect(layout())
        self.assertEqual(r,self.inspect(layout()))
        self.assertEqual((r["staging_cases"],r["closed_caps"],r["events"],r["transfers"]),(128,2,0,0))
        self.assertFalse(r["positions_bound_to_people"] or r["pitch_link"])

    def test_both_caps_remain_closed(self):
        for c in CAPS.values():
            x=layout()
            change(x,c,".")
            with self.subTest(c=c),self.assertRaisesRegex(ValueError,"caps"):
                self.inspect(x)

    def test_furniture_does_not_provide_bypass(self):
        for p in ((14,15),(7,13),(23,2)):
            x=layout()
            change(x,p,".")
            with self.subTest(p=p),self.assertRaisesRegex(ValueError,"screen, benches"):
                self.inspect(x)

    def test_no_unverified_annex(self):
        x=layout()
        change(x,(40,21),".")
        with self.assertRaisesRegex(ValueError,"corrupt floor"):
            self.inspect(x)

    def test_no_inferred_link_to_existing_pitch(self):
        r=self.pitch_rows.copy()
        change(r,pitch.TUNNEL_CAP,".")
        with self.assertRaisesRegex(ValueError,"must remain unlinked"):
            self.inspect(layout(),pitch_rows=r)
        with self.assertRaisesRegex(ValueError,"must remain unlinked"):
            self.inspect(layout(),arena={**self.arena,"locker_connected":True})

    def test_reference_collision_refused(self):
        r,c=read("extended_registry.json"),read("galar_lab_candidate.json")
        reservations(r,c)
        r["maps"]["galar:swsh:wyndon_return_elevator"]={"id":7088,"owner":"galar","state":"reserved"}
        with self.assertRaisesRegex(ValueError,"no locker/elevator"):
            reservations(r,c)


if __name__=="__main__":
    reservations(read("extended_registry.json"),read("galar_lab_candidate.json"))
    Contract.setUpClass()
    test=Contract()
    print(json.dumps(test.inspect(layout()),sort_keys=True))
    unittest.main(verbosity=2)
