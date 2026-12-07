"""Independent Route 8 fossil clearing: dry forest trail, closed trailer, solid work beds."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, DIRT, GRASS, HOUSE, TREE, HERE, need, read
from alola_route08_dry_coast import receipt as route8_receipt
from alola_trainers_school import audit_palette, map_bytes, rectangle
from alola_verdant_trial_gallery import distances
from registry import parse, validate
from server.ruby_marshal import loads

SIZE=(39,32)
REFS={"fossil_restoration_center":6049,"route_08":6017}
ENTRY,ENTRY_CAP=(1,24),(0,24)
UNIT,UNIT_DOOR,UNIT_FRONT=(25,6),(28,9),(28,10)
WORK_BEDS=((12,12,15,15),(16,16,19,18))
OPEN_FORECOURT=(24,10,32,14)
YARD_LOOK=(16,11)
TURN=(33,18)
TREAD=((1,23,9,25),(8,19,10,25),(9,18,14,20),(11,15,11,18),
       (10,11,18,11),(10,11,11,17),(18,11,24,13),(20,12,22,22),(12,20,21,22),
       OPEN_FORECOURT,(31,14,33,19),(19,20,33,22),(32,18,34,22))
WOODS=((1,1,9,4),(1,5,5,14),(1,16,6,20),(3,27,11,30),(10,2,16,7),
       (22,1,28,3),(33,1,37,8),(35,9,37,16),(35,21,37,29),(23,25,31,29),(15,24,18,30))
R8_HASH="85b81216bc99f52cc19dc3fbd11a1a6ef6ed294014984cfd470bc915bbc4229d"


def verify_refs():
    reg=parse((HERE/"extended_registry.json").read_bytes())
    ids=validate(reg)
    cat=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for name,n in REFS.items():
        key="alola:usum:"+name
        entries=[q for q in cat if q["key"]==key or q["id"]==n]
        need(ids.get(n)==key and reg["maps"][key]["state"]=="reserved" and len(entries)==1 and
             (entries[0]["id"],entries[0]["key"],entries[0]["state"])==(n,key,"reference_only"),
             "woods and Route 8 identifiers must remain separate inactive reservations")


def shape():
    w,h=SIZE
    allp=rectangle((0,0,w-1,h-1))
    rim=allp-rectangle((1,1,w-2,h-2))
    woods=rim|set().union(*(rectangle(b) for b in WOODS))
    road=set().union(*(rectangle(b) for b in TREAD))
    beds={p:CLIFF_CAP if p[1]==b[1] else CLIFF_FACE for b in WORK_BEDS for p in rectangle(b)}
    x0,y0=UNIT
    shell={}
    for dy,row in enumerate(HOUSE):
        wide=row[:2]+(row[2],)*3+row[3:]
        for dx,t in enumerate(wide):
            shell[x0+dx,y0+dy]=t
    roof=rectangle((x0,y0,x0+6,y0))
    need(not(road&(beds.keys()|woods|shell.keys()) or woods&beds.keys() or woods&shell.keys() or
             shell.keys()&beds.keys()),"clearing, path or closed trailer overlaps another feature")
    return allp,rim,woods,road,beds,shell,roof


def build():
    w,h=SIZE
    _,_,woods,road,beds,shell,_=shape()
    g,o,u=[GRASS]*(w*h),[0]*(w*h),[0]*(w*h)
    for x,y in road:
        g[x+y*w]=DIRT
    for (x,y),tile in {**dict.fromkeys(woods,TREE),**beds,**shell}.items():
        o[x+y*w]=tile
    return [g,o,u]


def verify(layers):
    w,h=SIZE
    full,rim,woods,path,beds,shell,roof=shape()
    g,o,u=layers
    at=lambda z,p:layers[z][p[0]+w*p[1]]
    need(len(g)==len(o)==len(u)==w*h and not any(u),"unknown extra tile layer")
    need(ENTRY_CAP in rim and all(at(1,p)==TREE for p in rim),"Route 8 cap or woodland border opened")
    need(at(1,UNIT_DOOR)==shell[UNIT_DOOR] and UNIT_DOOR in shell.keys()-roof and
         UNIT_FRONT==(UNIT_DOOR[0],UNIT_DOOR[1]+1),"trailer door cannot be opened")
    obst={**dict.fromkeys(woods,TREE),**beds,**shell}
    need({p:at(1,p) for p in full if at(1,p)}==obst,"solid work bed or fixed clearing feature changed")
    need({p for p in full if at(0,p)==DIRT}==path and all(v in (GRASS,DIRT) for v in g),
         "dirt and woodland rings lost their proven tiles")
    blocked=obst.keys()-roof
    floor=full-blocked
    steps=distances(ENTRY,path)
    need(steps.keys()==path and distances(ENTRY,floor).keys()==floor and
         {ENTRY,YARD_LOOK,UNIT_FRONT,TURN}|rectangle(OPEN_FORECOURT)<=path,
         "dry trail, observation lane or trailer forecourt disconnected")
    need(all(steps[p]==distances(p,path)[ENTRY] for p in (YARD_LOOK,UNIT_FRONT,TURN)),
         "dry path fails reverse walking check")
    west,east=(10,18),(21,18)
    # Both sides can independently connect the yard approaches, without cutting
    # across a solid work bed; the nearest aisle is not the only route.
    north=distances(west,{p for p in path if p[1]<=18})
    south=distances(west,{p for p in path if p[1]>=18})
    need(east in north and east in south and set(beds).isdisjoint(path),
         "one of the two independent yard lanes was overwritten")
    return set(blocked),len(floor),len(path),len(beds),{k:steps[p] for k,p in
                                                     (("work_bed_view",YARD_LOOK),("trailer_front",UNIT_FRONT),("return_loop",TURN))}


def receipt(root=None,layers=None):
    verify_refs()
    layers=build() if layers is None else layers
    blocked,dry,path,beds,steps=verify(layers)
    slot=1
    d={"size":SIZE}
    if root is not None:
        root=root.resolve(strict=True)
        idx=loads(read(root,"Data/MapInfos.rxdata"))
        need(5 in idx and set(REFS.values()).isdisjoint(idx),"unexpected original artwork ownership")
        slot=loads(read(root,"Data/Map005.rxdata")).attrs["@tileset_id"]
        audit_palette(root,loads(read(root,"Data/Tilesets.rxdata")),slot,d,layers,blocked)
    raw=map_bytes(d,layers,slot)
    a=loads(raw).attrs
    need(a["@events"]=={} and a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "dry fossil exterior may not add events, encounters or service")
    r8=route8_receipt()
    need(r8["sha256"]==R8_HASH and not r8["transfers"] and not r8["fossil_service"],
         "original shoreline or side approach changed")
    return {"reference":6049,"size":SIZE,"dry_connected":dry,"dirt_trail_cells":path,
            "solid_work_bed_cells":beds,"forecourt_cells":len(rectangle(OPEN_FORECOURT)),
            "steps_each_way":steps,"route8_preserved":True,"trailer_open":False,"fossil_service":False,
            "palette_cells_audited":SIZE[0]*SIZE[1] if root else 0,"events":0,"transfers":0,"new_ids":0,
            "installed":False,"native":False,"sha256":sha256(raw).hexdigest()}


class ClearingChecks(unittest.TestCase):
    def setUp(self):
        self.layers=build()

    def put(self,z,p,t):
        self.layers[z][p[0]+SIZE[0]*p[1]]=t

    def test_separate_fossil_area_and_trail(self):
        r=receipt(layers=self.layers)
        self.assertEqual(r["solid_work_bed_cells"],28)
        self.assertEqual((r["dry_connected"],r["dirt_trail_cells"],r["forecourt_cells"]),(682,241,45))
        self.assertEqual(r["steps_each_way"],{"work_bed_view":28,"trailer_front":41,"return_loop":38})
        self.assertTrue(r["route8_preserved"])
        self.assertFalse(r["trailer_open"] or r["fossil_service"] or r["events"] or r["transfers"])

    def test_no_open_route8_border(self):
        self.put(1,ENTRY_CAP,0)
        with self.assertRaisesRegex(ValueError,"cap"):
            verify(self.layers)

    def test_no_open_trailer_or_revival(self):
        self.put(1,UNIT_DOOR,0)
        with self.assertRaisesRegex(ValueError,"door"):
            verify(self.layers)

    def test_no_replacing_work_bed_with_a_shortcut(self):
        self.put(1,(14,13),0)
        with self.assertRaisesRegex(ValueError,"work bed"):
            verify(self.layers)

    def test_no_losing_observation_loop(self):
        self.put(0,YARD_LOOK,GRASS)
        with self.assertRaisesRegex(ValueError,"rings"):
            verify(self.layers)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--frlg",type=Path)
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(ClearingChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_ROUTE8_FOSSIL_CLEARING_OK "+json.dumps(receipt(a.frlg),sort_keys=True))
