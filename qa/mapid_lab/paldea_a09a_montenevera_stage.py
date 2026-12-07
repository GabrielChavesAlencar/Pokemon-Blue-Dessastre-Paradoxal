"""A09a: authored Montenevera public exterior and inert Ryme concert terrace."""
from collections import deque
import json
import unittest

import paldea_a08a_medali_eatery_exterior as medali
import paldea_artazon as art

cabo=art.cabo
W,H=52,36
PALETTE=medali.PALETTE
STONE,CAP=art.STONE,art.CAP
PLANS=((8011,"montenevera","C12","Montenevera"),
       (8040,"glaseado_mountain","named_area","Glaseado Mountain"),
       (8041,"glaseado_gym","named_area","Glaseado Gym"))
BOX=medali.box
BORDER={(x,y) for x,y in BOX((0,W-1,0,H-1)) if x in (0,W-1) or y in (0,H-1)}
CAPS={(x,H-1) for x in (25,26,27)}
DECK=BOX((15,32,14,21))
PLATFORM_RING=BOX((14,33,13,22))-DECK
STAIRS={(x,y) for x in (14,33) for y in (17,18)}
RAIL=PLATFORM_RING-STAIRS
BACKDROP={(x,15) for x in range(20,28)}
SPEAKERS={(17,15),(30,15)}
CUES={(x,20) for x in range(19,29)}|{(20,18),(27,18)}
RIDGE=BOX((2,7,2,8))|BOX((43,49,2,7))|BOX((47,49,28,32))
GYM_DOOR=(40,9)
MARKS={"city_arrival":(26,34),"spectator_square":(24,25),"west_stair":(14,18),
       "east_stair":(33,18),"stage_center":(24,18),"gym_frontage":(37,10),
       "center_frontage":(11,10)}
STRUCTURES=(((34,4),art.GYM),((8,6),art.STAMPS["center"]))
WALKS=(BOX((23,28,23,34))|BOX((11,37,23,26))|BOX((11,13,10,26))|
       BOX((34,38,10,26))|BOX((12,13,17,18))|BOX((34,36,17,18)))


def index(q):
    return q[0]+q[1]*W


def geometry():
    low,mid,high=[[0]*(W*H) for _ in range(3)]
    for x,y in BOX((0,W-1,0,H-1)):
        q=x,y
        n=index(q)
        texture=art.STREET if q in WALKS|STAIRS else art.DIRT if q in DECK else (385,386,387,388,389)
        low[n]=texture[(x+3*y+x*y)%len(texture)]
        mid[n]=CAP if q in CAPS|RAIL else STONE if q in BORDER|RIDGE|BACKDROP|SPEAKERS else 0
        if q in CUES:
            low[n]=652 if (x+y)%2 else 655
    for (x0,y0),stamp in STRUCTURES:
        for y,row in enumerate(stamp,y0):
            for x,tile in enumerate(row,x0):
                n=index((x,y))
                cabo.need(mid[n]==high[n]==0 and (x,y) not in WALKS|DECK|STAIRS,
                          "building collides with pedestrian structures")
                mid[n],high[n]=STONE,tile
    return low,mid,high


def verify(planes,receipt):
    cabo.need(len(planes)==3 and all(len(l)==W*H for l in planes),"malformed exterior")
    low,mid,high=planes
    p={int(k):v for k,v in receipt["passage"].items()}
    z={int(k):v for k,v in receipt["priority"].items()}
    cabo.need(receipt["palette_id"]==1 and receipt["table_sha256"]==cabo.TABLE_HASHES
              and all(t in p and t in z and not p[t] and not z[t] for t in low)
              and all(t==0 or t in p and t in z for l in (mid,high) for t in l),"unreviewed Kanto palette")
    cabo.need(p[STONE]&15==p[CAP]&15==15,"seal cannot block all four directions")

    def walk(q,mask=15):
        return 0<=q[0]<W and 0<=q[1]<H and not any(
            layer[index(q)] and p[layer[index(q)]]&mask for layer in planes)

    def paths(start,exclude=frozenset()):
        cabo.need(walk(start) and start not in exclude,"invalid starting mark")
        reached={start:0}
        queue=deque([start])
        while queue:
            src=queue.popleft()
            for dx,dy,outgoing,incoming in cabo.DIR:
                dst=src[0]+dx,src[1]+dy
                if (dst not in reached and dst not in exclude and walk(src,outgoing) and walk(dst,incoming)):
                    reached[dst]=reached[src]+1
                    queue.append(dst)
        return reached

    cabo.need(all(not any(walk(q,k) for k in (1,2,4,8)) for q in BORDER),"opened mountain edge")
    cabo.need(all(mid[index(q)]==CAP for q in CAPS),"changed unpaired mountain cap")
    cabo.need(all(not any(walk(q,k) for k in (1,2,4,8)) for q in RAIL),"stage rail bypass")
    cabo.need(all(walk(q) for q in STAIRS) and all(low[index(q)] in art.STREET for q in STAIRS),
              "closed or changed stage stair")
    cabo.need(all(mid[index(q)]==STONE and not walk(q) for q in BACKDROP|SPEAKERS),
              "walkable backdrop or speakers")
    cabo.need(all(low[index(q)] in art.STREET and walk(q) for q in CUES),"lost visible stage marks")
    cabo.need(all(not t or mid[i]==STONE for i,t in enumerate(high))
              and high[index(GYM_DOOR)]==1996 and not walk(GYM_DOOR),"opened gym frontage")
    home,stage,public=(MARKS[n] for n in ("city_arrival","stage_center","spectator_square"))
    reachable=paths(home)
    cabo.need(set(reachable)=={q for q in BOX((1,W-2,1,H-2)) if walk(q)},"disconnected dry geometry")
    cabo.need(all(q in reachable and paths(q).get(home)==reachable[q] for q in MARKS.values()),
              "missing round trip")
    west={q for q in STAIRS if q[0]==14}
    east=STAIRS-west
    cabo.need(stage not in paths(public,STAIRS) and stage in paths(public,west) and stage in paths(public,east),
              "stage must have exactly two independent gated stairs, no rail shortcut")
    return len(reachable),reachable[stage],paths(public)[stage],sum(walk(q) for q in DECK)


def scope(reg,catalog):
    owners=cabo.validate(reg)
    cabo.need(catalog["owner"]=="paldea","wrong plan owner")
    for mid,slug,plan,name in PLANS:
        key="paldea:sv:"+slug
        row=reg["maps"].get(key,{})
        local=[r for r in catalog["maps"] if r["id"]==mid or r["key"]==key]
        cabo.need(owners.get(mid)==key and (row.get("owner"),row.get("state"),row.get("evidence"))
                  ==("paldea","reserved",cabo.PLAN) and local==[
                      {"key":key,"name":name,"source_code":plan,"id":mid,"state":"reference_only"}],
                  "Montenevera/Grusha reservation changed")


def proof():
    scope(cabo.json_read(cabo.HERE/"extended_registry.json"),cabo.json_read(cabo.HERE/"paldea_lab_candidate.json"))
    grid=geometry()
    cells,walk,front,deck=verify(grid,cabo.json_read(PALETTE))
    encoded=cabo.pack({"width":W,"height":H},1,grid)
    obj=cabo.loads(encoded).attrs
    cabo.need((obj["@width"],obj["@height"],obj["@tileset_id"])==(W,H,1)
              and not any(obj[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and cabo.table(obj["@data"],3,W,H,3)==tuple(t for layer in grid for t in layer),"changed map on round-trip")
    return {"city_reference_only":8011,"separate_unlinked_mountain_references":[8040,8041],
            "geometry_sha256":cabo.sha(encoded),"size":[W,H],"connected_dry_cells":cells,
            "stage_dry_cells":deck,"stage_stairs":2,"arrival_to_stage_each_way":walk,
            "spectator_square_to_stage_steps":front,"landmarks":len(MARKS),"events":0,
            "map_allocations":0,"transfers":0,"sealed_caps":1,"files_written":0,
            "ryme_battle_available":False,"registered_stage_available":False,"native_gameplay_tested":False}


class Montenevera(unittest.TestCase):
    def setUp(self):
        self.grid=geometry()
        self.receipt=cabo.json_read(PALETTE)

    def removed(self,q,error):
        self.grid[1][index(q)]=0
        with self.assertRaisesRegex(ValueError,error):
            verify(self.grid,self.receipt)

    def test_determinism_and_scope(self):
        actual=proof()
        self.assertEqual(actual,proof())
        self.assertGreater(actual["connected_dry_cells"],1100)
        self.assertEqual(actual["stage_stairs"],2)
        self.assertFalse(actual["ryme_battle_available"])

    def test_no_mountain_escape(self):
        self.removed((26,35),"mountain edge")

    def test_no_stage_shortcut(self):
        self.removed((24,22),"rail bypass")

    def test_both_stairs_required(self):
        self.grid[1][index((33,18))]=CAP
        with self.assertRaisesRegex(ValueError,"stage stair"):
            verify(self.grid,self.receipt)

    def test_closed_gym(self):
        self.removed(GYM_DOOR,"opened gym frontage")

    def test_performance_backdrop_inert(self):
        self.removed((22,15),"walkable backdrop")

    def test_never_borrow_grusha_reservation(self):
        cat=cabo.json_read(cabo.HERE/"paldea_lab_candidate.json")
        next(x for x in cat["maps"] if x["id"]==8041)["state"]="installed"
        with self.assertRaisesRegex(ValueError,"Grusha reservation"):
            scope(cabo.json_read(cabo.HERE/"extended_registry.json"),cat)


if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Montenevera))
    if not result.wasSuccessful() or result.testsRun!=7:
        raise SystemExit(1)
    print("MAPID_PALDEA_A09A_MONTENEVERA_STAGE_EXTERIOR_OK "+json.dumps(proof(),sort_keys=True))
