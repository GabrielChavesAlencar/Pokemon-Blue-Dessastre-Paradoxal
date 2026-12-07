"""Author the original Ultra-only Dividing Peak Tunnel dry through-corridor."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_iki_stage import HERE, need
from alola_route07_dry_ultra import receipt as route7
import alola_verdant_trial_gallery as cave
from alola_trainers_school import rectangle
from registry import parse, validate

SIZE=(34,32)
RES={"dividing_peak_tunnel":6047,"route_07":6016,"route_08":6017}
SOUTH,SOUTH_CAP=(13,30),(13,31)
NORTH,NORTH_CAP=(21,1),(21,0)
SOUTH_APRON=(10,26,16,30)
NORTH_APRON=(18,1,24,4)
CORRIDOR=(SOUTH_APRON,(12,16,15,27),(12,15,22,18),(18,4,24,16),NORTH_APRON)
ROOMS=((9,17,18,24),(14,11,25,17),(20,5,28,10))
PILLARS=((13,20,14,21),(20,12,21,13))
NICHE=(24,6,28,8)
NARROWS={(x,25) for x in range(12,16)}|{(x,3) for x in range(18,25)}
R7_SHA="e7f775d03273d9a9d692c35dfa00e52863da6cc5bcf94bfb5027ac907dbd7cfd"
FLOOR=610
STONE=557
PILLAR=565
RIM=494


def catalog():
    reg=parse((HERE/"extended_registry.json").read_bytes())
    lookup=validate(reg)
    entries=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for name,n in RES.items():
        key="alola:usum:"+name
        rows=[r for r in entries if r["id"]==n or r["key"]==key]
        need(lookup.get(n)==key and reg["maps"][key]["state"]=="reserved" and len(rows)==1 and
             (rows[0]["id"],rows[0]["key"],rows[0]["state"])==(n,key,"reference_only"),
             "tunnel, Route 7 and Route 8 no longer have separate Ultra reservations")


def features():
    w,h=SIZE
    grid=rectangle((0,0,w-1,h-1))
    rim=grid-rectangle((1,1,w-2,h-2))
    hollow=set().union(*(rectangle(b) for b in (*CORRIDOR,*ROOMS)))
    pi=set().union(*(rectangle(b) for b in PILLARS))
    need(pi<=hollow and not rim&hollow and NARROWS<=hollow-pi,"chamber encroaches on the narrow mouth")
    return grid,rim,hollow-pi,pi


def build():
    w,h=SIZE
    _,rim,dry,pi=features()
    return [RIM if (x,y) in rim else FLOOR if (x,y) in dry else PILLAR if (x,y) in pi else STONE
            for y in range(h) for x in range(w)]+[0]*(w*h*2)


def analyze(cells):
    w,h=SIZE
    grid,rim,dry,pi=features()
    at=lambda p:cells[p[0]+p[1]*w]
    need(len(cells)==w*h*3 and not any(cells[w*h:]),"the source has an unexpected overlay")
    need({SOUTH_CAP,NORTH_CAP}<=rim and all(at(p)==RIM for p in rim),"north or south ground cap opened")
    need({p for p in grid if at(p)==FLOOR}==dry and {p for p in grid if at(p)==PILLAR}==pi and
         all(at(p)==STONE for p in grid-rim-dry-pi),"the floor/pillar layout changed")
    f=cave.distances(SOUTH,dry)
    back=cave.distances(NORTH,dry)
    need(f.keys()==dry and back.keys()==dry and back[SOUTH]==f[NORTH],"one of the mouths or alcoves has no return")
    need(NORTH not in cave.distances(SOUTH,dry-{p for p in NARROWS if p[1]==25}) and
         SOUTH not in cave.distances(NORTH,dry-{p for p in NARROWS if p[1]==3}),
         "a hidden trail avoids a mouth")
    # Confirm independently usable sides around each paired stone column.
    for x0,y0,x1,y1 in PILLARS:
        lower,upper=(x0,y1+1),(x0,y0-1)
        left={p for p in dry if p[0]<=x0}
        right={p for p in dry if p[0]>=x0}
        need(upper in cave.distances(lower,left) and upper in cave.distances(lower,right),
             "a narrow pillar pocket has only one passage")
    need(rectangle(NICHE)<=dry and rectangle(NICHE).isdisjoint(pi),"dry rest bay has no unblocked floor")
    return dry,f[NORTH],f[(27,7)],len(pi)


def receipt(source=None,cells=None):
    catalog()
    cells=build() if cells is None else cells
    dry,steps,niche,npi=analyze(cells)
    if source is not None:
        passages,priorities,tags=cave.verified_native_tables(source)
        roles={FLOOR,RIM,STONE,PILLAR}
        need(all((passages[i],priorities[i],tags[i])==cave.ROLES[i] for i in roles),
             "pinned Mt. Moon collision or terrain differs")
        need(cave.dry_cells(*SIZE,cells,passages)==dry,"native palette dry-floor mask differs")
    raw=cave.map_bytes(*SIZE,cells,6)
    m=cave.loads(raw)
    a=m.attrs
    need(m.name=="RPG::Map" and (a["@width"],a["@height"])==SIZE and a["@tileset_id"]==6 and
         cave.table_values(a["@data"])[1]==tuple(cells) and not a["@events"] and not a["@encounter_list"] and
         not a["@autoplay_bgm"] and not a["@autoplay_bgs"],"authored geometry serialization mutated or gained gameplay")
    earlier=route7()
    need(earlier["sha256"]==R7_SHA and earlier["sealed_north_reference"]==6047 and not earlier["transfers"],
         "Route 7 underwent an unauthorized transition or edit")
    return {"reference":6047,"size":SIZE,"dry_connected":len(dry),
            "mouth_to_mouth_steps_each_way":steps,"dry_niche_steps_from_south":niche,
            "niche_cells":len(rectangle(NICHE)),"pillar_cells":npi,"dual_lane_columns":len(PILLARS),
            "closed_mouth_references":[6016,6017],"route7_preserved":True,
            "palette_cells_audited":SIZE[0]*SIZE[1] if source else 0,
            "events":0,"transfers":0,"actors":0,"encounters":0,"new_ids":0,"installed":False,"native":False,
            "sha256":sha256(raw).hexdigest()}


class TunnelChecks(unittest.TestCase):
    def setUp(self):
        self.cells=build()

    def put(self,p,tile):
        self.cells[p[0]+p[1]*SIZE[0]]=tile

    def test_only_dry_through_route(self):
        r=receipt(cells=self.cells)
        self.assertEqual((r["dual_lane_columns"],r["closed_mouth_references"]),(2,[6016,6017]))
        self.assertEqual((r["dry_connected"],r["mouth_to_mouth_steps_each_way"],r["dry_niche_steps_from_south"],r["niche_cells"],r["pillar_cells"]),(292,37,37,15,8))
        self.assertTrue(r["route7_preserved"])
        self.assertFalse(r["events"] or r["transfers"] or r["actors"] or r["encounters"])

    def test_no_mouth_openings(self):
        for p in (SOUTH_CAP,NORTH_CAP):
            self.cells=build()
            self.put(p,FLOOR)
            with self.assertRaisesRegex(ValueError,"cap"):
                analyze(self.cells)

    def test_no_shortcut_through_cave_rock(self):
        self.put((11,25),FLOOR)
        with self.assertRaisesRegex(ValueError,"layout"):
            analyze(self.cells)

    def test_do_not_delete_pillar(self):
        self.put((13,20),FLOOR)
        with self.assertRaisesRegex(ValueError,"pillar"):
            analyze(self.cells)

    def test_no_refuge_obstruction(self):
        self.put((27,7),STONE)
        with self.assertRaisesRegex(ValueError,"floor"):
            analyze(self.cells)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--frlg",type=Path)
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(TunnelChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_DIVIDING_PEAK_DRY_TUNNEL_OK "+json.dumps(receipt(a.frlg),sort_keys=True))
