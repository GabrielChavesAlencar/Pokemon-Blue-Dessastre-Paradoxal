"""A08b: two detached layouts of one authored Treasure Eatery seating hall."""
from collections import deque
import json
import unittest
import paldea_academy_foyer as indoor
import paldea_a08a_medali_eatery_exterior as outside

cabo = indoor.cabo
W,H=34,25
PALETTE=cabo.HERE/"paldea_academy_foyer_palette_receipt.json"
EXTERIOR_SHA="04c345ef515232674a8647e0f82ce42eeaaca69b1887a9c55bcce44ce028d4fd"
FLOOR=(387,395,396,397,398)
box=outside.box
ENTRY=(16,24)
PUBLIC=(16,22)
KITCHEN=box((8,25,3,6))
BORDER={(x,y) for x,y in box((0,W-1,0,H-1)) if x in (0,W-1) or y in (0,1,2,H-1)}
WALLS=BORDER|{(x,y) for x in (7,26) for y in range(3,7)}
COUNTER={(x,7):459+x%4 for x in range(7,27)}
BENCHES={(x,y):(536,537,538)[x%3] for x in (*range(3,7),*range(27,31)) for y in (11,16)}
HALL=box((9,24,10,20))
TABLES={q:(525,526)[sum(q)%2] for x in (10,20) for y in (12,17) for q in box((x,x+3,y,y+1))}
MARKINGS=({(x,y) for x in range(10,24) for y in (11,19)}
          | {(x,y) for x in (10,16,17,23) for y in range(12,19)})
MARKS={"ordinary_arrival":PUBLIC,"counter_front":(16,8),"west_bench_side":(5,12),
       "east_bench_side":(28,12),"center_aisle":(16,15)}


def idx(node):
    return node[0]+node[1]*W


def geometry(mode):
    cabo.need(mode in ("dining","stage"),"bad study mode")
    groups=(WALLS,set(COUNTER),set(BENCHES),set(TABLES),KITCHEN)
    cabo.need(sum(map(len,groups))==len(set().union(*groups))
              and set(TABLES)|MARKINGS<=HALL
              and not HALL & (WALLS|set(COUNTER)|set(BENCHES)|KITCHEN),"overlapping interior roles")
    base=[FLOOR[(2*x+y+x*y)%len(FLOOR)] for y in range(H) for x in range(W)]
    fixed={q:indoor.WALL for q in WALLS}|COUNTER|BENCHES
    if mode=="dining":
        fixed|=TABLES
    else:
        for q in MARKINGS:
            base[idx(q)]=395 if base[idx(q)]!=395 else 398
    return [base,[fixed.get((x,y),0) for y in range(H) for x in range(W)],[0]*(W*H)]


def verify(g,receipt,mode):
    cabo.need(len(g)==3 and all(len(a)==W*H for a in g) and mode in ("dining","stage"),"malformed layout")
    p={int(k):v for k,v in receipt["passage"].items()}
    z={int(k):v for k,v in receipt["priority"].items()}
    cabo.need(receipt["anchor_map"]=="Data/Map029.rxdata" and receipt["anchor_name"]=="Pewter Museum"
              and receipt["table_sha256"]==indoor.TABLES and receipt["proof"]["palette_id"]==indoor.SLOT
              and receipt["proof"]["palette_art_sha256"]==indoor.ART_SHA and not any(g[2])
              and all(tile in FLOOR and p[tile]&15==0 and z[tile]==0 for tile in g[0])
              and all(not tile or tile in p and p[tile]&15==15 and z[tile]==0 for tile in g[1]),
              "unreviewed indoor tile data")

    def passable(q,flags=15):
        x,y=q
        return (0<=x<W and 0<=y<H and not any(v and p[v]&flags for v in (layer[idx(q)] for layer in g)))

    def walk(seed):
        cabo.need(passable(seed),"blocked study marker")
        todo,found=deque([seed]),{seed:0}
        while todo:
            x,y=a=todo.popleft()
            for dx,dy,outgoing,incoming in cabo.DIR:
                b=x+dx,y+dy
                if b not in found and passable(a,outgoing) and passable(b,incoming):
                    found[b]=found[a]+1
                    todo.append(b)
        return found

    cabo.need(all(g[1][idx(q)]==indoor.WALL and not passable(q) for q in WALLS),
              "perimeter, entrance and fixed walls must stay sealed")
    for parts,label in ((COUNTER,"service counter"),(BENCHES,"ordinary benches")):
        cabo.need(all(g[1][idx(q)]==c and not passable(q) for q,c in parts.items()),label+" changed")
    cabo.need(all(g[1][idx(q)]==(c if mode=="dining" else 0) for q,c in TABLES.items()),
              "incorrect movable dining furniture")
    public,staff=walk(PUBLIC),walk((9,4))
    expected={q for q in box((0,W-1,0,H-1)) if passable(q)}-KITCHEN
    cabo.need(set(public)==expected and set(staff)==KITCHEN and not set(public)&KITCHEN,
              "public or private walkway leaks or is split")
    for name,q in MARKS.items():
        cabo.need(q in public and walk(q).get(PUBLIC)==public[q],"no dry return "+name)
    if mode=="stage":
        cabo.need(HALL<=set(public),"cleared hall is not open in mock layout")
    return len(public),len(staff),public[MARKS["counter_front"]]


def diff(dining,stage):
    observed=[{(j%W,j//W) for j,(a,b) in enumerate(zip(layer_a,layer_b)) if a!=b}
              for layer_a,layer_b in zip(dining,stage)]
    cabo.need(observed==[MARKINGS,set(TABLES),set()],"variant changes outside intended seating")


def pack(planes):
    blob=cabo.pack({"width":W,"height":H},indoor.SLOT,planes)
    q=cabo.loads(blob).attrs
    cabo.need((q["@width"],q["@height"],q["@tileset_id"])==(W,H,indoor.SLOT)
              and not any(q[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and cabo.table(q["@data"],3,W,H,3)==tuple(v for layer in planes for v in layer),
              "round-trip modified geometry or activated runtime data")
    return cabo.sha(blob)


def proof():
    ext=outside.proof()
    cabo.need(ext["sha256"]==EXTERIOR_SHA and not (ext["installed"] or ext["transfers"]),
              "exterior study must stay unchanged and unlinked")
    rec=cabo.json_read(PALETTE)
    d,s=geometry("dining"),geometry("stage")
    diff(d,s)
    a,b=verify(d,rec,"dining"),verify(s,rec,"stage")
    cabo.need(a[0]+len(TABLES)==b[0] and a[1:]==b[1:],"staging must preserve ordinary service")
    return {"map_id":None,"city_reference_only":8009,"size":[W,H],"palette_slot":indoor.SLOT,
            "dining_public_cells":a[0],"staging_public_cells":b[0],"sealed_kitchen_cells":a[1],
            "counter_steps_each_way":a[2],"fixed_bench_tiles":len(BENCHES),
            "removable_table_tiles":len(TABLES),"seating_footprint_tiles":len(HALL),
            "dining_sha256":pack(d),"staging_sha256":pack(s),"exterior_sha_unchanged":ext["sha256"],
            "events":0,"transfers":0,"allocations":0,"files_written":0,"installed":False,
            "native_gameplay_tested":False,"secret_menu_implemented":False,"battle_available":False}


class Eatery(unittest.TestCase):
    def setUp(self):
        self.r=cabo.json_read(PALETTE)
        self.d,self.s=geometry("dining"),geometry("stage")

    def test_two_static_layouts(self):
        r=proof()
        self.assertEqual(r,proof())
        self.assertEqual(r["staging_public_cells"]-r["dining_public_cells"],32)
        self.assertIsNone(r["map_id"])
        self.assertFalse(r["battle_available"])

    def test_sealed_door(self):
        self.d[1][idx(ENTRY)]=0
        with self.assertRaisesRegex(ValueError,"entrance"):
            verify(self.d,self.r,"dining")

    def test_counter_isolation(self):
        self.s[1][idx((16,7))]=0
        with self.assertRaisesRegex(ValueError,"service counter"):
            verify(self.s,self.r,"stage")

    def test_ordinary_bench_stays(self):
        self.s[1][idx((3,11))]=0
        with self.assertRaisesRegex(ValueError,"ordinary benches"):
            verify(self.s,self.r,"stage")

    def test_dining_table_cannot_disappear(self):
        self.d[1][idx((10,12))]=0
        with self.assertRaisesRegex(ValueError,"movable dining furniture"):
            verify(self.d,self.r,"dining")

    def test_stage_table_cannot_remain(self):
        self.s[1][idx((10,12))]=525
        with self.assertRaisesRegex(ValueError,"movable dining furniture"):
            verify(self.s,self.r,"stage")

    def test_no_changes_to_ordinary_public_path(self):
        n=idx((8,12))
        self.s[0][n]=395 if self.s[0][n]!=395 else 398
        with self.assertRaisesRegex(ValueError,"outside intended seating"):
            diff(self.d,self.s)


if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Eatery))
    if not result.wasSuccessful() or result.testsRun!=7:
        raise SystemExit(1)
    print("MAPID_PALDEA_A08B_TREASURE_EATERY_DUAL_LAYOUT_OK "+json.dumps(proof(),sort_keys=True))
