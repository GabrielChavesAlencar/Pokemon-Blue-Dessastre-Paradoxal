"""A10a: authored Glaseado ski staging/slope geometry; no mechanics or placement."""
from collections import deque
import json
import unittest

import paldea_a08a_medali_eatery_exterior as medali
import paldea_artazon as art

cabo=art.cabo
W,H=50,42
BOX=medali.box
STONE,CAP=art.STONE,art.CAP
PLANS=((8041,"glaseado_gym","named_area","Glaseado Gym"),
       (8040,"glaseado_mountain","named_area","Glaseado Mountain"),
       (8011,"montenevera","C12","Montenevera"))
# Hand-authored turn profile, not traced coordinates, gate count or elevation.
PROFILE=(14,14,14,15,16,17,18,19,20,21,22,22,21,20,19,18,17,16,15,14,13,
         13,14,15,16,17,18,19,20,21,21)
SLOPE_ROWS={y:set(range(cx-4,cx+5)) for y,cx in enumerate(PROFILE,9)}
SLOPE={(x,y) for y,cols in SLOPE_ROWS.items() for x in cols}
FORECOURT=BOX((5,44,1,7))
CAPS={
    "start": {(x,8) for x in (13,14,15)},
    "finish": {(x,40) for x in (20,21,22)},
    "unpaired_mountain": {(x,0) for x in (40,41,42)},
}
FRONT={"arrival":(41,1),"gym":(37,7),"center":(23,7),"launch_wait":(14,7)}
SLOPE_MARKS={"launch":(14,9),"finish":(21,39)}
GATES={y:(cx+delta-2,cx+delta+2) for y,delta in ((13,1),(19,-1),(25,1),(31,-1),(36,1))
       for cx in (PROFILE[y-9],)}
POSTS={(x,y) for y,cols in GATES.items() for x in cols}
SIGNAL={(x,y) for y,(a,b) in GATES.items() for x in range(a+1,b)}
GYM_DOOR=(40,6)
STRUCTURES=(((34,1),art.GYM),((20,3),art.STAMPS["center"]))


def index(q):
    return q[0]+q[1]*W


def geometry():
    floor,block,decor=[[0]*(W*H) for _ in range(3)]
    caps=set().union(*CAPS.values())
    for x,y in BOX((0,W-1,0,H-1)):
        q=x,y
        i=index(q)
        texture=art.STREET if q in FORECOURT or q in SIGNAL else art.DIRT if q in SLOPE else (385,386,387,388,389)
        floor[i]=texture[(2*x+y+x*y)%len(texture)]
        block[i]=CAP if q in caps|POSTS else 0 if q in FORECOURT|SLOPE else STONE

    for (x0,y0),stamp in STRUCTURES:
        for y,row in enumerate(stamp,y0):
            for x,tile in enumerate(row,x0):
                n=index((x,y))
                cabo.need((x,y) in FORECOURT and block[n]==decor[n]==0 and (x,y) not in FRONT.values(),
                          "facade overlaps slope, bank or public mark")
                block[n],decor[n]=STONE,tile
    return floor,block,decor


def verify(planes,receipt):
    cabo.need(len(planes)==3 and all(len(l)==W*H for l in planes),"malformed Glaseado model")
    floor,blocks,decor=planes
    p={int(k):v for k,v in receipt["passage"].items()}
    z={int(k):v for k,v in receipt["priority"].items()}
    cabo.need(receipt["palette_id"]==1 and receipt["table_sha256"]==cabo.TABLE_HASHES
              and all(t in p and t in z and not p[t] and not z[t] for t in floor)
              and all(t==0 or t in p and t in z for l in (blocks,decor) for t in l),"unreviewed Kanto palette")

    def walk(q,mask=15):
        return 0<=q[0]<W and 0<=q[1]<H and not any(
            l[index(q)] and p[l[index(q)]]&mask for l in planes)

    def paths(start,exclude=frozenset()):
        cabo.need(walk(start) and start not in exclude,"blocked start marker")
        found={start:0}
        todo=deque([start])
        while todo:
            src=todo.popleft()
            for dx,dy,outgoing,incoming in cabo.DIR:
                dst=src[0]+dx,src[1]+dy
                if dst not in found and dst not in exclude and walk(src,outgoing) and walk(dst,incoming):
                    found[dst]=found[src]+1
                    todo.append(dst)
        return found

    cabo.need(all(blocks[index(q)]==CAP and not any(walk(q,k) for k in (1,2,4,8))
                  for q in set().union(*CAPS.values())),"changed sealed staging boundary")
    cabo.need(all(not any(walk(q,k) for k in (1,2,4,8)) for q in BOX((0,W-1,0,H-1))-FORECOURT-SLOPE),
              "opened ski bank or external edge")
    cabo.need(all(blocks[index(q)]==CAP and not walk(q) for q in POSTS)
              and all(walk(q) and floor[index(q)] in art.STREET for q in SIGNAL),"changed flag markers")
    cabo.need(all(not t or blocks[i]==STONE for i,t in enumerate(decor))
              and decor[index(GYM_DOOR)]==1996 and not walk(GYM_DOOR),"opened noninteractive gym facade")
    arrival=FRONT["arrival"]
    launch,finish=SLOPE_MARKS["launch"],SLOPE_MARKS["finish"]
    plaza=paths(arrival)
    slope=paths(launch)
    cabo.need(set(plaza)=={q for q in FORECOURT if walk(q)} and all(q in plaza for q in FRONT.values())
              and set(slope)==SLOPE-POSTS and finish in slope and not set(plaza)&slope.keys(),
              "public forecourt inseparable from slope or disconnected")
    cabo.need(paths(finish)[launch]==slope[finish],"slope graph is not reciprocal as static geometry")
    # Each course row is crossed, but missing a flagged gap is geometrically possible.
    for y in GATES:
        row={(x,y) for x in SLOPE_ROWS[y]}
        cabo.need(finish not in paths(launch,row) and finish in paths(launch,SIGNAL&row),
                  "gate must not turn the terrain into a mandatory in-game mechanic")
    return len(plaza),len(slope),plaza[FRONT["launch_wait"]],slope[finish]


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
                  "Glaseado/Montenevera reservation changed")


def proof():
    scope(cabo.json_read(cabo.HERE/"extended_registry.json"),cabo.json_read(cabo.HERE/"paldea_lab_candidate.json"))
    g=geometry()
    plaza,slope,walk,course=verify(g,cabo.json_read(medali.PALETTE))
    blob=cabo.pack({"width":W,"height":H},1,g)
    obj=cabo.loads(blob).attrs
    cabo.need((obj["@width"],obj["@height"],obj["@tileset_id"])==(W,H,1)
              and not any(obj[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and cabo.table(obj["@data"],3,W,H,3)==tuple(t for layer in g for t in layer),"changed map on round-trip")
    return {"gym_reference_only":8041,"separate_unlinked_references":[8040,8011],
            "size":[W,H],"public_dry_cells":plaza,"detached_course_dry_cells":slope,
            "arrival_to_launch_wait_steps":walk,"course_geometry_steps":course,
            "authored_gate_pairs":len(GATES),"closed_caps":len(CAPS),"geometry_sha256":cabo.sha(blob),
            "map_allocations":0,"events":0,"transfers":0,"files_written":0,"installed":False,
            "timer_available":False,"mount_available":False,"grusha_battle_available":False}


class Glaseado(unittest.TestCase):
    def setUp(self):
        self.g=geometry()
        self.receipt=cabo.json_read(medali.PALETTE)

    def break_tile(self,p,expected):
        self.g[1][index(p)]=0
        with self.assertRaisesRegex(ValueError,expected):
            verify(self.g,self.receipt)

    def test_deterministic_authored_slope(self):
        p=proof()
        self.assertEqual(p,proof())
        self.assertGreater(p["public_dry_cells"],200)
        self.assertEqual(p["detached_course_dry_cells"],269)
        self.assertEqual(p["authored_gate_pairs"],5)
        self.assertFalse(p["mount_available"])

    def test_no_early_public_entry(self):
        self.break_tile((14,8),"sealed staging boundary")

    def test_no_completion_exit(self):
        self.break_tile((21,40),"sealed staging boundary")

    def test_no_escape_through_bank(self):
        self.break_tile((0,27),"opened ski bank")

    def test_flag_cannot_disappear(self):
        y=13
        self.break_tile((GATES[y][0],y),"changed flag markers")

    def test_gym_not_the_slope(self):
        self.break_tile(GYM_DOOR,"opened noninteractive gym facade")

    def test_no_link_to_ryme(self):
        cat=cabo.json_read(cabo.HERE/"paldea_lab_candidate.json")
        next(x for x in cat["maps"] if x["id"]==8011)["state"]="installed"
        with self.assertRaisesRegex(ValueError,"Montenevera reservation"):
            scope(cabo.json_read(cabo.HERE/"extended_registry.json"),cat)


if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Glaseado))
    if not result.wasSuccessful() or result.testsRun!=7:
        raise SystemExit(1)
    print("MAPID_PALDEA_A10A_GLASEADO_SKI_STAGING_OK "+json.dumps(proof(),sort_keys=True))
