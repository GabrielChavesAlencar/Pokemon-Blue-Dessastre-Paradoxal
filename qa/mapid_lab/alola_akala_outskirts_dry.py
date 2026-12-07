"""Original compact Akala Outskirts dry headland, with no Ruins of Life interior."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, DIRT, GRASS, TREE, HERE, need, read
from alola_memorial_hill_dry_hedge import receipt as memorial_receipt
from alola_trainers_school import audit_palette, map_bytes, rectangle
from alola_verdant_trial_gallery import distances
from registry import parse, validate
from server.ruby_marshal import loads

SIZE=(36,27)
RES={"akala_outskirts":6052,"memorial_hill":6051,"ruins_of_life":6053}
WEST,WEST_CAP=(1,18),(0,18)
NORTH,NORTH_CAP=(21,1),(21,0)
LOW_VIEW,HIGH_VIEW=(31,22),(29,9)
BEND=((1,17,14,19),(7,15,13,20),(13,16,23,18),(21,8,23,16),(20,1,22,9))
DRY_VISTAS=((23,8,30,10),(24,9,28,12),(22,16,25,22),(23,21,31,23),(28,20,32,23))
NECK=(16,16,20,18)
GRASS_BEDS=((5,16,8,19),(12,17,14,19),NECK,(23,11,28,13),(28,20,32,23))
CRAGS=((19,24,33,25),(32,11,34,19),(33,20,34,23),(26,14,29,17),(22,24,25,25))
MEMORIAL_SHA="0c5a2f4b8c38e51f06182644af86daf02b63061b1e4b0371eb0ccfe2979913ce"


def identities():
    reg=parse((HERE/"extended_registry.json").read_bytes())
    lookup=validate(reg)
    records=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for name,n in RES.items():
        key="alola:usum:"+name
        rows=[r for r in records if r["key"]==key or r["id"]==n]
        need(lookup.get(n)==key and reg["maps"][key]["state"]=="reserved" and len(rows)==1 and
             (rows[0]["id"],rows[0]["key"],rows[0]["state"])==(n,key,"reference_only"),
             "6052 or the two adjacent dry references changed")


def geometry():
    w,h=SIZE
    allp=rectangle((0,0,w-1,h-1))
    rim=allp-rectangle((1,1,w-2,h-2))
    shape=set().union(*(rectangle(b) for b in (*BEND,*DRY_VISTAS)))
    grass=set().union(*(rectangle(b) for b in GRASS_BEDS))
    dry=shape|grass
    track=shape-grass
    stones=set().union(*(rectangle(b) for b in CRAGS))|{NORTH_CAP}
    forest=allp-dry-stones
    need((grass<=dry and not (stones&dry or dry&rim)) and {WEST,NORTH,LOW_VIEW,HIGH_VIEW}<=dry,
         "headland overlaps a rock, external rim or overlook")
    rock={p:CLIFF_CAP if p[1] in (20,24) else CLIFF_FACE for p in stones}
    return allp,rim,dry,track,grass,forest,rock


def build():
    w,h=SIZE
    _,_,_,path,_,forest,rock=geometry()
    g,o,u=[GRASS]*(w*h),[0]*(w*h),[0]*(w*h)
    for x,y in path:
        g[x+y*w]=DIRT
    for (x,y),t in {**dict.fromkeys(forest,TREE),**rock}.items():
        o[x+y*w]=t
    return [g,o,u]


def verify(layers):
    w,h=SIZE
    allp,rim,dry,track,grass,forest,rock=geometry()
    g,o,u=layers
    at=lambda z,p:layers[z][p[0]+w*p[1]]
    need(len(g)==len(o)==len(u)==w*h and not any(u),"unexpected overlay on first headland")
    need({WEST_CAP,NORTH_CAP}<=rim and all(at(1,p)==(CLIFF_FACE if p==NORTH_CAP else TREE) for p in rim),
         "the Memorial or ruins-facing cap opened")
    blocked={**dict.fromkeys(forest,TREE),**rock}
    need({p:at(1,p) for p in allp if at(1,p)}==blocked,"coastal cliff or hedge changed")
    need({p for p in allp if at(0,p)==DIRT}==track and all(v in (GRASS,DIRT) for v in g) and
         all(at(0,p)==GRASS and not at(1,p) for p in grass),"unreviewed terrain role or grass change")
    steps=distances(WEST,dry)
    need(steps.keys()==dry and all(steps[p]==distances(p,dry)[WEST] for p in (NORTH,LOW_VIEW,HIGH_VIEW)),
         "dry headland no longer returns from each approach")
    need(NORTH not in distances(WEST,dry-rectangle(NECK)) and NORTH in distances(WEST,dry-{LOW_VIEW,HIGH_VIEW}),
         "mandatory grass shoulder is bypassed, or optional overlooks became mandatory")
    return set(blocked),len(dry),len(track),len(grass),(steps[NORTH],steps[LOW_VIEW],steps[HIGH_VIEW])


def receipt(source=None,layers=None):
    identities()
    layers=build() if layers is None else layers
    blocked,dry,track,grass,steps=verify(layers)
    d={"size":SIZE}
    slot=1
    if source is not None:
        source=source.resolve(strict=True)
        index=loads(read(source,"Data/MapInfos.rxdata"))
        need(5 in index and set(RES.values()).isdisjoint(index),"Kanto palette or route reservation changed")
        slot=loads(read(source,"Data/Map005.rxdata")).attrs["@tileset_id"]
        audit_palette(source,loads(read(source,"Data/Tilesets.rxdata")),slot,d,layers,blocked)
    raw=map_bytes(d,layers,slot)
    a=loads(raw).attrs
    need(a["@events"]=={} and not a["@encounter_list"] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "detached dry headland cannot contain actors, encounters or music")
    prior=memorial_receipt()
    need(prior["sha256"]==MEMORIAL_SHA and prior["r9_konikoni_preserved"] and not prior["transfers"],
         "Memorial Hill or earlier stage changed")
    return {"reference":6052,"size":SIZE,"dry_connected":dry,"dirt_path_cells":track,"grass_cells":grass,
            "mandatory_grass_band_cells":len(rectangle(NECK)),
            "to_ruins_cap_and_two_optional_views_steps_each_way":steps,
            "closed_neighbor_refs":[6051,6053],"memorial_preserved":True,"r9_konikoni_preserved":True,
            "palette_cells_audited":SIZE[0]*SIZE[1] if source else 0,"ruins_autogenerated":False,
            "trial":False,"water":False,"events":0,"transfers":0,"new_ids":0,"installed":False,"native":False,
            "sha256":sha256(raw).hexdigest()}


class OutskirtsChecks(unittest.TestCase):
    def setUp(self):
        self.layers=build()

    def put(self,z,p,v):
        self.layers[z][p[0]+p[1]*SIZE[0]]=v

    def test_narrow_grass_to_sealed_ruins_approach(self):
        r=receipt(layers=self.layers)
        self.assertEqual((r["reference"],r["closed_neighbor_refs"],r["mandatory_grass_band_cells"]),(6052,[6051,6053],15))
        self.assertEqual((r["dry_connected"],r["dirt_path_cells"],r["grass_cells"]),(227,149,78))
        self.assertEqual(r["to_ruins_cap_and_two_optional_views_steps_each_way"],(37,34,37))
        self.assertTrue(r["memorial_preserved"] and r["r9_konikoni_preserved"])
        self.assertFalse(r["events"] or r["transfers"] or r["ruins_autogenerated"] or r["trial"])

    def test_no_open_borders(self):
        for p in (WEST_CAP,NORTH_CAP):
            self.layers=build()
            self.put(1,p,0)
            with self.assertRaisesRegex(ValueError,"cap"):
                verify(self.layers)

    def test_no_coastal_shortcut(self):
        self.put(1,(32,17),0)
        with self.assertRaisesRegex(ValueError,"cliff"):
            verify(self.layers)

    def test_no_skipping_grass_surface(self):
        self.put(0,(18,17),DIRT)
        with self.assertRaisesRegex(ValueError,"grass"):
            verify(self.layers)

    def test_no_navigable_water_at_dry_lookout(self):
        self.put(0,LOW_VIEW,94)
        with self.assertRaisesRegex(ValueError,"terrain"):
            verify(self.layers)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--frlg",type=Path)
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(OutskirtsChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_AKALA_OUTSKIRTS_DRY_OK "+json.dumps(receipt(a.frlg),sort_keys=True))
