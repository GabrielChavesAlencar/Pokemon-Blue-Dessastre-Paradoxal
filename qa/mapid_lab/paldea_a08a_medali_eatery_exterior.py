"""A08a: author the independent Medali town square and Treasure Eatery exterior."""
from collections import deque
import json
import unittest

import paldea_artazon as art

cabo = art.cabo
W, H = 58, 40
ID, KEY = 8009, "paldea:sv:medali"
STONE, CAP = art.STONE, art.CAP
RESTAURANT_DOOR = (44, 12)
PALETTE = cabo.HERE / "paldea_artazon_palette_receipt.json"
MARKS = {"south_approach": (10,38), "center_frontage": (10,13), "market_square": (28,22),
         "eatery_frontage": (44,13), "north_turnaround": (25,4), "east_service_walk": (50,28)}
# These are authored study terminals, not canonical coordinates or linked edges.
CAPS = {"separated_west_province_approach": {(x,39) for x in (9,10,11)},
        "unpaired_north_approach": {(x,0) for x in (24,25,26)}}
ROADS = ((8,11,13,38),(5,51,27,29),(20,36,16,25),(25,29,24,27),
         (23,26,4,16),(40,48,13,24),(35,43,21,24))
PLANTERS={(19,17),(19,24),(38,27),(38,29),(18,31),(21,32),(24,31)}
# Noninteractive authored exterior only. No floor plan, door event or Larry.
EATERY = (
    (1960,1961,1962,1962,1962,1962,1962,1962,1962,1963,1964),
    (1968,1969,1970,1970,1970,1970,1970,1970,1970,1971,1972),
    (1976,1977,1978,1978,1978,1978,1978,1978,1978,1979,1980),
    (1984,1985,1369,1985,1370,1430,1369,1985,1370,1987,1988),
    (1992,1994,1994,1995,1994,1996,1994,1995,1994,1994,1996),
)
SMALL_SHOP = (
    (1960,1961,1962,1962,1963,1964),
    (1968,1969,1970,1970,1971,1972),
    (1976,1977,1978,1978,1979,1980),
    (1992,1994,1995,1994,1995,1996),
)
STRUCTURES = (("center",(7,9),art.STAMPS["center"]),("eatery",(39,8),EATERY),
              ("northwest_storefront",(16,7),SMALL_SHOP),
              ("southeast_storefront",(45,32),SMALL_SHOP))


def index(point):
    x,y=point
    return x+y*W


def box(bounds):
    a,b,c,d=bounds
    return {(x,y) for y in range(c,d+1) for x in range(a,b+1)}


def geometry():
    floor=[385+(x+2*y+x*y)%5 for y in range(H) for x in range(W)]
    walls, details=[0]*(W*H),[0]*(W*H)
    for x,y in box((0,W-1,0,H-1)):
        if x in (0,W-1) or y in (0,H-1):
            walls[index((x,y))]=STONE
    for street in ROADS:
        for x,y in box(street):
            n=index((x,y))
            cabo.need(walls[n]==0, "street opens an exterior border")
            floor[n]=art.STREET[(x+3*y)%len(art.STREET)]
    for _,(x0,y0),stamp in STRUCTURES:
        for y,row in enumerate(stamp,y0):
            for x,tile in enumerate(row,x0):
                if tile:
                    n=index((x,y))
                    cabo.need(not walls[n] and not details[n] and floor[n] in range(385,390),
                              "facade intersects street, another structure or boundary")
                    walls[n],details[n]=STONE,tile
    for x,y in PLANTERS:
        n=index((x,y))
        # Two detached planters use the paved eastern fringe, never the
        # cross-town through-lane at y=28 or any required standing square.
        cabo.need(walls[n]==details[n]==0 and y!=28 and (x,y) not in MARKS.values(),
                  "planter blocks a route marker")
        walls[n]=STONE
    for points in CAPS.values():
        for pos in points:
            n=index(pos)
            cabo.need(walls[n]==STONE, "proposed cap is not on a previously sealed edge")
            walls[n]=CAP
    return [floor,walls,details]


def verify(planes, receipt):
    cabo.need(len(planes)==3 and all(len(layer)==W*H for layer in planes),"malformed town grid")
    floor,walls,details=planes
    p={int(k):v for k,v in receipt["passage"].items()}
    z={int(k):v for k,v in receipt["priority"].items()}
    cabo.need(receipt["palette_id"]==1 and receipt["table_sha256"]==cabo.TABLE_HASHES
              and all(v==0 or v in p and v in z for layer in planes for v in layer),"unreviewed native tile")
    cabo.need(all(floor), "blank ground not allowed")

    def walkable(pos, flags=15):
        x,y=pos
        return (0<=x<W and 0<=y<H
                and not any(v and p[v]&flags for v in (layer[index(pos)] for layer in planes)))

    def paths(seed):
        cabo.need(walkable(seed), "blocked landmark")
        seen,q={seed:0},deque([seed])
        while q:
            x,y=pos=q.popleft()
            for dx,dy,a,b in cabo.DIR:
                dst=x+dx,y+dy
                if dst not in seen and walkable(pos,a) and walkable(dst,b):
                    seen[dst]=seen[pos]+1
                    q.append(dst)
        return seen

    for x,y in box((0,W-1,0,H-1)):
        pos=(x,y)
        if x in (0,W-1) or y in (0,H-1):
            cabo.need(not any(walkable(pos,bit) for bit in (1,2,4,8)),"opened town frontier")
        if details[index(pos)]:
            cabo.need(walls[index(pos)]==STONE and not walkable(pos),"walkable facade footprint")
    for name,points in CAPS.items():
        cabo.need(all(walls[index(pos)]==CAP for pos in points),"changed sealed cap "+name)
    cabo.need(walls[index(RESTAURANT_DOOR)]==STONE and details[index(RESTAURANT_DOOR)]==1996
              and not walkable(RESTAURANT_DOOR) and walkable(MARKS["eatery_frontage"]),
              "Treasure Eatery door must remain a noninteractive closed facade")
    home=MARKS["south_approach"]
    dry=paths(home)
    cabo.need(set(dry)=={pos for pos in box((1,W-2,1,H-2)) if walkable(pos)},"isolated town cell")
    for label,pos in MARKS.items():
        cabo.need(pos in dry and paths(pos).get(home)==dry[pos], "missing bidirectional sidewalk "+label)
    return len(dry),dry[MARKS["eatery_frontage"]]


def check_scope(registry,candidates):
    owners=cabo.validate(registry)
    plans=((ID,KEY,"C10","Medali"),(8020,"paldea:sv:province_09","P09","West Province (Area Three)"),
           (8050,"paldea:sv:zero_gate","named_area","Zero Gate"))
    cabo.need(candidates["owner"]=="paldea","wrong plan owner")
    for mid,key,code,name in plans:
        expected={"key":key,"name":name,"source_code":code,"id":mid,"state":"reference_only"}
        local=[row for row in candidates["maps"] if row["key"]==key or row["id"]==mid]
        reserved=registry["maps"].get(key,{})
        cabo.need(owners.get(mid)==key and local==[expected]
                  and (reserved.get("owner"),reserved.get("state"),reserved.get("evidence"))==
                      ("paldea","reserved",cabo.PLAN),
                  "changed Medali, P09 or Zero Gate reservation")


def proof():
    check_scope(cabo.json_read(cabo.HERE/"extended_registry.json"),
                cabo.json_read(cabo.HERE/"paldea_lab_candidate.json"))
    receipt=cabo.json_read(PALETTE)
    grid=geometry()
    cells,steps=verify(grid,receipt)
    blob=cabo.pack({"width":W,"height":H},1,grid)
    out=cabo.loads(blob).attrs
    cabo.need((out["@width"],out["@height"],out["@tileset_id"])==(W,H,1)
              and not any(out[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and cabo.table(out["@data"],3,W,H,3)==tuple(v for layer in grid for v in layer),
              "changed behavior or dimensions after map format round-trip")
    return {"map_reference_only":ID,"size":[W,H],"connected_dry_cells":cells,"landmarks":len(MARKS),
            "dry_steps_each_way_to_eatery_facade":steps,"reserved_neighbors_not_linked":[8020,8050],
            "closed_caps":len(CAPS),"facades":len(STRUCTURES),"sha256":cabo.sha(blob),
            "map_allocations":0,"transfers":0,"events":0,"files_written":0,"installed":False,
            "native_gameplay_tested":False,"larry_battle_available":False,"secret_menu_implemented":False}


class A08a(unittest.TestCase):
    def setUp(self):
        self.grid=geometry()
        self.receipt=cabo.json_read(PALETTE)

    def test_closed_authored_exterior(self):
        a=proof()
        self.assertEqual(a,proof())
        self.assertGreater(a["connected_dry_cells"],1600)
        self.assertEqual(a["facades"],4)
        self.assertFalse(a["secret_menu_implemented"])

    def test_no_boundary_exit(self):
        self.grid[1][index((10,39))]=0
        with self.assertRaisesRegex(ValueError,"opened town frontier"):
            verify(self.grid,self.receipt)

    def test_no_eatery_entry(self):
        n=index(RESTAURANT_DOOR)
        self.grid[1][n]=self.grid[2][n]=0
        with self.assertRaisesRegex(ValueError,"noninteractive closed facade"):
            verify(self.grid,self.receipt)

    def test_no_walk_through_roof(self):
        self.grid[1][index((40,8))]=0
        with self.assertRaisesRegex(ValueError,"walkable facade footprint"):
            verify(self.grid,self.receipt)

    def test_no_blocked_eatery_frontage(self):
        self.grid[1][index(MARKS["eatery_frontage"])]=STONE
        with self.assertRaisesRegex(ValueError,"closed facade"):
            verify(self.grid,self.receipt)

    def test_no_automatic_link_to_zero_gate(self):
        catalog=cabo.json_read(cabo.HERE/"paldea_lab_candidate.json")
        row=next(item for item in catalog["maps"] if item["id"]==8050)
        row["state"]="installed"
        with self.assertRaisesRegex(ValueError,"Zero Gate reservation"):
            check_scope(cabo.json_read(cabo.HERE/"extended_registry.json"),catalog)

    def test_unrecognized_tile_refused(self):
        self.grid[0][index(MARKS["market_square"])]=9000
        with self.assertRaisesRegex(ValueError,"unreviewed native tile"):
            verify(self.grid,self.receipt)


if __name__=="__main__":
    outcome=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(A08a))
    if not outcome.wasSuccessful() or outcome.testsRun!=7:
        raise SystemExit(1)
    print("MAPID_PALDEA_A08A_MEDALI_CLOSED_EATERY_EXTERIOR_OK "+json.dumps(proof(),sort_keys=True))
