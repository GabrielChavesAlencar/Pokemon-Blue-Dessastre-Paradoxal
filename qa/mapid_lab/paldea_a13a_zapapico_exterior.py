"""Paldea A13a original Zapapico exterior among cliffs, with inert services."""
from collections import deque
import json
import unittest

import paldea_artazon as art
import paldea_a08a_medali_eatery_exterior as model
import paldea_a12d_area_six_shoulder as earlier
import paldea_a11a_cascarrafa_terraces as palette

cabo=art.cabo
W,H=60,38
BOX=model.box
STONE,CAP,WATER=palette.STONE,palette.CAP,palette.WATER
PLANS=((8008,"zapapico","C09","Zapapico"),(8023,"province_12","P12","East Province (Area Three)"),
       (8039,"dalizapa_passage","named_area","Dalizapa Passage"))
BORDER={(x,y) for x,y in BOX((0,W-1,0,H-1)) if x in (0,W-1) or y in (0,H-1)}
CAPS={"west_dalizapa_unpaired":{(0,y) for y in (21,22,23)},
      "north_unpaired":{(x,0) for x in (14,15,16)},
      "east_area_three_unpaired":{(W-1,y) for y in (21,22,23)}}
OUTCROPS=(BOX((3,12,2,7))|BOX((23,38,2,6))|BOX((26,35,7,9))|
          BOX((49,55,2,7))|BOX((56,58,26,32))|BOX((16,19,32,36)))
MIDDLE=BOX((22,38,12,23))
BASIN=BOX((27,32,16,19))-{(27,16),(32,16),(27,19),(32,19)}
CENTER_POST=(29,17)
COURT_BASE=BOX((23,43,26,34))
COURT=BOX((24,42,27,33))
COURT_RIM=COURT_BASE-COURT
LINES={q for q in COURT if q[0] in (24,33,42) or q[1] in (27,33)}
ROAD=BOX((1,58,21,23))|BOX((14,16,1,21))|BOX((8,11,23,26))|BOX((51,53,16,21))
SHOPS={"west_center":((6,27),art.STAMPS["center"]),
       "east_center":((49,12),art.STAMPS["center"]),
       "east_cafe":((47,26),model.SMALL_SHOP),
       "rock_side_storefront":((8,11),model.SMALL_SHOP)}
MARKS={"west_edge":(1,22),"east_edge":(58,22),"north_cliff_foot":(15,1),"plaza_fountain":(30,20),
       "rock_foot":(29,11),"west_center_front":(9,26),"east_center_front":(52,16),
       "east_cafe_front":(49,30),"court_lookout":(33,25),"rock_shop_front":(10,15)}


def index(q):
    return q[0]+q[1]*W


def expected_stamps():
    formed={}
    for name,((a,b),stamp) in SHOPS.items():
        for y,row in enumerate(stamp,b):
            for x,tile in enumerate(row,a):
                q=x,y
                cabo.need(q not in formed and q not in ROAD|BORDER|BASIN|COURT_BASE|OUTCROPS|set(MARKS.values()),
                          "facade invades protected town role")
                formed[q]=tile
    return formed


def geometry():
    low,mid,high=[[0]*(W*H) for _ in range(3)]
    cap=set().union(*CAPS.values())
    stamps=expected_stamps()
    for x,y in BOX((0,W-1,0,H-1)):
        q=x,y
        n=index(q)
        t=art.STREET if q in ROAD|MIDDLE|COURT else (385,386,387,388,389)
        low[n]=WATER if q in BASIN else 653 if q in LINES else t[(x+3*y+x*y)%len(t)]
        mid[n]=CAP if q in cap|COURT_RIM else STONE if q in OUTCROPS|BORDER|{CENTER_POST}|stamps.keys() else 0
        high[n]=stamps.get(q,0)
    return low,mid,high


def verify(planes,dry,wet):
    cabo.need(len(planes)==3 and all(len(l)==W*H for l in planes),"malformed Zapapico preview")
    low,mid,high=planes
    p={int(k):v for k,v in dry["passage"].items()}
    z={int(k):v for k,v in dry["priority"].items()}
    cabo.need(dry["palette_id"]==wet["palette_slot"]==1 and dry["table_sha256"]==cabo.TABLE_HASHES
              and wet["pass_table_sha256"]==cabo.TABLE_HASHES["@passages"]
              and wet["used_passage_nibbles"][str(WATER)]==15 and wet["palette_name"]=="Outside",
              "missing audited Kanto geometry palette")
    p[WATER]=15
    cabo.need(all(t in p and (t==WATER or p[t]==z[t]==0) for t in low)
              and all(not t or t in p and t in z for l in (mid,high) for t in l),"unreviewed tile")

    def walk(q,bit=15):
        return 0<=q[0]<W and 0<=q[1]<H and all(not l[index(q)] or not p[l[index(q)]]&bit for l in planes)

    def path(seed):
        cabo.need(walk(seed),"blocked witness")
        found={seed:0}
        todo=deque([seed])
        while todo:
            src=todo.popleft()
            for dx,dy,leave,enter in cabo.DIR:
                dst=src[0]+dx,src[1]+dy
                if dst not in found and walk(src,leave) and walk(dst,enter):
                    found[dst]=found[src]+1
                    todo.append(dst)
        return found

    cabo.need(all(mid[index(q)]==CAP for q in set().union(*CAPS.values())),"opened unpaired approach")
    cabo.need(all(not any(walk(q,d) for d in (1,2,4,8)) for q in BORDER|OUTCROPS),"opened cliff or town boundary")
    cabo.need(all(mid[index(q)]==CAP and not walk(q) for q in COURT_RIM),"opened inert court rim")
    cabo.need({q for q in BOX((0,W-1,0,H-1)) if low[index(q)]==WATER}==BASIN
              and all(not walk(q) for q in BASIN) and mid[index(CENTER_POST)]==STONE,"drained or altered fountain")
    stamp=expected_stamps()
    cabo.need(stamp=={q:high[index(q)] for q in BOX((0,W-1,0,H-1)) if high[index(q)]},
              "changed exterior motifs")
    cabo.need(all(mid[index(q)]==STONE and not walk(q) for q in stamp),"walkable storefront")
    west,east,fountain=(MARKS[k] for k in ("west_edge","east_edge","plaza_fountain"))
    seen=path(west)
    court=path((33,29))
    cabo.need(set(court)==COURT and not seen.keys()&court.keys()
              and set(seen)=={q for q in BOX((1,W-2,1,H-2))-COURT if walk(q)},"town mixed with sealed court or dry island")
    cabo.need(all(q in seen and path(q).get(west)==seen[q] for q in MARKS.values()),"missing round trip")
    return len(seen),seen[east],path(MARKS["east_center_front"])[fountain]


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
                  "changed Zapapico or neighboring reservation")


def proof():
    own(cabo.json_read(cabo.HERE/"extended_registry.json"),cabo.json_read(cabo.HERE/"paldea_lab_candidate.json"))
    g=geometry()
    dry,cross,fount=verify(g,*palette.receipts())
    b=cabo.pack({"width":W,"height":H},1,g)
    attrs=cabo.loads(b).attrs
    cabo.need((attrs["@width"],attrs["@height"],attrs["@tileset_id"])==(W,H,1)
              and not any(attrs[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and cabo.table(attrs["@data"],3,W,H,3)==tuple(t for l in g for t in l),"unexpected portal after map conversion")
    return {"zapapico_reference_only":8008,"separate_unlinked_references":[8023,8039],"size":[W,H],
            "connected_dry_cells":dry,"east_to_west_steps_each_way":cross,"east_center_to_fountain_steps":fount,
            "sealed_court_tiles":len(COURT),"fountain_tiles":len(BASIN),"inert_facades":len(SHOPS),"landmarks":len(MARKS),
            "sealed_caps":len(CAPS),"geometry_sha256":cabo.sha(b),"map_allocations":0,"events":0,
            "transfers":0,"files_written":0,"armor_exchange_available":False,"services_available":False,
            "native_gameplay_tested":False,"installed":False}


class Zapapico(unittest.TestCase):
    def setUp(self):
        self.grid=geometry()
        self.r=palette.receipts()

    def remove(self,q,error):
        self.grid[1][index(q)]=0
        with self.assertRaisesRegex(ValueError,error):
            verify(self.grid,*self.r)

    def test_new_terrain_keeps_neighbor_history(self):
        p=proof()
        self.assertEqual(p,proof())
        self.assertEqual((p["fountain_tiles"],p["sealed_court_tiles"]),(20,133))
        self.assertFalse(p["armor_exchange_available"] or p["services_available"])
        prior=earlier.proof()
        self.assertEqual(prior["geometry_sha256"],"ce3a147d29501b24d7cb2e52ee85d39bf3b1b9f24251695980c8704edb81804a")

    def test_no_east_province_three_crossing(self):
        self.remove((W-1,22),"unpaired approach")

    def test_no_north_dalizapa_crossing(self):
        self.remove((15,0),"unpaired approach")

    def test_no_rock_bypass(self):
        self.remove((28,9),"opened cliff")

    def test_no_interaction_surface_at_fountain(self):
        self.grid[0][index((29,18))]=652
        with self.assertRaisesRegex(ValueError,"altered fountain"):
            verify(self.grid,*self.r)

    def test_no_court_unlock(self):
        self.remove((33,26),"inert court rim")

    def test_no_automatic_center_open(self):
        self.remove((52,15),"walkable storefront")


if __name__=="__main__":
    outcome=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Zapapico))
    if not outcome.wasSuccessful() or outcome.testsRun!=7:
        raise SystemExit(1)
    print("MAPID_PALDEA_A13A_ZAPAPICO_EXTERIOR_OK "+json.dumps(proof(),sort_keys=True))
