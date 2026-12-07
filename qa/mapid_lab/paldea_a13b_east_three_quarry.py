"""A13b dry East Three excavation approach: two rim roads and an isolated quarry floor."""
from collections import deque
import json
import unittest

import paldea_artazon as art
import paldea_a08a_medali_eatery_exterior as models
import paldea_a13a_zapapico_exterior as town

cabo=art.cabo
W,H=64,40
BOX=models.box
STONE,CAP=art.STONE,art.CAP
TOWN_SHA="5694daaf6dbb835903d003a3b641c9964db4fdbdbd4a8c1be6b2a4b770b99334"
PLANS=((8023,"province_12","P12","East Province (Area Three)"),
       (8008,"zapapico","C09","Zapapico"),
       (8038,"tagtree_thicket","named_area","Tagtree Thicket"))


def ellipse(cx,cy,rx,ry):
    return {(x,y) for x,y in BOX((cx-rx,cx+rx,cy-ry,cy+ry))
            if (x-cx)**2*ry**2+(y-cy)**2*rx**2<=rx**2*ry**2}


LOWER=ellipse(31,20,12,8)
RIM=ellipse(31,20,14,10)-LOWER
PILES=ellipse(28,19,2,1)|ellipse(34,22,2,2)
NORTH=BOX((6,57,5,8))|BOX((6,9,8,21))|BOX((54,57,8,22))|BOX((29,34,8,9))
SOUTH=BOX((6,57,32,35))|BOX((6,9,22,32))|BOX((54,57,22,32))|BOX((29,34,31,32))
WEST=BOX((1,9,20,24))
EAST=BOX((54,62,21,25))
SURFACE=WEST|EAST|NORTH|SOUTH
NORTH_CUT=BOX((30,31,5,9))
SOUTH_CUT=BOX((30,31,31,35))
CAPS={"west_toward_zapapico":{(0,y) for y in (21,22,23)},
      "east_quarry_road_continuation":{(63,y) for y in (22,23,24)}}
MARKS={"west":(1,22),"east":(62,23),"north_rim":(31,9),"south_rim":(31,31),
       "north_west_bend":(7,6),"south_east_bend":(56,34)}
LOWER_MARKS={"inspection":(25,21),"south_face":(31,26)}


def idx(q):
    return q[0]+q[1]*W


def geometry():
    land,blocks,detail=[[0]*(W*H) for _ in range(3)]
    caps=set().union(*CAPS.values())
    cabo.need(SURFACE.isdisjoint(RIM|LOWER|caps) and PILES<=LOWER,"quarry faces cannot overlap public route")
    for x,y in BOX((0,W-1,0,H-1)):
        q=x,y
        n=idx(q)
        t=art.DIRT if q in SURFACE|LOWER else (385,386,387,388,389)
        land[n]=t[(x+3*y+x*y)%len(t)]
        blocks[n]=CAP if q in caps|RIM else 0 if q in (LOWER-PILES)|SURFACE else STONE
    return land,blocks,detail


def verify(planes,receipt):
    cabo.need(len(planes)==3 and all(len(l)==W*H for l in planes),"malformed quarry approach")
    low,mid,high=planes
    p={int(k):v for k,v in receipt["passage"].items()}
    z={int(k):v for k,v in receipt["priority"].items()}
    cabo.need(receipt["palette_id"]==1 and receipt["table_sha256"]==cabo.TABLE_HASHES
              and all(v in p and p[v]==z[v]==0 for v in low)
              and all(v in (0,STONE,CAP) for v in mid) and (p[STONE],p[CAP])==(15,15)
              and not any(high),"unexpected Kanto quarry tile")

    def walk(q,m=15):
        return 0<=q[0]<W and 0<=q[1]<H and all(not l[idx(q)] or not p[l[idx(q)]]&m for l in planes)

    def paths(seed,exclude=frozenset()):
        cabo.need(walk(seed) and seed not in exclude,"blocked quarry marker")
        reached={seed:0}
        todo=deque([seed])
        while todo:
            a=todo.popleft()
            for dx,dy,d,e in cabo.DIR:
                b=a[0]+dx,a[1]+dy
                if b not in reached and b not in exclude and walk(a,d) and walk(b,e):
                    reached[b]=reached[a]+1
                    todo.append(b)
        return reached

    cabo.need(all(mid[idx(q)]==CAP and not walk(q) for q in set().union(*CAPS.values())),"opened unpaired quarry end")
    cabo.need(all(mid[idx(q)]==CAP and not walk(q) for q in RIM),"opened rim into lower pit")
    cabo.need(all(mid[idx(q)]==STONE and not walk(q) for q in PILES),"opened inert excavation pile")
    cabo.need(all(not any(walk(q,k) for k in (1,2,4,8))
                  for q in BOX((0,W-1,0,H-1))-(SURFACE|LOWER)),"opened side edge")
    cabo.need(all(low[idx(q)] in art.DIRT and walk(q) for q in SURFACE|(LOWER-PILES)),"unexpected trail surface")
    a,b=MARKS["west"],MARKS["east"]
    route=paths(a)
    deep=paths(LOWER_MARKS["inspection"])
    cabo.need(set(route)==SURFACE and set(deep)==LOWER-PILES and all(q in deep for q in LOWER_MARKS.values()),
              "quarry floor is not a separate dry component")
    cabo.need(all(q in route and paths(q).get(a)==route[q] for q in MARKS.values()),"missing two-way dry rim path")
    only_north=paths(a,SOUTH_CUT)
    only_south=paths(a,NORTH_CUT)
    cabo.need(b in only_north and b in only_south and b not in paths(a,NORTH_CUT|SOUTH_CUT),
              "rim must offer two independent dry routes without hidden shortcut")
    return len(route),len(deep),only_north[b],only_south[b]


def own(reg,catalog):
    owners=cabo.validate(reg)
    cabo.need(catalog["owner"]=="paldea","wrong region")
    for mid,slug,code,name in PLANS:
        key="paldea:sv:"+slug
        info=reg["maps"].get(key,{})
        opts=[r for r in catalog["maps"] if r["id"]==mid or r["key"]==key]
        cabo.need(owners.get(mid)==key and (info.get("owner"),info.get("state"),info.get("evidence"))
                  ==("paldea","reserved",cabo.PLAN) and opts==[
                      {"id":mid,"key":key,"name":name,"source_code":code,"state":"reference_only"}],
                  "changed East Three/Zapapico/Tagtree reservation")


def proof():
    own(cabo.json_read(cabo.HERE/"extended_registry.json"),cabo.json_read(cabo.HERE/"paldea_lab_candidate.json"))
    q=town.proof()
    cabo.need(q["geometry_sha256"]==TOWN_SHA and q["transfers"]==q["events"]==0,"Zapapico baseline changed")
    g=geometry()
    surface,lower,north,south=verify(g,cabo.json_read(models.PALETTE))
    blob=cabo.pack({"width":W,"height":H},1,g)
    a=cabo.loads(blob).attrs
    cabo.need((a["@width"],a["@height"],a["@tileset_id"])==(W,H,1)
              and not any(a[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and cabo.table(a["@data"],3,W,H,3)==tuple(v for l in g for v in l),"changed quarry after map round-trip")
    return {"east_three_reference_only":8023,"separate_unlinked_references":[8008,8038],
            "size":[W,H],"connected_dry_surface_tiles":surface,"isolated_lower_pit_dry_tiles":lower,
            "north_route_steps":north,"south_route_steps":south,"independent_dry_rim_paths":2,
            "rock_rim_tiles":len(RIM),"sealed_caps":len(CAPS),"landmarks":len(MARKS)+len(LOWER_MARKS),
            "zapapico_geometry_sha_unchanged":TOWN_SHA,"geometry_sha256":cabo.sha(blob),
            "map_allocations":0,"events":0,"transfers":0,"files_written":0,"installed":False,"native_gameplay_tested":False}


class Quarry(unittest.TestCase):
    def setUp(self):
        self.g=geometry()
        self.p=cabo.json_read(models.PALETTE)

    def remove(self,q,error):
        self.g[1][idx(q)]=0
        with self.assertRaisesRegex(ValueError,error):
            verify(self.g,self.p)

    def test_distinct_closed_landscape(self):
        p=proof()
        self.assertEqual(p,proof())
        self.assertGreater(p["connected_dry_surface_tiles"],550)
        self.assertGreater(p["isolated_lower_pit_dry_tiles"],220)
        self.assertEqual(p["independent_dry_rim_paths"],2)
        self.assertFalse(p["native_gameplay_tested"])

    def test_no_east_or_west_link(self):
        self.remove((0,22),"quarry end")

    def test_no_drop_to_pit(self):
        self.remove((31,10),"lower pit")

    def test_no_cliff_shortcut(self):
        self.remove((19,13),"side edge")

    def test_no_water_or_unaudited_tile(self):
        self.g[0][idx(MARKS["west"])]=96
        with self.assertRaisesRegex(ValueError,"quarry tile"):
            verify(self.g,self.p)

    def test_piles_remain_nonwalkable(self):
        self.remove((28,19),"excavation pile")

    def test_no_hidden_loss_of_north_route(self):
        self.g[1][idx((30,6))]=STONE
        with self.assertRaisesRegex(ValueError,"trail surface"):
            verify(self.g,self.p)


if __name__=="__main__":
    outcome=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Quarry))
    if not outcome.wasSuccessful() or outcome.testsRun!=7:
        raise SystemExit(1)
    print("MAPID_PALDEA_A13B_EAST_THREE_DRY_QUARRY_OK "+json.dumps(proof(),sort_keys=True))
