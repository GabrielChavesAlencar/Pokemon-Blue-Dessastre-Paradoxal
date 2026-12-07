"""A07h: dry public promenade around an inaccessible Levincia court study."""
from collections import deque
import json
import unittest

import paldea_a07g_levincia_south as south

art, cabo = south.art, south.cabo
rect = south.earlier.rect
W, H = 38, 30
STONE, CAP = art.STONE, art.CAP
A07G_SHA = "633ef86302f1a9281bf28ad9958be9072234ad90fc249f2aa0988bbb42464faa"
COURT = rect((11,26,10,19))
RAIL = (rect((10,27,9,20)) - COURT)
POSTS = {(10,9),(27,9),(10,20),(27,20)}
PAVEMENT = (rect((7,30,5,24)) | rect((17,20,1,5)) | rect((17,20,24,28))) - (COURT | RAIL)
CAPS = {"north_district_unpaired": {(x,0) for x in range(17,21)},
        "south_district_unpaired": {(x,29) for x in range(17,21)}}
MARKS = {"approach_south": (18,28), "north_turn": (18,1),
         "west_spectator_walkway": (7,14), "east_spectator_walkway": (30,14)}
INTERIOR_MARKINGS = {(x,y) for x,y in COURT if x in (11,18,19,26) or y in (10,19)}


def idx(pos):
    x,y=pos
    return x+y*W


def geometry():
    floor=[385+(x+2*y+x*y)%5 for y in range(H) for x in range(W)]
    walls=[STONE]*(W*H)
    trim=[0]*(W*H)
    for x,y in PAVEMENT:
        floor[idx((x,y))]=art.STREET[(x+y)%len(art.STREET)]
        walls[idx((x,y))]=0
    for x,y in COURT:
        # Static court texture, not a playable or registered battle floor.
        floor[idx((x,y))]=655 if (x,y) in INTERIOR_MARKINGS else 652
    for node in RAIL:
        walls[idx(node)]=CAP
    for node in POSTS:
        trim[idx(node)]=1962  # original ornamental placement on solid tile
    for points in CAPS.values():
        for node in points:
            walls[idx(node)]=CAP
    return [floor,walls,trim]


def verify(planes, receipt):
    cabo.need(len(planes)==3 and all(len(plane)==W*H for plane in planes),"malformed stage")
    ground, walls, trim = planes
    passes={int(k):v for k,v in receipt["passage"].items()}
    priority={int(k):v for k,v in receipt["priority"].items()}
    cabo.need(receipt["palette_id"]==1 and receipt["table_sha256"]==cabo.TABLE_HASHES
              and all(key==0 or key in passes and key in priority for layer in planes for key in layer),
              "unreviewed Kanto stage tile")

    def walkable(pos,mask=15):
        x,y=pos
        return (0<=x<W and 0<=y<H
                and not any(v and passes[v]&mask for v in (layer[idx(pos)] for layer in planes)))

    def visit(seed):
        cabo.need(walkable(seed),"blocked viewing mark")
        q,seen=deque([seed]),{seed:0}
        while q:
            x,y=pos=q.popleft()
            for dx,dy,a,b in cabo.DIR:
                t=x+dx,y+dy
                if t not in seen and walkable(pos,a) and walkable(t,b):
                    seen[t]=seen[pos]+1
                    q.append(t)
        return seen

    for node in COURT | RAIL:
        cabo.need(not any(walkable(node,b) for b in (1,2,4,8)),"opened arena or rail")
    for node in COURT:
        expected=655 if node in INTERIOR_MARKINGS else 652
        cabo.need(ground[idx(node)]==expected,"changed dry court geometry")
    for role,points in CAPS.items():
        cabo.need(all(walls[idx(node)]==CAP and not walkable(node) for node in points),"altered cap "+role)
    cabo.need({(i%W,i//W) for i,value in enumerate(trim) if value}==POSTS
              and all(trim[idx(q)]==1962 and priority[trim[idx(q)]]>0 and not walkable(q) for q in POSTS),
              "floating or passable ornamental post")
    all_dry={node for node in rect((0,W-1,0,H-1)) if walkable(node)}
    cabo.need(all_dry==PAVEMENT,"unexpected walkable exterior")
    west,east=MARKS["west_spectator_walkway"],MARKS["east_spectator_walkway"]
    a,b=visit(west),visit(east)
    cabo.need(set(a)==PAVEMENT and set(b)==PAVEMENT and a[east]==b[west]
              and all(q in a and q in b for q in MARKS.values()),"broken walkway loop")
    cabo.need(not any(court in a for court in COURT),"unexpected arena access")
    return len(a),a[east]


def proof():
    preceding=south.proof()
    cabo.need(preceding["sha256"]==A07G_SHA and not preceding["installed"] and not preceding["transfers"],
              "south Levincia study must remain separate")
    receipt=cabo.json_read(south.earlier.PALETTE)
    grid=geometry()
    dry,distance=verify(grid,receipt)
    blob=cabo.pack({"width":W,"height":H},1,grid)
    native=cabo.loads(blob).attrs
    cabo.need((native["@width"],native["@height"],native["@tileset_id"])==(W,H,1)
              and not any(native[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and cabo.table(native["@data"],3,W,H,3)==tuple(x for layer in grid for x in layer),
              "in-memory map has events, runtime behavior or changed terrain")
    return {"city_reference_only":8005,"stage_map_id":None,"size":[W,H],"dry_cells":dry,
            "viewing_steps_each_way":distance,"blocked_court_cells":len(COURT),
            "decoration_posts":len(POSTS),"closed_directions":len(CAPS),"sha256":cabo.sha(blob),
            "south_sha_unchanged":preceding["sha256"],"map_allocations":0,"transfers":0,"events":0,
            "battle_available":False,"gym_test_implemented":False,"files_written":0,
            "installed":False,"native_gameplay_tested":False}


class A07h(unittest.TestCase):
    def setUp(self):
        self.palette=cabo.json_read(south.earlier.PALETTE)
        self.g=geometry()

    def test_deterministic_preview(self):
        a=proof()
        self.assertEqual(a,proof())
        self.assertEqual(a["blocked_court_cells"],160)
        self.assertIsNone(a["stage_map_id"])
        self.assertFalse(a["battle_available"])

    def test_reject_open_arena_floor(self):
        self.g[1][idx((18,15))]=0
        with self.assertRaisesRegex(ValueError,"opened arena or rail"):
            verify(self.g,self.palette)

    def test_reject_open_railing(self):
        self.g[1][idx((19,20))]=0
        with self.assertRaisesRegex(ValueError,"opened arena or rail"):
            verify(self.g,self.palette)

    def test_reject_open_south_terminal(self):
        self.g[1][idx((17,29))]=0
        with self.assertRaisesRegex(ValueError,"altered cap"):
            verify(self.g,self.palette)

    def test_reject_blocked_public_pavement(self):
        self.g[1][idx((18,25))]=STONE
        with self.assertRaisesRegex(ValueError,"unexpected walkable exterior"):
            verify(self.g,self.palette)

    def test_reject_extra_open_edge(self):
        self.g[1][idx((37,16))]=0
        with self.assertRaisesRegex(ValueError,"unexpected walkable exterior"):
            verify(self.g,self.palette)

    def test_reject_moved_post(self):
        self.g[2][idx((10,9))]=0
        self.g[2][idx((9,9))]=1962
        with self.assertRaisesRegex(ValueError,"ornamental post"):
            verify(self.g,self.palette)


if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(A07h))
    if not result.wasSuccessful() or result.testsRun!=7:
        raise SystemExit(1)
    print("MAPID_PALDEA_A07H_LEVINCIA_COURT_PROMENADE_OK "+json.dumps(proof(),sort_keys=True))
