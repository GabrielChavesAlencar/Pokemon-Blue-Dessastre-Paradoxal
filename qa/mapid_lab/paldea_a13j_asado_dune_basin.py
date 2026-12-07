"""A13j authentic terrain context, original Kanto dry Asado basin, no live Titan."""
from collections import deque
import json
import unittest

import paldea_artazon as art
import paldea_a08a_medali_eatery_exterior as model
import paldea_a13b_east_three_quarry as forms
import paldea_a13i_secluded_beach as coast

cabo=art.cabo
BOX=model.box
ELLIPSE=forms.ellipse
W,H=71,45
SAND=cabo.LAND["sand"]
STONE,CAP=art.STONE,art.CAP
BEACH_SHA="e4ab084506b1b01c0cb747f2d389b8a1db8d56199acd1b884e001f1d8fd8b6ae"
TRANCHES=(("asado_desert",8034,"named_area","Asado Desert"),
          ("cascarrafa",8006,"C07","Cascarrafa"),
          ("province_08",8019,"P08","West Province (Area Two)"))
WALL_CAPS={"west":{(0,y) for y in (21,22,23)},"east":{(70,y) for y in (22,23,24)}}
POINTS={"west":(1,22),"east":(69,23),"north_pass":(35,11),"south_pass":(35,33),
        "west_apron":(12,26),"east_fan":(56,23),"crescent_tip":(42,34),
        "boulder_niche":(24,10),"dune_head":(48,10)}
FIELD=(ELLIPSE(35,22,31,17)|BOX((1,14,19,25))|BOX((57,69,21,27))|
       ELLIPSE(45,12,13,7)|ELLIPSE(24,34,15,6)|ELLIPSE(52,29,13,8))
# One broad mesa and several asymmetrical sandstone faces across a single dry
# basin, not a second elevation component or side-wall connection.
MESA=ELLIPSE(35,21,10,7)|BOX((30,37,22,28))|BOX((39,44,18,23))
WEST_ROCK=ELLIPSE(17,17,4,3)|BOX((20,23,17,18))
NORTH_ROCK=ELLIPSE(29,9,3,2)
FAN_ROCK=ELLIPSE(52,15,4,4)|BOX((52,55,18,19))
SOUTH_ROCK=ELLIPSE(50,29,4,2)|ELLIPSE(48,32,2,4)
CRESCENT=ELLIPSE(24,29,7,4)-ELLIPSE(22,28,5,3)
ROCKS=MESA|WEST_ROCK|NORTH_ROCK|FAN_ROCK|SOUTH_ROCK|CRESCENT
DRY=FIELD-ROCKS
CUT_N={(x,y) for x,y in DRY if x==35 and y<21}
CUT_S={(x,y) for x,y in DRY if x==35 and y>21}
ALL=BOX((0,W-1,0,H-1))


def i(q):
    return q[0]+W*q[1]


def geometry():
    lo,mid,hi=[[0]*(W*H) for _ in range(3)]
    boundary=set().union(*WALL_CAPS.values())
    cabo.need(ROCKS<=FIELD and (DRY|ROCKS).isdisjoint(boundary) and all(checked in DRY for checked in POINTS.values()),
              "rock formation overlaps boundary or dry mark")
    for x,y in ALL:
        q=x,y
        at=i(q)
        if q in FIELD:
            # Offset sand texture phases along three crescent bands without creating
            # road-like false entrances, friction, slope or optional riding rules.
            phase=(y+(x-35)**2//96)//4
            lo[at]=SAND[(x+phase+((x+y)%2))%len(SAND)]
        else:
            lo[at]=(385,386,387,388,389)[(x+2*y)%5]
        mid[at]=CAP if q in boundary else STONE if q in ROCKS or q not in DRY else 0
    return lo,mid,hi


def audit(g,r,a):
    cabo.need(len(g)==3 and all(len(k)==W*H for k in g),"malformed Asado basin")
    lo,mid,hi=g
    p={int(k):v for k,v in r["passage"].items()}
    z={int(k):v for k,v in r["priority"].items()}
    cabo.need(r["palette_id"]==a["palette_id"]==1 and r["table_sha256"]==cabo.TABLE_HASHES
              and a["passages_table_sha256"]==cabo.TABLE_HASHES["@passages"]
              and a["priorities_table_sha256"]==cabo.TABLE_HASHES["@priorities"]
              and all(a["passage"][str(k)]==0 for k in SAND),"unverified Asado Kanto sand")
    p.update({k:0 for k in SAND})
    cabo.need(all(v in SAND or (v in z and p[v]==z[v]==0) for v in lo)
              and all(v in (0,STONE,CAP) for v in mid) and (p[STONE],p[CAP])==(15,15)
              and not any(hi),"unexpected dune floor or cliff tile")

    def permitted(q,bit):
        return 0<=q[0]<W and 0<=q[1]<H and not any(v and p[v]&bit for v in (l[i(q)] for l in g))

    def reach(seed,omit=frozenset()):
        cabo.need(permitted(seed,15) and seed not in omit,"inaccessible Asado marker")
        seen={seed:0}
        todo=deque([seed])
        while todo:
            u=todo.popleft()
            for dx,dy,d,e in cabo.DIR:
                v=u[0]+dx,u[1]+dy
                if v not in seen and v not in omit and permitted(u,d) and permitted(v,e):
                    seen[v]=seen[u]+1
                    todo.append(v)
        return seen

    cabo.need(all(mid[i(q)]==CAP and not permitted(q,15) for q in set().union(*WALL_CAPS.values())),
              "opened Asado cap")
    cabo.need(all(mid[i(q)]==STONE and not permitted(q,15) for q in ROCKS),"unproven route over rock")
    cabo.need({q for q in ALL if lo[i(q)] in SAND}==FIELD,"replaced authored sand contour")
    cabo.need(all(not any(permitted(q,k) for k in (1,2,4,8)) for q in ALL-DRY),"opened outer desert rim")
    west,east=POINTS["west"],POINTS["east"]
    dry=reach(west)
    cabo.need(set(dry)==DRY and all(q in dry and reach(q)[west]==dry[q] for q in POINTS.values()),
              "lost reversible desert path")
    north,south=reach(west,CUT_S),reach(west,CUT_N)
    cabo.need(east in north and east in south and east not in reach(west,CUT_N|CUT_S),
              "dune bypass or missing open basin corridor")
    return len(dry),dry[east],north[east],south[east]


def ownership():
    reg=cabo.json_read(cabo.HERE/"extended_registry.json")
    cat=cabo.json_read(cabo.HERE/"paldea_lab_candidate.json")
    taken=cabo.validate(reg)
    cabo.need(cat["owner"]=="paldea","wrong candidate register")
    for slug,n,group,name in TRANCHES:
        k="paldea:sv:"+slug
        row=reg["maps"].get(k,{})
        expected={"id":n,"key":k,"name":name,"source_code":group,"state":"reference_only"}
        cabo.need(taken.get(n)==k and (row.get("owner"),row.get("state"),row.get("evidence"))
                  ==("paldea","reserved",cabo.PLAN)
                  and [r for r in cat["maps"] if r["id"]==n or r["key"]==k]==[expected],"changed Asado or nearby reservation")


def ready_receipts():
    r,_,a=coast.receipts()
    return r,a


def proof():
    ownership()
    c=coast.proof()
    cabo.need(c["geometry_sha256"]==BEACH_SHA and c["transfers"]==c["events"]==0,
              "Secluded Beach baseline changed")
    g=geometry()
    cells,route,north,south=audit(g,*ready_receipts())
    blob=cabo.pack({"width":W,"height":H},1,g)
    m=cabo.loads(blob).attrs
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,1)
              and not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and cabo.table(m["@data"],3,W,H,3)==tuple(v for l in g for v in l),"round-trip changed basin")
    return {"asado_reference_only":8034,"unlinked_references":[8006,8019],"size":[W,H],"walkable_dry_cells":cells,
            "sand_cells":len(FIELD),"sandstone_obstacles":len(ROCKS),"main_mesa_cells":len(MESA),
            "west_to_east_steps":route,"open_north_only_steps":north,"open_south_only_steps":south,
            "independent_passes":2,"landmarks":len(POINTS),"sealed_caps":len(WALL_CAPS),
            "secluded_beach_sha_unchanged":BEACH_SHA,"geometry_sha256":cabo.sha(blob),
            "map_allocations":0,"transfers":0,"events":0,"actors":0,"files_written":0,
            "installed":False,"weather_or_titan_runtime":False}


class Asado(unittest.TestCase):
    def mutate(self,l,q,v,msg):
        g=geometry()
        g[l][i(q)]=v
        with self.assertRaisesRegex(ValueError,msg):
            audit(g,*ready_receipts())

    def test_original_sandstone_basin(self):
        p=proof()
        self.assertEqual(p,proof())
        self.assertGreater(p["walkable_dry_cells"],950)
        self.assertGreater(p["sandstone_obstacles"],225)
        self.assertEqual(p["independent_passes"],2)

    def test_neither_region_seam_opens(self):
        self.mutate(1,(0,22),0,"opened Asado cap")
        self.mutate(1,(70,23),0,"opened Asado cap")

    def test_no_unapproved_central_shortcut(self):
        self.mutate(1,(35,21),0,"unproven route over rock")

    def test_no_new_high_cliff_wall_exit(self):
        self.mutate(1,(0,44),0,"opened outer desert rim")

    def test_sand_cannot_be_replaced_by_approach_road(self):
        self.mutate(0,POINTS["north_pass"],484,"replaced authored sand contour")

    def test_no_hidden_water_tile_assumption(self):
        self.mutate(0,POINTS["west"],96,"unexpected dune")

    def test_reject_foreign_sand_receipt(self):
        r,a=ready_receipts()
        a["passage"][str(SAND[0])]=15
        with self.assertRaisesRegex(ValueError,"unverified Asado Kanto sand"):
            audit(geometry(),r,a)


if __name__=="__main__":
    run=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Asado))
    if not run.wasSuccessful() or run.testsRun!=7:
        raise SystemExit(1)
    print("MAPID_PALDEA_A13J_ASADO_DUNE_BASIN_OK "+json.dumps(proof(),sort_keys=True))
