"""A11b: detached Porto Marinada open waterfront market with sealed outer links."""
from collections import deque
import json
import unittest

import paldea_a11a_cascarrafa_terraces as casa
import paldea_artazon as art

cabo=art.cabo
W,H=64,42
BOX=casa.BOX
STONE,CAP,WATER=casa.STONE,casa.CAP,casa.WATER
PLANS=((8007,"porto_marinada","C08","Porto Marinada"),
       (8006,"cascarrafa","C07","Cascarrafa"),
       (8019,"province_08","P08","West Province (Area Two)"))
PIER=BOX((25,34,34,38))
SEA=(BOX((0,63,34,41))|BOX((0,12,31,33))|BOX((51,63,32,33)))-PIER
BORDER={(x,y) for x,y in BOX((0,W-1,0,H-1)) if x in (0,W-1) or y in (0,H-1)}
SEA_RAIL=({(x,33) for x in range(13,51) if not 25<=x<=34}
          |{(x,y) for x,y in PIER if x in (25,34) or y==38})
CAPS={"inland_path":{(x,0) for x in (52,53,54)},
      "unpaired_north_cliff_path":{(x,0) for x in (13,14,15)}}
OUTER={"nw_food":(9,15),"ne_food":(48,15),"sw_food":(9,23),"se_food":(48,23)}
INNER={"nw_bay":(20,12),"ne_bay":(37,12),"sw_bay":(20,21),"se_bay":(37,21)}
STALL=((1960,1962,1964),(1968,1970,1972),(1984,1369,1988))
# Space beneath the implied awning uses alternating columns and an unobstructed central aisle.
PAVILION=BOX((17,44,10,26))
PIER_FRONT=(29,37)
MAIN_SPINE=BOX((26,33,3,32))
MARKS={"inland":(53,1),"market":(29,17),"quay":(30,32),"pier_front":PIER_FRONT,
       "cliff_foot":(14,1)}
for name,(x,y) in (OUTER|INNER).items():
    MARKS[name]=(x+1,y+3)


def index(q):
    return q[0]+q[1]*W


def geometry():
    floor,blocks,decor=[[0]*(W*H) for _ in range(3)]
    caps=set().union(*CAPS.values())
    for x,y in BOX((0,W-1,0,H-1)):
        q=x,y
        i=index(q)
        t=art.STREET if (q in PAVILION|PIER|MAIN_SPINE or (14<=y<=29 and 6<=x<=55)) else (385,386,387,388,389)
        floor[i]=WATER if q in SEA else t[(x+2*y+x*y)%len(t)]
        blocks[i]=CAP if q in caps else STONE if q in BORDER|SEA_RAIL else 0
    for name,(x0,y0) in (OUTER|INNER).items():
        for y,row in enumerate(STALL,y0):
            for x,tile in enumerate(row,x0):
                q=x,y
                i=index(q)
                cabo.need(floor[i]!=WATER and not blocks[i] and q not in MAIN_SPINE|SEA_RAIL,
                          "booth conflicts with public aisle, sea or boundary")
                blocks[i],decor[i]=STONE,tile
    return floor,blocks,decor


def verify(planes,dry,wet):
    cabo.need(len(planes)==3 and all(len(l)==W*H for l in planes),"malformed port")
    low,mid,high=planes
    p={int(k):v for k,v in dry["passage"].items()}
    z={int(k):v for k,v in dry["priority"].items()}
    cabo.need(dry["palette_id"]==wet["palette_slot"]==1 and dry["table_sha256"]==cabo.TABLE_HASHES
              and wet["pass_table_sha256"]==cabo.TABLE_HASHES["@passages"]
              and wet["palette_name"]=="Outside" and wet["used_passage_nibbles"][str(WATER)]==15,"unproved harbor palette")
    p[WATER]=15
    cabo.need(all(v in p and (v==WATER or p[v]==z[v]==0) for v in low)
              and all(not v or v in p and v in z for l in (mid,high) for v in l),"unreviewed port tile")

    def walk(q,m=15):
        return 0<=q[0]<W and 0<=q[1]<H and all(not l[index(q)] or not p[l[index(q)]]&m for l in planes)

    def paths(start,exclude=frozenset()):
        cabo.need(walk(start) and start not in exclude,"blocked port landmark")
        seen={start:0}
        q=deque([start])
        while q:
            a=q.popleft()
            for dx,dy,leave,enter in cabo.DIR:
                b=(a[0]+dx,a[1]+dy)
                if b not in seen and b not in exclude and walk(a,leave) and walk(b,enter):
                    seen[b]=seen[a]+1
                    q.append(b)
        return seen

    cabo.need(all(mid[index(q)]==CAP for q in set().union(*CAPS.values())),"opened port cap")
    cabo.need(all(not any(walk(q,m) for m in (1,2,4,8)) for q in BORDER),"opened port edge")
    cabo.need({q for q in BOX((0,W-1,0,H-1)) if low[index(q)]==WATER}==SEA
              and all(not walk(q) for q in SEA),"dry or passable ocean")
    cabo.need(all(mid[index(q)]==STONE and not walk(q) for q in SEA_RAIL),"opened inert pier railing")
    cabo.need(all(walk(q) and low[index(q)] in art.STREET for q in MAIN_SPINE),"blocked market aisle")
    expect={}
    for lane in (OUTER,INNER):
        for label,(x0,y0) in lane.items():
            for y,row in enumerate(STALL,y0):
                for x,tile in enumerate(row,x0):
                    q=x,y
                    cabo.need((q in PAVILION)==(lane is INNER) and not walk(q) and mid[index(q)]==STONE,
                              "walkable booth or wrong stall band")
                    expect[index(q)]=tile
    cabo.need({i:v for i,v in enumerate(high) if v}==expect,"missing or misplaced booth footprint")
    home,market,quay,pier=(MARKS[k] for k in ("inland","market","quay","pier_front"))
    all_dry=paths(home)
    cabo.need(set(all_dry)=={q for q in BOX((1,W-2,1,H-2)) if walk(q)},"disconnected port geometry")
    cabo.need(all(q in all_dry and paths(q).get(home)==all_dry[q] for q in MARKS.values()),"missing round trip")
    mouth={(x,34) for x in range(26,34)}
    cabo.need(pier not in paths(quay,mouth),"pier shortcut outside its mouth")
    return len(all_dry),all_dry[market],paths(market)[quay],paths(quay)[pier]


def scope(reg,catalog):
    owners=cabo.validate(reg)
    cabo.need(catalog["owner"]=="paldea","wrong plan owner")
    for mid,slug,code,name in PLANS:
        key="paldea:sv:"+slug
        row=reg["maps"].get(key,{})
        options=[r for r in catalog["maps"] if r["id"]==mid or r["key"]==key]
        cabo.need(owners.get(mid)==key and (row.get("owner"),row.get("state"),row.get("evidence"))
                  ==("paldea","reserved",cabo.PLAN) and options==[
                      {"key":key,"name":name,"source_code":code,"id":mid,"state":"reference_only"}],
                  "Porto Marinada/Cascarrafa/P08 reservation changed")


def proof():
    scope(cabo.json_read(cabo.HERE/"extended_registry.json"),cabo.json_read(cabo.HERE/"paldea_lab_candidate.json"))
    g=geometry()
    cells,market,quay,pier=verify(g,*casa.receipts())
    blob=cabo.pack({"width":W,"height":H},1,g)
    o=cabo.loads(blob).attrs
    cabo.need((o["@width"],o["@height"],o["@tileset_id"])==(W,H,1)
              and not any(o[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and cabo.table(o["@data"],3,W,H,3)==tuple(t for l in g for t in l),"terrain changed in map round-trip")
    return {"port_reference_only":8007,"separate_unlinked_references":[8006,8019],"size":[W,H],
            "connected_dry_tiles":cells,"ocean_tiles":len(SEA),"landmarks":len(MARKS),
            "inland_to_pavilion_steps":market,"pavilion_to_quay_steps":quay,"quay_to_pier_front_steps":pier,
            "outer_booth_footprints":len(OUTER),"inner_booth_footprints":len(INNER),
            "sealed_caps":len(CAPS),"geometry_sha256":cabo.sha(blob),"map_allocations":0,
            "events":0,"transfers":0,"files_written":0,"installed":False,"auction_available":False,
            "vendor_available":False,"boat_travel_available":False}


class Porto(unittest.TestCase):
    def setUp(self):
        self.g=geometry()
        self.r=casa.receipts()

    def test_deterministic_terrain_and_prior_town(self):
        a=proof()
        self.assertEqual(a,proof())
        self.assertEqual((a["outer_booth_footprints"],a["inner_booth_footprints"]),(4,4))
        self.assertEqual(casa.proof()["geometry_sha256"],"a72048a0b676c698f12415d0980896c5710d8d5c901ccf729ab2d9fa709abd31")
        self.assertFalse(a["auction_available"] or a["boat_travel_available"])

    def test_gate_to_external_hills_sealed(self):
        self.g[1][index((53,0))]=0
        with self.assertRaisesRegex(ValueError,"port cap"):
            verify(self.g,*self.r)

    def test_no_land_over_water(self):
        self.g[0][index((55,36))]=652
        with self.assertRaisesRegex(ValueError,"ocean"):
            verify(self.g,*self.r)

    def test_rails_dont_open(self):
        self.g[1][index((25,37))]=0
        with self.assertRaisesRegex(ValueError,"railing"):
            verify(self.g,*self.r)

    def test_no_walk_through_booth_or_fake_aisle(self):
        self.g[1][index((20,12))]=self.g[2][index((20,12))]=0
        with self.assertRaisesRegex(ValueError,"booth"):
            verify(self.g,*self.r)

    def test_central_aisle_is_walking_space(self):
        self.g[1][index((29,17))]=STONE
        with self.assertRaisesRegex(ValueError,"market aisle"):
            verify(self.g,*self.r)

    def test_no_route_or_cascarrafa_hijack(self):
        cat=cabo.json_read(cabo.HERE/"paldea_lab_candidate.json")
        for mid in (8006,8019):
            row=next(x for x in cat["maps"] if x["id"]==mid)
            row["state"]="installed"
            with self.assertRaisesRegex(ValueError,"reservation"):
                scope(cabo.json_read(cabo.HERE/"extended_registry.json"),cat)
            row["state"]="reference_only"


if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Porto))
    if not result.wasSuccessful() or result.testsRun!=7:
        raise SystemExit(1)
    print("MAPID_PALDEA_A11B_PORTO_MARINADA_WATERFRONT_OK "+json.dumps(proof(),sort_keys=True))
