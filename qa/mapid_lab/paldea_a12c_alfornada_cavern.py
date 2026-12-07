"""Alfornada Cavern visual source: a dry ramp study with two internal thresholds sealed."""
from collections import deque
import json
import unittest

import paldea_a12a_alfornada_plateau as neighbor
import paldea_artazon as art

cabo=art.cabo
W,H=52,40
BOX=neighbor.BOX
STONE,CAP=art.STONE,art.CAP
PLANS=((8032,"alfornada_cavern","named_area","Alfornada Cavern"),
       (8017,"province_06","P06","South Province (Area Six)"),
       (8010,"alfornada","C11","Alfornada"))
CITY_SHA="c7fd851dc5ed20bbf7f851063f9030e65cde3c9f0ab9e2b8ffce5b5fb70e1c80"
LOWER=BOX((3,16,31,38))|BOX((13,22,32,35))
# Two return bends separated by solid rock; only the four-tile east turn and
# six-tile west turn connect the three parts of this local geometry.
RAMP=(
    BOX((24,36,29,36))|BOX((34,37,22,31))|BOX((18,36,19,23))|
    BOX((14,19,15,22))|BOX((14,34,11,15))|BOX((32,38,7,12))
)
UPPER=BOX((35,49,1,5))|BOX((46,50,3,5))
REGIONS={"lower":LOWER,"ramp":RAMP,"upper":UPPER}
DRY=set().union(*REGIONS.values())
CAPS={"lower_external":{(x,39) for x in (7,8,9)},
      "lower_ramp_gate":{(23,33)},
      "ramp_upper_gate":{(37,6)},
      "upper_external":{(x,0) for x in (43,44,45)}}
MARKS={"lower":{"arrival":(8,38),"base":(8,33),"lower_landing":(22,33)},
       "ramp":{"ramp_foot":(24,33),"lower_turn":(35,26),"middle_gallery":(26,21),
               "upper_turn":(16,17),"ramp_head":(37,7)},
       "upper":{"upper_landing":(37,5),"upper_mouth":(44,1)}}
KEY_STEPS={26:4,17:6}


def n(q):
    return q[0]+W*q[1]


def geometry():
    floor,block,detail=[[0]*(W*H) for _ in range(3)]
    caps=set().union(*CAPS.values())
    cabo.need(sum(map(len,REGIONS.values()))==len(DRY) and caps.isdisjoint(DRY),"overlapping chamber footprints")
    for point in BOX((0,W-1,0,H-1)):
        x,y=point
        i=n(point)
        texture=art.DIRT if point in RAMP else art.STREET if point in UPPER else (385,386,387,388,389)
        floor[i]=texture[(x+3*y+x*y)%len(texture)]
        block[i]=CAP if point in caps else 0 if point in DRY else STONE
    return floor,block,detail


def verify(planes,receipt):
    cabo.need(len(planes)==3 and all(len(l)==W*H for l in planes),"malformed cave geometry")
    low,mid,high=planes
    masks={int(k):v for k,v in receipt["passage"].items()}
    z={int(k):v for k,v in receipt["priority"].items()}
    cabo.need(receipt["palette_id"]==1 and receipt["table_sha256"]==cabo.TABLE_HASHES
              and all(t in masks and masks[t]==z[t]==0 for t in low)
              and (masks[STONE],masks[CAP])==(15,15)
              and all(t in (0,STONE,CAP) for t in mid) and not any(high),"unproved cave palette or effects")

    def walk(q,d=15):
        return 0<=q[0]<W and 0<=q[1]<H and all(not l[n(q)] or not masks[l[n(q)]]&d for l in planes)

    def paths(start,exclude=frozenset()):
        cabo.need(walk(start) and start not in exclude,"blocked dry marker")
        seen={start:0}
        todo=deque([start])
        while todo:
            a=todo.popleft()
            for dx,dy,out,into in cabo.DIR:
                b=a[0]+dx,a[1]+dy
                if b not in seen and b not in exclude and walk(a,out) and walk(b,into):
                    seen[b]=seen[a]+1
                    todo.append(b)
        return seen

    caps=set().union(*CAPS.values())
    cabo.need({q for q in BOX((0,W-1,0,H-1)) if mid[n(q)]==CAP}==caps
              and all(not walk(q) for q in caps),"opened or moved cave threshold")
    cabo.need(all(not any(walk(q,m) for m in (1,2,4,8)) for q in BOX((0,W-1,0,H-1))-DRY),
              "opened side wall or invented shortcut")
    for region,points in REGIONS.items():
        seeds=list(MARKS[region].values())
        seen=paths(seeds[0])
        cabo.need(set(seen)==points and all(q in seen and paths(q).get(seeds[0])==seen[q] for q in seeds),
                  "dry area is severed or connected to another elevation")
    start,end=(MARKS["ramp"][k] for k in ("ramp_foot","ramp_head"))
    for y,expected in KEY_STEPS.items():
        row={q for q in RAMP if q[1]==y and walk(q)}
        cabo.need(len(row)==expected and end not in paths(start,row),"ramp bend is no longer the sole narrow way")
    return paths(start)[end],paths(MARKS["lower"]["arrival"])[MARKS["lower"]["lower_landing"]],paths(
        MARKS["upper"]["upper_landing"])[MARKS["upper"]["upper_mouth"]]


def proof():
    neighbor.scope(cabo.json_read(cabo.HERE/"extended_registry.json"),cabo.json_read(cabo.HERE/"paldea_lab_candidate.json"))
    reg=cabo.json_read(cabo.HERE/"extended_registry.json")
    catalog=cabo.json_read(cabo.HERE/"paldea_lab_candidate.json")
    owners=cabo.validate(reg)
    for mid,slug,code,name in PLANS:
        key="paldea:sv:"+slug
        row=reg["maps"].get(key,{})
        opts=[r for r in catalog["maps"] if r["id"]==mid or r["key"]==key]
        cabo.need(owners.get(mid)==key and (row.get("owner"),row.get("state"),row.get("evidence"))
                  ==("paldea","reserved",cabo.PLAN) and opts==[
                      {"id":mid,"key":key,"name":name,"source_code":code,"state":"reference_only"}],
                  "cave reservation or neighboring allocation changed")
    q=neighbor.proof()
    cabo.need(q["geometry_sha256"]==CITY_SHA and (q["map_allocations"],q["events"],q["transfers"])==(0,0,0),
              "Alfornada exterior changed")
    grid=geometry()
    route,lower,upper=verify(grid,cabo.json_read(neighbor.models.PALETTE))
    b=cabo.pack({"width":W,"height":H},1,grid)
    o=cabo.loads(b).attrs
    cabo.need((o["@width"],o["@height"],o["@tileset_id"])==(W,H,1)
              and not any(o[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and cabo.table(o["@data"],3,W,H,3)==tuple(t for l in grid for t in l),"cave changed after round-trip")
    return {"cavern_reference_only":8032,"adjacent_references_not_linked":[8010,8017],
            "size":[W,H],"dry_tiles_per_isolated_component":{k:len(v) for k,v in REGIONS.items()},
            "within_ramp_steps_each_way":route,"lower_local_steps":lower,"upper_local_steps":upper,
            "narrow_bend_widths":sorted(KEY_STEPS.values()),"landmarks":sum(map(len,MARKS.values())),
            "sealed_caps":len(CAPS),"geometry_sha256":cabo.sha(b),"alfornada_neighbor_sha_unchanged":CITY_SHA,
            "events":0,"transfers":0,"files_written":0,"map_allocations":0,"mounted_climb_bound":False,
            "installed":False,"native_gameplay_tested":False}


class Cave(unittest.TestCase):
    def setUp(self):
        self.g=geometry()
        self.r=cabo.json_read(neighbor.models.PALETTE)

    def modify(self,q,value,expected):
        self.g[1][n(q)]=value
        with self.assertRaisesRegex(ValueError,expected):
            verify(self.g,self.r)

    def test_authored_distinct_components(self):
        p=proof()
        self.assertEqual(p,proof())
        self.assertEqual(len(p["dry_tiles_per_isolated_component"]),3)
        self.assertGreater(p["within_ramp_steps_each_way"],40)
        self.assertEqual(p["alfornada_neighbor_sha_unchanged"],CITY_SHA)
        self.assertFalse(p["mounted_climb_bound"])

    def test_no_primary_jump_bypass(self):
        self.modify((23,33),0,"cave threshold")

    def test_no_automatic_upper_connection(self):
        self.modify((37,6),0,"cave threshold")

    def test_no_area_six_binding(self):
        self.modify((44,0),0,"cave threshold")

    def test_cannot_cross_side_wall(self):
        self.modify((24,27),0,"side wall")

    def test_no_wrong_fixture_tile(self):
        self.g[0][n((8,38))]=1205
        with self.assertRaisesRegex(ValueError,"palette"):
            verify(self.g,self.r)

    def test_no_ramp_dead_end(self):
        for x in (34,35,36,37):
            self.g[1][n((x,26))]=STONE
        with self.assertRaisesRegex(ValueError,"dry area"):
            verify(self.g,self.r)


if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Cave))
    if not result.wasSuccessful() or result.testsRun!=7:
        raise SystemExit(1)
    print("MAPID_PALDEA_A12C_ALFORNADA_CAVERN_RAMP_OK "+json.dumps(proof(),sort_keys=True))
