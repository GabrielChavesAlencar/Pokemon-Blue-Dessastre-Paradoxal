"""A12d: South Province Area Six plateau shoulder between two closed references."""
from collections import deque
import json
import unittest

import paldea_a12a_alfornada_plateau as alfornada
import paldea_a12c_alfornada_cavern as cavern
import paldea_artazon as art

cabo=art.cabo
W,H=54,31
BOX=alfornada.BOX
STONE,CAP=art.STONE,art.CAP
PLANS=((8017,"province_06","P06","South Province (Area Six)"),
       (8032,"alfornada_cavern","named_area","Alfornada Cavern"),
       (8010,"alfornada","C11","Alfornada"))
CAVE_SHA="40e133f4e1299fc49f301770a95bb07b6e006a5a3c642923cf0cdbffa0854b4a"
CAVE_SHOULDER=BOX((1,12,12,21))
FIRST_BEND=BOX((9,20,11,15))
NARROW=BOX((19,23,11,13))
TERRACE=BOX((23,32,8,19))|BOX((25,29,19,24))
WIDE=BOX((31,37,15,19))
CITY_SHOULDER=BOX((36,52,13,24))|BOX((47,52,9,13))
DRY=CAVE_SHOULDER|FIRST_BEND|NARROW|TERRACE|WIDE|CITY_SHOULDER
TRAIL=(BOX((1,9,15,17))|BOX((9,12,13,16))|BOX((13,25,11,13))|
       BOX((24,27,11,17))|BOX((26,39,16,18))|BOX((38,46,17,19)))
PAVING=BOX((45,52,17,20))
CAPS={
    "unpaired_cave_mouth":{(0,y) for y in (15,16,17)},
    "unpaired_city_front":{(W-1,y) for y in (17,18,19)},
}
MARKS={"cave_side":(1,16),"outcrop_toe":(11,14),"narrow_pass":(22,12),
       "terrace_view":(27,23),"wide_pass":(34,17),"town_view":(48,12),"city_side":(52,18)}
THROATS={22:3,34:5}


def i(q):
    return q[0]+W*q[1]


def geometry():
    low,mid,high=[[0]*(W*H) for _ in range(3)]
    caps=set().union(*CAPS.values())
    cabo.need((TRAIL|PAVING|set(MARKS.values()))<=DRY and caps.isdisjoint(DRY),"invalid dry shoulder source terrain")
    for x,y in BOX((0,W-1,0,H-1)):
        q=x,y
        n=i(q)
        t=art.STREET if q in PAVING else art.DIRT if q in TRAIL else (385,386,387,388,389)
        low[n]=t[(2*x+y+x*y)%len(t)]
        mid[n]=CAP if q in caps else 0 if q in DRY else STONE
    return low,mid,high


def verify(planes,receipt):
    cabo.need(len(planes)==3 and all(len(l)==W*H for l in planes),"malformed dry plateau")
    low,mid,high=planes
    p={int(k):v for k,v in receipt["passage"].items()}
    z={int(k):v for k,v in receipt["priority"].items()}
    cabo.need(receipt["palette_id"]==1 and receipt["table_sha256"]==cabo.TABLE_HASHES
              and all(t in p and p[t]==z[t]==0 for t in low)
              and all(t in (0,STONE,CAP) for t in mid) and not any(high),"unexpected plateau tile")
    caps=set().union(*CAPS.values())
    cabo.need({q for q in BOX((0,W-1,0,H-1)) if mid[i(q)]==CAP}==caps
              and p[CAP]==p[STONE]==15,"changed sealed cave or town edge")

    def walk(q,bit=15):
        return 0<=q[0]<W and 0<=q[1]<H and all(not l[i(q)] or not p[l[i(q)]]&bit for l in planes)

    def path(seed,exclude=frozenset()):
        cabo.need(walk(seed) and seed not in exclude,"blocked dry shoulder marker")
        found={seed:0}
        todo=deque([seed])
        while todo:
            src=todo.popleft()
            for dx,dy,a,b in cabo.DIR:
                dst=src[0]+dx,src[1]+dy
                if dst not in exclude and dst not in found and walk(src,a) and walk(dst,b):
                    found[dst]=found[src]+1
                    todo.append(dst)
        return found

    cabo.need(all(not any(walk(q,d) for d in (1,2,4,8)) for q in BOX((0,W-1,0,H-1))-DRY),
              "opened cliff, edge or bypass")
    cabo.need(all(low[i(q)] in art.DIRT and walk(q) for q in TRAIL-PAVING)
              and all(low[i(q)] in art.STREET and walk(q) for q in PAVING),"loss of dry trail or town-facing paving")
    start,end=MARKS["cave_side"],MARKS["city_side"]
    reach=path(start)
    cabo.need(set(reach)==DRY
              and all(q in reach and path(q).get(start)==reach[q] for q in MARKS.values()),"broken shoulder round trip")
    for x,width in THROATS.items():
        cut={q for q in DRY if q[0]==x and walk(q)}
        cabo.need(len(cut)==width and end not in path(start,cut),"unexpected choke bypass or width")
    return len(reach),reach[end],reach[MARKS["terrace_view"]]


def reserve(reg,catalog):
    owners=cabo.validate(reg)
    cabo.need(catalog["owner"]=="paldea","wrong region")
    for mid,slug,code,name in PLANS:
        key="paldea:sv:"+slug
        row=reg["maps"].get(key,{})
        opts=[r for r in catalog["maps"] if r["key"]==key or r["id"]==mid]
        cabo.need(owners.get(mid)==key and (row.get("owner"),row.get("state"),row.get("evidence"))
                  ==("paldea","reserved",cabo.PLAN) and opts==[
                      {"id":mid,"key":key,"name":name,"source_code":code,"state":"reference_only"}],
                  "changed P06/cave/city reservation")


def proof():
    reserve(cabo.json_read(cabo.HERE/"extended_registry.json"),cabo.json_read(cabo.HERE/"paldea_lab_candidate.json"))
    prior=cavern.proof()
    cabo.need(prior["geometry_sha256"]==CAVE_SHA and prior["alfornada_neighbor_sha_unchanged"]==cavern.CITY_SHA
              and prior["transfers"]==0,"neighboring cave or city bytes changed")
    grid=geometry()
    cells,length,view=verify(grid,cabo.json_read(alfornada.models.PALETTE))
    blob=cabo.pack({"width":W,"height":H},1,grid)
    m=cabo.loads(blob).attrs
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,1)
              and not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and cabo.table(m["@data"],3,W,H,3)==tuple(t for l in grid for t in l),"unexpected map data on round-trip")
    return {"area_six_reference_only":8017,"unlinked_neighbors":[8032,8010],
            "size":[W,H],"connected_dry_tiles":cells,"end_to_end_steps_each_way":length,
            "west_cap_to_viewpoint_steps":view,"choke_widths":list(THROATS.values()),
            "landmarks":len(MARKS),"sealed_caps":len(CAPS),"geometry_sha256":cabo.sha(blob),
            "cave_sha_unchanged":CAVE_SHA,"alfornada_sha_unchanged":cavern.CITY_SHA,
            "transfers":0,"events":0,"map_allocations":0,"files_written":0,"installed":False,"native_gameplay_tested":False}


class Shoulder(unittest.TestCase):
    def setUp(self):
        self.g=geometry()
        self.r=cabo.json_read(alfornada.models.PALETTE)

    def remove(self,q,msg):
        self.g[1][i(q)]=0
        with self.assertRaisesRegex(ValueError,msg):
            verify(self.g,self.r)

    def test_new_actual_geometry_is_repeatable(self):
        p=proof()
        self.assertEqual(p,proof())
        self.assertGreater(p["connected_dry_tiles"],450)
        self.assertGreater(p["end_to_end_steps_each_way"],50)
        self.assertEqual(p["choke_widths"],[3,5])
        self.assertFalse(p["native_gameplay_tested"])

    def test_cave_cap_is_not_a_warp(self):
        self.remove((0,16),"sealed cave or town edge")

    def test_city_cap_is_not_a_warp(self):
        self.remove((53,18),"sealed cave or town edge")

    def test_no_wrong_cliff_shortcut(self):
        self.remove((22,14),"opened cliff")

    def test_pavement_not_water(self):
        self.g[0][i((49,18))]=96
        with self.assertRaisesRegex(ValueError,"unexpected plateau tile"):
            verify(self.g,self.r)

    def test_cannot_block_wider_pass(self):
        self.g[1][i((34,17))]=CAP
        with self.assertRaisesRegex(ValueError,"sealed cave or town edge"):
            verify(self.g,self.r)

    def test_cannot_appropriate_cave_or_city(self):
        cat=cabo.json_read(cabo.HERE/"paldea_lab_candidate.json")
        reg=cabo.json_read(cabo.HERE/"extended_registry.json")
        for mid in (8032,8010):
            row=next(x for x in cat["maps"] if x["id"]==mid)
            row["state"]="installed"
            with self.assertRaisesRegex(ValueError,"reservation"):
                reserve(reg,cat)
            row["state"]="reference_only"


if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Shoulder))
    if not result.wasSuccessful() or result.testsRun!=7:
        raise SystemExit(1)
    print("MAPID_PALDEA_A12D_AREA_SIX_DRY_SHOULDER_OK "+json.dumps(proof(),sort_keys=True))
