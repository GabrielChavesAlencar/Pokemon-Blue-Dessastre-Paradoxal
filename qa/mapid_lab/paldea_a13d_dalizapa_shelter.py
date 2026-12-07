"""A13d original Dalizapa shelter and two dry approaches, without native access."""
from collections import deque
import json
import unittest

import paldea_artazon as art
import paldea_a08a_medali_eatery_exterior as model
import paldea_a13b_east_three_quarry as geo
import paldea_a13c_tagtree_thicket as wood

cabo=art.cabo
BOX=model.box
W,H=66,44
STONE,CAP=art.STONE,art.CAP
TAGTREE_SHA="f50ff195263fd2be42d606fd1afa640d15669e184e19f4cbd152cef60ffc6ff8"
CANDIDATES=((8039,"dalizapa_passage","named_area","Dalizapa Passage"),
            (8008,"zapapico","C09","Zapapico"),(8009,"medali","C10","Medali"),
            (8040,"glaseado_mountain","named_area","Glaseado Mountain"))
CAPS={"west_cap":{(0,y) for y in (35,36,37)},"north_cap":{(x,0) for x in (53,54,55)}}
P={"west":(1,36),"west_turn":(14,34),"center_front":(33,26),"north_turn":(48,10),
   "north":(54,1),"light":(29,24),"court_left":(25,25),"court_right":(39,24)}
# Two contrasting turns avoid a flat straight cave. The dry 7-wide alcove is
# deliberate; the 4x7 front is only an inert Kanto-tile landmark.
WEST=(BOX((1,16,34,37))|BOX((13,16,28,36))|BOX((15,22,28,31))|BOX((20,22,24,31))|
      BOX((21,27,23,27)))
NORTH=(BOX((37,43,19,22))|BOX((41,44,13,22))|BOX((42,50,12,15))|
       BOX((47,50,8,14))|BOX((48,55,7,10))|BOX((52,55,1,9)))
COURT=geo.ellipse(32,23,10,7)
LIT=geo.ellipse(32,23,6,4)
LEDGE=geo.ellipse(52,27,6,4)
FRONT=(29,19)
DETAIL={(FRONT[0]+x,FRONT[1]+y):v for y,row in enumerate(art.STAMPS["center"]) for x,v in enumerate(row)}
DOOR=(32,22)
FLOOR=(WEST|NORTH|COURT)-set(DETAIL)
CROSS_WEST=BOX((13,16,33,33))
CROSS_NORTH=BOX((52,55,5,5))
ALL=BOX((0,W-1,0,H-1))


def i(q):
    return q[0]+q[1]*W


def geometry():
    lo,mid,hi=[[0]*(W*H) for _ in range(3)]
    ends=set().union(*CAPS.values())
    cabo.need(not (FLOOR&LEDGE or (FLOOR|LEDGE)&ends) and set(DETAIL)<=COURT,"invalid shelter footprint")
    for x,y in ALL:
        q=x,y
        index=i(q)
        palette=art.STREET if q in LIT else art.DIRT if q in FLOOR|LEDGE else (385,386,387,388,389)
        lo[index]=palette[(x+3*y+x*y)%len(palette)]
        mid[index]=CAP if q in ends else 0 if q in FLOOR|LEDGE else STONE
        hi[index]=DETAIL.get(q,0)
    return lo,mid,hi


def verify(g,r):
    cabo.need(len(g)==3 and all(len(l)==W*H for l in g),"malformed Dalizapa shelter")
    lo,mid,hi=g
    passage={int(k):v for k,v in r["passage"].items()}
    priority={int(k):v for k,v in r["priority"].items()}
    cabo.need(r["palette_id"]==1 and r["table_sha256"]==cabo.TABLE_HASHES
              and all(v in passage and passage[v]==priority[v]==0 for v in lo)
              and set(mid)<={0,STONE,CAP} and (passage[STONE],passage[CAP])==(15,15)
              and set(hi)<={0,*DETAIL.values()},"unexpected Kanto shelter tile")

    def walk(q,m):
        return 0<=q[0]<W and 0<=q[1]<H and not (passage[lo[i(q)]]&m
                     or (mid[i(q)] and passage[mid[i(q)]]&m)
                     or (hi[i(q)] and passage[hi[i(q)]]&m))

    def scan(q,omit=frozenset()):
        cabo.need(walk(q,15) and q not in omit,"inaccessible shelter landmark")
        seen={q:0}
        queue=deque([q])
        while queue:
            a=queue.popleft()
            for dx,dy,d,e in cabo.DIR:
                b=a[0]+dx,a[1]+dy
                if b not in seen and b not in omit and walk(a,d) and walk(b,e):
                    seen[b]=seen[a]+1
                    queue.append(b)
        return seen

    cabo.need(all(mid[i(q)]==CAP and not walk(q,15) for q in set().union(*CAPS.values())),"opened tunnel cap")
    cabo.need(all(mid[i(q)]==STONE and hi[i(q)]==tile and not walk(q,15) for q,tile in DETAIL.items())
              and hi[i(DOOR)]==1430 and {q for q in ALL if hi[i(q)]}==set(DETAIL),"opened or relocated inert shelter")
    cabo.need({q for q in ALL if lo[i(q)] in art.STREET}==LIT and all(walk(q,15) for q in LIT-set(DETAIL)),
              "changed original skylight court")
    west,north,front=P["west"],P["north"],P["center_front"]
    paths=scan(west)
    rear=scan((52,27))
    cabo.need(set(paths)==FLOOR and set(rear)==LEDGE and all(q in paths for q in P.values()),"lost dry court or opened shelf")
    cabo.need(all(not any(walk(q,k) for k in (1,2,4,8)) for q in ALL-FLOOR-LEDGE),"opened stray mouth")
    cabo.need(scan(north)[west]==paths[north] and all(scan(q)[west]==paths[q] for q in P.values())
              and front not in scan(west,CROSS_WEST) and front not in scan(north,CROSS_NORTH),
              "missing reversible tunnel or unexpected bypass")
    return len(paths),len(rear),paths[front],scan(front)[north],paths[north]


def ownership():
    reg=cabo.json_read(cabo.HERE/"extended_registry.json")
    catalog=cabo.json_read(cabo.HERE/"paldea_lab_candidate.json")
    owners=cabo.validate(reg)
    cabo.need(catalog["owner"]=="paldea","wrong catalog owner")
    for n,slug,kind,name in CANDIDATES:
        key="paldea:sv:"+slug
        row=reg["maps"].get(key,{})
        want={"id":n,"key":key,"name":name,"source_code":kind,"state":"reference_only"}
        cabo.need(owners.get(n)==key and (row.get("owner"),row.get("state"),row.get("evidence"))
                  ==("paldea","reserved",cabo.PLAN)
                  and [q for q in catalog["maps"] if q["id"]==n or q["key"]==key]==[want],
                  "changed Dalizapa or nearby source reservation")


def receipt():
    return cabo.json_read(model.PALETTE)


def proof():
    ownership()
    old=wood.proof()
    cabo.need(old["geometry_sha256"]==TAGTREE_SHA and old["events"]==old["transfers"]==0,
              "Tagtree baseline changed")
    g=geometry()
    land,ledge,west,north,total=verify(g,receipt())
    blob=cabo.pack({"width":W,"height":H},1,g)
    m=cabo.loads(blob).attrs
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,1)
              and cabo.table(m["@data"],3,W,H,3)==tuple(v for l in g for v in l)
              and not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs")),
              "round-trip added runtime content")
    return {"dalizapa_reference_only":8039,"unlinked_nearby_references":[8008,8009,8040],"size":[W,H],
            "connected_dry_cells":land,"isolated_ledge_cells":ledge,"lit_walkable_floor_cells":len(LIT-set(DETAIL)),
            "west_to_shelter_steps":west,"shelter_to_north_steps":north,"west_to_north_steps":total,
            "shelter_facade_tiles":len(DETAIL),"landmarks":len(P),"sealed_caps":len(CAPS),
            "tagtree_geometry_sha_unchanged":TAGTREE_SHA,"geometry_sha256":cabo.sha(blob),
            "map_allocations":0,"events":0,"actors":0,"transfers":0,"files_written":0,"installed":False}


class Shelter(unittest.TestCase):
    def mutate(self,layer,q,value,error):
        g=geometry()
        g[layer][i(q)]=value
        with self.assertRaisesRegex(ValueError,error):
            verify(g,receipt())

    def test_distinct_dry_court(self):
        p=proof()
        self.assertEqual(p,proof())
        self.assertGreater(p["connected_dry_cells"],350)
        self.assertGreater(p["isolated_ledge_cells"],60)
        self.assertEqual(p["actors"],0)

    def test_neither_end_opens(self):
        self.mutate(1,(0,36),0,"tunnel cap")
        self.mutate(1,(54,0),0,"tunnel cap")

    def test_no_center_service_door(self):
        self.mutate(1,DOOR,0,"inert shelter")

    def test_no_phantom_skylight(self):
        self.mutate(0,(48,28),652,"skylight court")

    def test_no_stair_or_drop_from_ledge(self):
        self.mutate(1,(45,27),0,"lost dry court or opened shelf")

    def test_west_collar_has_no_bypass(self):
        for point in ((13,33),(14,33),(15,33),(16,33)):
            self.assertIn(point,FLOOR)
        self.mutate(1,(15,32),STONE,"lost dry court")

    def test_no_unaudited_tile(self):
        self.mutate(0,P["light"],96,"unexpected Kanto shelter tile")


if __name__=="__main__":
    run=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Shelter))
    if not run.wasSuccessful() or run.testsRun!=7:
        raise SystemExit(1)
    print("MAPID_PALDEA_A13D_DALIZAPA_DRY_SHELTER_OK "+json.dumps(proof(),sort_keys=True))
