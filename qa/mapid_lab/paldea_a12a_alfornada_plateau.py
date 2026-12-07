"""Paldea A12a: original Alfornada pottery street, observatory and sealed court."""
from collections import deque
import json
import unittest

import paldea_artazon as art
import paldea_a08a_medali_eatery_exterior as models

cabo=art.cabo
W,H=58,40
BOX=models.box
STONE,CAP=art.STONE,art.CAP
PLANS=((8010,"alfornada","C11","Alfornada"),
       (8017,"province_06","P06","South Province (Area Six)"),
       (8032,"alfornada_cavern","named_area","Alfornada Cavern"))
BORDER={(x,y) for x,y in BOX((0,W-1,0,H-1)) if x in (0,W-1) or y in (0,H-1)}
CAPS={"unpaired_area_six":{(x,39) for x in (8,9,10)},
      "unpaired_cavern_approach":{(0,y) for y in (24,25,26)}}
RIDGES=BOX((1,5,1,8))|BOX((52,56,1,6))|BOX((51,56,34,38))|BOX((1,4,36,38))
PLAZA=BOX((20,35,22,34))
OBSERVATORY=({(x,y) for x,y in BOX((40,51,4,13)) if abs(2*x-91)+ abs(2*y-17)<=18})
OBS_COLUMNS={(42,14),(49,14)}
COURT_LIMIT=BOX((39,53,22,32))
COURT=BOX((40,52,23,31))
COURT_RAIL=COURT_LIMIT-COURT
COURT_STRIPE={q for q in COURT if q[0] in (40,46,52) or q[1] in (23,31)}
KILNS={
    "west":(9,11),
    "east":(16,11),
}
# Warmer shapes from already pinned exterior wall/roof tile indices, not new assets.
KILN=(
    (0,1961,1962,1963,0),
    (1968,1969,1970,1971,1972),
    (1976,1977,1986,1979,1980),
    (1992,1994,1995,1994,1996),
)
GYM_DOOR=(30,11)
BUILDINGS={"gym":((24,6),art.GYM),"pottery_store":((12,29),models.SMALL_SHOP),
           "center":((6,3),art.STAMPS["center"])}
PAVED=BOX((5,53,17,20))|BOX((8,11,18,38))|BOX((25,29,12,22))|BOX((41,50,15,21))|PLAZA
# A geometric diamond, not any Generation I likeness or tile art copied from source.
MOSAIC={q for q in PLAZA if abs(2*q[0]-55)+abs(2*q[1]-56) in (7,13,19)}
MARKS={"arrival":(9,38),"center_front":(9,7),"west_kiln_front":(11,15),
       "east_kiln_front":(18,15),"main_street":(27,18),"plaza_mosaic":(28,28),
       "gym_front":(27,12),"observatory_base":(46,15),"court_lookout":(46,21),
       "west_sealed_path":(1,25)}


def idx(q):
    return q[0]+W*q[1]


def stamp(group,blocks,detail):
    made={}
    for name,((a,b),tiles) in group.items():
        made[name]=set()
        for y,row in enumerate(tiles,b):
            for x,tile in enumerate(row,a):
                if tile:
                    q=x,y
                    n=idx(q)
                    cabo.need(not blocks[n] and not detail[n] and q not in MARKS.values()
                              and q not in COURT|PLAZA,"facade overlaps a distinct landmark or seal")
                    blocks[n],detail[n]=STONE,tile
                    made[name].add(q)
    return made


def geometry():
    low,blocks,detail=[[0]*(W*H) for _ in range(3)]
    caps=set().union(*CAPS.values())
    for x,y in BOX((0,W-1,0,H-1)):
        q=x,y
        n=idx(q)
        t=art.STREET if q in PAVED|COURT else (385,386,387,388,389)
        low[n]=t[(x+3*y+x*y)%len(t)]
        if q in MOSAIC:
            low[n]=652 if (x+y)%2 else 655
        if q in COURT_STRIPE:
            low[n]=653
        blocks[n]=CAP if q in COURT_RAIL|caps else STONE if q in BORDER|RIDGES|OBSERVATORY|OBS_COLUMNS else 0
    stamp(BUILDINGS|{k+"_kiln":(v,KILN) for k,v in KILNS.items()},blocks,detail)
    return low,blocks,detail


def verify(planes,receipt):
    cabo.need(len(planes)==3 and all(len(l)==W*H for l in planes),"malformed plateau")
    low,mid,high=planes
    p={int(k):v for k,v in receipt["passage"].items()}
    z={int(k):v for k,v in receipt["priority"].items()}
    cabo.need(receipt["palette_id"]==1 and receipt["table_sha256"]==cabo.TABLE_HASHES
              and all(v in p and p[v]==z[v]==0 for v in low)
              and all(not v or v in p and v in z for l in (mid,high) for v in l),"unproved exterior tile")

    def walk(q,b=15):
        return 0<=q[0]<W and 0<=q[1]<H and all(not l[idx(q)] or not p[l[idx(q)]]&b for l in planes)

    def path(start):
        cabo.need(walk(start),"blocked terrace mark")
        done={start:0}
        todo=deque([start])
        while todo:
            src=todo.popleft()
            for dx,dy,outcome,incoming in cabo.DIR:
                dst=src[0]+dx,src[1]+dy
                if dst not in done and walk(src,outcome) and walk(dst,incoming):
                    done[dst]=done[src]+1
                    todo.append(dst)
        return done

    cabo.need(all(mid[idx(q)]==CAP for q in set().union(*CAPS.values())),"opened explicit plateau cap")
    cabo.need(all(not any(walk(q,m) for m in (1,2,4,8)) for q in BORDER|RIDGES),"opened plateau edge")
    cabo.need(all(mid[idx(q)]==CAP and not walk(q) for q in COURT_RAIL),"opened court perimeter")
    cabo.need(all(low[idx(q)]==653 and walk(q) for q in COURT_STRIPE),"court markings lost")
    cabo.need(all(mid[idx(q)]==STONE and not walk(q) for q in OBSERVATORY|OBS_COLUMNS),
              "opened observatory base or column")
    cabo.need(all(low[idx(q)] in (652,655) and walk(q) for q in MOSAIC),"mosaic no longer walkable")
    expected={}
    for name,((a,b),tiles) in (BUILDINGS|{k+"_kiln":(v,KILN) for k,v in KILNS.items()}).items():
        for y,row in enumerate(tiles,b):
            for x,tile in enumerate(row,a):
                if tile:
                    expected[idx((x,y))]=tile
    cabo.need({i:t for i,t in enumerate(high) if t}==expected
              and all(mid[i]==STONE for i in expected)
              and high[idx(GYM_DOOR)]==1996 and not walk(GYM_DOOR),"changed inert kiln or building")
    home=MARKS["arrival"]
    public=path(home)
    court=path((46,27))
    cabo.need(set(court)==COURT and not public.keys()&court.keys()
              and set(public)=={q for q in BOX((1,W-2,1,H-2))-COURT if walk(q)},"court mixed with town path")
    cabo.need(all(q in public and path(q).get(home)==public[q] for q in MARKS.values()),"missing town round trip")
    return len(public),public[MARKS["observatory_base"]],path(MARKS["gym_front"])[MARKS["court_lookout"]]


def scope(reg,catalog):
    owners=cabo.validate(reg)
    cabo.need(catalog["owner"]=="paldea","wrong region")
    for mid,slug,code,name in PLANS:
        key="paldea:sv:"+slug
        row=reg["maps"].get(key,{})
        opts=[r for r in catalog["maps"] if r["key"]==key or r["id"]==mid]
        cabo.need(owners.get(mid)==key and (row.get("owner"),row.get("state"),row.get("evidence"))
                  ==("paldea","reserved",cabo.PLAN) and opts==[
                      {"id":mid,"key":key,"name":name,"source_code":code,"state":"reference_only"}],
                  "Alfornada or cavern reservation changed")


def proof():
    scope(cabo.json_read(cabo.HERE/"extended_registry.json"),cabo.json_read(cabo.HERE/"paldea_lab_candidate.json"))
    grid=geometry()
    cells,tower,gym=verify(grid,cabo.json_read(models.PALETTE))
    blob=cabo.pack({"width":W,"height":H},1,grid)
    obj=cabo.loads(blob).attrs
    cabo.need((obj["@width"],obj["@height"],obj["@tileset_id"])==(W,H,1)
              and not any(obj[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and cabo.table(obj["@data"],3,W,H,3)==tuple(t for l in grid for t in l),"changed after map encode/decode")
    return {"alfornada_reference_only":8010,"separate_unlinked_references":[8017,8032],
            "size":[W,H],"connected_public_dry_tiles":cells,"sealed_court_tiles":len(COURT),
            "arrival_to_observatory_steps":tower,"gym_to_court_lookout_steps":gym,
            "kilns":len(KILNS),"geometric_mosaic_tiles":len(MOSAIC),"landmarks":len(MARKS),
            "sealed_caps":len(CAPS),"geometry_sha256":cabo.sha(blob),"map_allocations":0,
            "events":0,"transfers":0,"files_written":0,"installed":False,"tulip_available":False,"esp_available":False}


class Alfornada(unittest.TestCase):
    def setUp(self):
        self.g=geometry()
        self.r=cabo.json_read(models.PALETTE)

    def remove(self,pos,error):
        self.g[1][idx(pos)]=0
        with self.assertRaisesRegex(ValueError,error):
            verify(self.g,self.r)

    def test_new_geometry_and_inactive_runtime(self):
        p=proof()
        self.assertEqual(p,proof())
        self.assertEqual((p["sealed_court_tiles"],p["kilns"]),(117,2))
        self.assertGreater(p["geometric_mosaic_tiles"],20)
        self.assertFalse(p["tulip_available"] or p["esp_available"])

    def test_no_cavern_shortcut(self):
        self.remove((0,25),"plateau cap")

    def test_court_stays_closed(self):
        self.remove((46,22),"court perimeter")

    def test_no_observatory_interior(self):
        self.remove((45,9),"observatory base")

    def test_inert_kiln_front(self):
        self.remove((11,14),"inert kiln")

    def test_mosaic_public_decoration(self):
        q=min(MOSAIC)
        self.g[1][idx(q)]=STONE
        with self.assertRaisesRegex(ValueError,"mosaic"):
            verify(self.g,self.r)

    def test_no_cavern_route_claim(self):
        cat=cabo.json_read(cabo.HERE/"paldea_lab_candidate.json")
        next(x for x in cat["maps"] if x["id"]==8032)["state"]="installed"
        with self.assertRaisesRegex(ValueError,"cavern reservation"):
            scope(cabo.json_read(cabo.HERE/"extended_registry.json"),cat)


if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Alfornada))
    if not result.wasSuccessful() or result.testsRun!=7:
        raise SystemExit(1)
    print("MAPID_PALDEA_A12A_ALFORNADA_PLATEAU_OK "+json.dumps(proof(),sort_keys=True))
