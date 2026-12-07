"""A11a: original Cascarrafa terraces, fountain bridges and inert civic fronts."""
from collections import deque
import json
import unittest

import paldea_a08a_medali_eatery_exterior as medali
import paldea_artazon as art

cabo=art.cabo
W,H=62,42
BOX=medali.box
STONE,CAP=art.STONE,art.CAP
WATER=96
PLANS=((8006,"cascarrafa","C07","Cascarrafa"),
       (8007,"porto_marinada","C08","Porto Marinada"),
       (8034,"asado_desert","named_area","Asado Desert"))
TERRACES={"upper":BOX((1,60,1,12)),"middle":BOX((1,60,14,26)),"lower":BOX((1,60,28,40))}
BOUNDARY=BOX((0,W-1,0,H-1))-set().union(*TERRACES.values())
CAPS={"upper_lift_face": {(49,13),(50,13)}, "lower_lift_face": {(9,27),(10,27)},
      "external_approach": {(x,41) for x in (15,16,17)}}
CANALS=BOX((20,21,14,26))|BOX((40,41,14,26))
BRIDGES={"west":BOX((20,21,20,21)),"east":BOX((40,41,22,23))}
FOUNTAIN={(x,y) for x,y in BOX((29,34,17,22)) if 2*x+y<90 and 2*x+y>74}
FALLS={(x,y) for y in (13,27) for x in (19,20,21,40,41,42)}
WET=(CANALS-set().union(*BRIDGES.values()))|FOUNTAIN|FALLS
GYM_DOOR=(41,8)
STRUCTURES={"gym":((35,3),art.GYM),"west_shopfront":((8,15),medali.SMALL_SHOP),
            "kofu_lounge":((48,15),medali.EATERY),"center":((6,31),art.STAMPS["center"])}
MARKS={"upper":{"gym_front":(38,9),"lift_wait":(49,12)},
       "middle":{"west_shops":(11,19),"fountain_east":(35,20),"lounge_front":(53,20),
                 "upper_lift_wait":(49,14),"lower_lift_wait":(9,26)},
       "lower":{"arrival":(16,40),"center_front":(9,35),"lift_wait":(9,28)}}


def index(q):
    return q[0]+q[1]*W


def geometry():
    floor,block,detail=[[0]*(W*H) for _ in range(3)]
    caps=set().union(*CAPS.values())
    for x,y in BOX((0,W-1,0,H-1)):
        q=x,y
        i=index(q)
        if q in WET:
            floor[i]=WATER
        else:
            t=art.STREET if 3<x<58 and y not in (1,2,39,40) else (385,386,387,388,389)
            floor[i]=t[(x+3*y+x*y)%len(t)]
        block[i]=CAP if q in caps else STONE if q in BOUNDARY else 0
    for _,((ox,oy),stamp) in STRUCTURES.items():
        for y,row in enumerate(stamp,oy):
            for x,tile in enumerate(row,ox):
                n=index((x,y))
                cabo.need(block[n]==detail[n]==0 and floor[n]!=WATER,"facade wrongly overlaps water or tier edge")
                block[n],detail[n]=STONE,tile
    # Palette-authored stone fountain centerpiece inside the nonwalkable basin.
    q=(31,19)
    cabo.need(q in FOUNTAIN,"fountain centerpiece outside its basin")
    block[index(q)]=STONE
    return floor,block,detail


def verify(planes,dry_receipt,wet_receipt):
    cabo.need(len(planes)==3 and all(len(l)==W*H for l in planes),"malformed tower layout")
    low,mid,high=planes
    accepted={int(k):v for k,v in dry_receipt["passage"].items()}
    z={int(k):v for k,v in dry_receipt["priority"].items()}
    wet=wet_receipt["used_passage_nibbles"]
    cabo.need(dry_receipt["palette_id"]==wet_receipt["palette_slot"]==1
              and dry_receipt["table_sha256"]==cabo.TABLE_HASHES
              and wet_receipt["pass_table_sha256"]==cabo.TABLE_HASHES["@passages"]
              and wet_receipt["palette_name"]=="Outside" and wet[str(WATER)]==15
              and all(accepted[int(k)]==v for k,v in wet.items() if int(k) in accepted),"wrong palette source")
    accepted[WATER]=wet[str(WATER)]
    cabo.need(all(t in accepted and (t==WATER or not accepted[t] and not z[t]) for t in low)
              and all(t==0 or t in z and t in accepted for l in (mid,high) for t in l),"unproved tile")

    def walk(q,mask=15):
        return 0<=q[0]<W and 0<=q[1]<H and not any(
            l[index(q)] and accepted[l[index(q)]]&mask for l in planes)

    def paths(start,exclude=frozenset()):
        cabo.need(walk(start) and start not in exclude,"blocked terrace marker")
        reached={start:0}
        pending=deque([start])
        while pending:
            src=pending.popleft()
            for dx,dy,outgoing,incoming in cabo.DIR:
                dst=src[0]+dx,src[1]+dy
                if dst not in reached and dst not in exclude and walk(src,outgoing) and walk(dst,incoming):
                    reached[dst]=reached[src]+1
                    pending.append(dst)
        return reached

    cabo.need(all(mid[index(q)]==CAP for q in set().union(*CAPS.values())),"opened sealed lift or external cap")
    cabo.need(all(not any(walk(q,k) for k in (1,2,4,8)) for q in BOUNDARY),"terrace retaining wall breached")
    cabo.need({q for q in BOX((0,W-1,0,H-1)) if low[index(q)]==WATER}==WET
              and all(not walk(q) for q in WET) and mid[index((31,19))]==STONE,"dry or misplaced water feature")
    cabo.need(all(low[index(q)] in art.STREET and walk(q) for q in set().union(*BRIDGES.values())),
              "fountain bridge crossed by water or blocked")
    cabo.need(all(not t or mid[i]==STONE for i,t in enumerate(high))
              and high[index(GYM_DOOR)]==1996 and not walk(GYM_DOOR),"opened Gym facade")
    counts={}
    for tier,area in TERRACES.items():
        witnesses=list(MARKS[tier].values())
        home=witnesses[0]
        reached=paths(home)
        cabo.need(set(reached)=={q for q in area if walk(q)},"terrace is disconnected or illegally linked")
        cabo.need(all(q in reached and paths(q).get(home)==reached[q] for q in witnesses),
                  "missing local two-way terrace path")
        counts[tier]=len(reached)
    west=MARKS["middle"]["west_shops"]
    fountain=MARKS["middle"]["fountain_east"]
    east=MARKS["middle"]["lounge_front"]
    cabo.need(fountain not in paths(west,BRIDGES["west"]) and east not in paths(fountain,BRIDGES["east"]),
              "canal shortcut bypasses an authored bridge")
    return counts,paths(west)[fountain],paths(fountain)[east]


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
                  "Cascarrafa/Porto Marinada reservation changed")


def receipts():
    return (cabo.json_read(medali.PALETTE),cabo.json_read(cabo.HERE/"paldea_lighthouse_palette_receipt.json"))


def proof():
    scope(cabo.json_read(cabo.HERE/"extended_registry.json"),cabo.json_read(cabo.HERE/"paldea_lab_candidate.json"))
    g=geometry()
    cells,west,east=verify(g,*receipts())
    b=cabo.pack({"width":W,"height":H},1,g)
    o=cabo.loads(b).attrs
    cabo.need((o["@width"],o["@height"],o["@tileset_id"])==(W,H,1)
              and not any(o[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and cabo.table(o["@data"],3,W,H,3)==tuple(t for l in g for t in l),"terrain changed in map round-trip")
    return {"cascarrafa_reference_only":8006,"separate_unlinked_references":[8007,8034],
            "size":[W,H],"dry_cells_per_isolated_terrace":cells,"closed_caps":len(CAPS),
            "middle_terrace_bridges":len(BRIDGES),"wet_cells":len(WET),"fountain_pool_cells":len(FOUNTAIN),
            "west_shops_to_fountain_steps":west,"fountain_to_lounge_steps":east,
            "landmarks":sum(map(len,MARKS.values())),"geometry_sha256":cabo.sha(b),
            "map_allocations":0,"events":0,"transfers":0,"files_written":0,"installed":False,
            "lift_available":False,"kofu_battle_available":False,"auction_available":False}


class Cascarrafa(unittest.TestCase):
    def setUp(self):
        self.g=geometry()
        self.r=receipts()

    def test_terraces_deterministic_and_distinct(self):
        p=proof()
        self.assertEqual(p,proof())
        self.assertEqual(set(p["dry_cells_per_isolated_terrace"]),{"upper","middle","lower"})
        self.assertGreater(p["fountain_pool_cells"],10)
        self.assertFalse(p["lift_available"] or p["auction_available"])

    def test_no_movement_on_lift_face(self):
        self.g[1][index((49,13))]=0
        with self.assertRaisesRegex(ValueError,"sealed lift"):
            verify(self.g,*self.r)

    def test_no_external_desert_bypass(self):
        self.g[1][index((0,30))]=0
        with self.assertRaisesRegex(ValueError,"retaining wall"):
            verify(self.g,*self.r)

    def test_no_drain_fountain_or_add_crossing(self):
        self.g[0][index((31,18))]=652
        self.g[0][index((20,15))]=652
        with self.assertRaisesRegex(ValueError,"water feature"):
            verify(self.g,*self.r)

    def test_no_missing_bridge_tile(self):
        self.g[1][index((20,20))]=STONE
        with self.assertRaisesRegex(ValueError,"bridge"):
            verify(self.g,*self.r)

    def test_no_gym_access(self):
        self.g[1][index(GYM_DOOR)]=0
        with self.assertRaisesRegex(ValueError,"Gym facade"):
            verify(self.g,*self.r)

    def test_no_porto_auction_fusion(self):
        cat=cabo.json_read(cabo.HERE/"paldea_lab_candidate.json")
        next(x for x in cat["maps"] if x["id"]==8007)["state"]="installed"
        with self.assertRaisesRegex(ValueError,"Porto Marinada"):
            scope(cabo.json_read(cabo.HERE/"extended_registry.json"),cat)


if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Cascarrafa))
    if not result.wasSuccessful() or result.testsRun!=7:
        raise SystemExit(1)
    print("MAPID_PALDEA_A11A_CASCARRAFA_TERRACES_OK "+json.dumps(proof(),sort_keys=True))
