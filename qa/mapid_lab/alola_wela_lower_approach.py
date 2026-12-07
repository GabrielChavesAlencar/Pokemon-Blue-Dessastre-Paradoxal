"""Wela's dry lower switchbacks up to the first closed volcanic gallery face."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import unittest

from alola_iki_stage import CLIFF_CAP, CLIFF_FACE, DIRT, GRASS, STAIRS, TREE, HERE, need, read
from alola_route07_dry_ultra import receipt as route7_receipt
from alola_trainers_school import audit_palette, map_bytes, rectangle
from alola_verdant_trial_gallery import distances
from registry import parse, validate
from server.ruby_marshal import loads

SIZE=(47,36)
IDS={"wela_volcano_park":6046,"route_07":6016}
ENTRY,ENTRY_CAP=(45,29),(46,29)
CAVE_STAND,CAVE_FACE=(10,6),(10,5)
UPHILL=((35,25),(17,15))
VISTAS=((38,23),(7,21))
ROAD=((34,28,45,30),(34,22,36,29),(16,21,38,23),(16,13,18,22),
      (9,10,18,13),(9,6,11,11),(7,20,17,22))
RUGGED=((1,2,4,11),(7,2,14,4),(20,1,32,7),(34,3,42,9),(30,11,41,13),
        (1,17,4,20),(40,18,45,22),(2,27,9,32),(14,29,23,34),(26,30,31,34))
CAVE_RIM={(9,5),(10,5),(11,5),(9,6),(11,6)}
TALL=((12,27,13,33),(26,18,31,20),(23,9,27,12))
R7_HASH="e7f775d03273d9a9d692c35dfa00e52863da6cc5bcf94bfb5027ac907dbd7cfd"


def owners():
    reg=parse((HERE/"extended_registry.json").read_bytes())
    lookup=validate(reg)
    rows=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    for name,n in IDS.items():
        key="alola:usum:"+name
        match=[q for q in rows if q["key"]==key or q["id"]==n]
        need(lookup.get(n)==key and reg["maps"][key]["state"]=="reserved" and len(match)==1 and
             (match[0]["id"],match[0]["key"],match[0]["state"])==(n,key,"reference_only"),
             "Wela or Route 7 reservation changed")


def design():
    w,h=SIZE
    full=rectangle((0,0,w-1,h-1))
    rim=full-rectangle((1,1,w-2,h-2))
    # Widen just below the first gallery, but only one face can be inspected.
    path=set().union(*(rectangle(b) for b in ROAD))-CAVE_RIM
    boulders=set().union(*(rectangle(b) for b in RUGGED))
    cliff={p:CLIFF_CAP if p[1]%3==0 else CLIFF_FACE for p in boulders}
    cliff.update({p:CLIFF_CAP if p in {(9,5),(11,5)} else CLIFF_FACE for p in CAVE_RIM})
    stairs={}
    for sx,sy in UPHILL:
        for dy,tiles in enumerate(STAIRS):
            for x in range(1,w-1):
                p=(x,sy+dy)
                if abs(x-sx)<=1:
                    stairs[p]=tiles[x-sx+1]
                else:
                    cliff[p]=CLIFF_CAP if dy==0 else CLIFF_FACE
    need(stairs.keys()<=path and not (path&(rim|cliff.keys()) or rim&cliff.keys() or boulders&CAVE_RIM),
         "switchback or first rock face intersects another obstacle")
    return full,rim,path,cliff,stairs


def build():
    w,h=SIZE
    _,rim,path,cliff,stairs=design()
    g,o,u=[GRASS]*(w*h),[0]*(w*h),[0]*(w*h)
    for x,y in path:
        g[x+y*w]=stairs.get((x,y),DIRT)
    for (x,y),t in {**dict.fromkeys(rim,TREE),**cliff}.items():
        o[x+y*w]=t
    return [g,o,u]


def check(layers):
    w,h=SIZE
    full,rim,path,cliff,stairs=design()
    g,o,u=layers
    a=lambda z,p:layers[z][p[0]+w*p[1]]
    need(len(g)==len(o)==len(u)==w*h and not any(u),"unsupported lava or object layer")
    need(ENTRY_CAP in rim and all(a(1,p)==TREE for p in rim),"the park boundary opened")
    need(a(1,CAVE_FACE)==CLIFF_FACE and CAVE_STAND==(CAVE_FACE[0],CAVE_FACE[1]+1),
         "the first gallery face is not solid")
    obstacles={**dict.fromkeys(rim,TREE),**cliff}
    need({p:a(1,p) for p in full if a(1,p)}==obstacles,"first terrace or rock silhouette changed")
    need({p for p in full if a(0,p)!=GRASS}==path and
         all(a(0,p)==v for p,v in stairs.items()) and all(a(0,p)==DIRT for p in path-stairs.keys()),
         "dirt trail or first climb tile changed")
    floor=full-obstacles.keys()
    need(set().union(*(rectangle(b) for b in TALL)) <= floor-path,"grass islands must not contain barriers or paths")
    seen=distances(ENTRY,floor)
    trail=distances(ENTRY,path)
    need(seen.keys()==floor and trail.keys()==path and set(VISTAS)|{CAVE_STAND}<=trail.keys(),
         "lower hill, vista or gallery approach disconnected")
    for x,y in UPHILL:
        climb=rectangle((x-1,y,x+1,y+1))
        need(CAVE_STAND not in distances(ENTRY,floor-climb),"a ledge bypasses a required stair group")
    need(trail[CAVE_STAND]==distances(CAVE_STAND,path)[ENTRY],"return path from the gallery cap broke")
    return set(obstacles),len(floor),len(path),trail[CAVE_STAND],tuple(trail[p] for p in VISTAS)


def receipt(source=None,layers=None):
    owners()
    layers=build() if layers is None else layers
    blocked,dry,road,cave,vistas=check(layers)
    d={"size":SIZE}
    slot=1
    if source is not None:
        source=source.resolve(strict=True)
        index=loads(read(source,"Data/MapInfos.rxdata"))
        need(5 in index and set(IDS.values()).isdisjoint(index),"Kanto palette or source identity changed")
        slot=loads(read(source,"Data/Map005.rxdata")).attrs["@tileset_id"]
        audit_palette(source,loads(read(source,"Data/Tilesets.rxdata")),slot,d,layers,blocked)
    raw=map_bytes(d,layers,slot)
    a=loads(raw).attrs
    need(a["@events"]=={} and a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "lower park geometry may not add gameplay")
    r7=route7_receipt()
    need(r7["sha256"]==R7_HASH and not r7["transfers"],"original dry Route 7 geometry changed")
    return {"reference":6046,"size":SIZE,"connected_dry":dry,"dry_trail_cells":road,
            "stairs":len(UPHILL),"grass_islands":len(TALL),"first_gallery_steps_each_way":cave,
            "vista_steps":vistas,"route7_preserved":True,"first_gallery_open":False,
            "summit_authored":False,"trial":False,"palette_cells_audited":SIZE[0]*SIZE[1] if source else 0,
            "lava_tiles":0,"events":0,"transfers":0,"new_ids":0,"native":False,"installed":False,
            "sha256":sha256(raw).hexdigest()}


class WelaChecks(unittest.TestCase):
    def setUp(self):
        self.layers=build()

    def put(self,z,p,t):
        self.layers[z][p[0]+p[1]*SIZE[0]]=t

    def test_two_stair_groups_and_closed_gallery(self):
        r=receipt(layers=self.layers)
        self.assertEqual((r["stairs"],r["grass_islands"]),(2,3))
        self.assertEqual((r["connected_dry"],r["dry_trail_cells"],r["first_gallery_steps_each_way"],r["vista_steps"]),(919,215,58,(17,46)))
        self.assertTrue(r["route7_preserved"])
        self.assertFalse(r["summit_authored"] or r["first_gallery_open"] or r["trial"] or r["transfers"])

    def test_no_open_gallery_shortcut(self):
        self.put(1,CAVE_FACE,0)
        with self.assertRaisesRegex(ValueError,"gallery"):
            check(self.layers)

    def test_no_open_route7_boundary(self):
        self.put(1,ENTRY_CAP,0)
        with self.assertRaisesRegex(ValueError,"boundary"):
            check(self.layers)

    def test_no_erasing_ledge(self):
        self.put(1,(23,25),0)
        with self.assertRaisesRegex(ValueError,"terrace"):
            check(self.layers)

    def test_stair_roles_cannot_be_substituted(self):
        self.put(0,(35,25),DIRT)
        with self.assertRaisesRegex(ValueError,"climb"):
            check(self.layers)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--frlg",type=Path)
    p.add_argument("--self-test",action="store_true")
    args=p.parse_args()
    if args.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(WelaChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_WELA_LOWER_APPROACH_OK "+json.dumps(receipt(args.frlg),sort_keys=True))
