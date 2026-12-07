"""Original unmounted ground vestibule of Heahea's Dimensional Research Lab."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import struct
import unittest

from alola_iki_stage import HERE, need
from alola_heahea_dry_city import receipt as city_receipt
from alola_trainers_school import rectangle
from alola_verdant_trial_gallery import distances
from galar_postwick_pilot import dry_cells, loads, map_bytes, safe_file, table_values
from registry import parse, validate

SIZE=(35,25)
CITY_KEY="alola:usum:heahea_city"
CITY=6002
CITY_SHA="e4bad67b80680fc924d99adb42861bee65fe0f7f279ddba5637ed19e9f541d2e"
ATLAS_SHA="4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440"
TABLES={
    "@passages":"0295d5c3d2f4600dd39084eff57eb3a2bc260e901a254479437a171486d3f1bd",
    "@priorities":"67759cb8981c23069c02112aad1c3dbc5c241fdfa0ab6b1358bd279f96311aa2",
    "@terrain_tags":"9240ffca69591dbe3602d230def12a320fdf28bf1bf93734fa84b1ebf69961c9",
}
ENTRY,ENTRY_CAP=(17,23),(17,24)
BACK_EDGE=(17,0)
COUNTER=(12,7,22,7)
APPROACH=(17,8)
LEFT_SEAT,RIGHT_SEAT=(8,16),(26,16)
CUTS=((1,1,7,4),(27,1,33,4),(1,21,10,23),(24,21,33,23))
SEATS=((4,14,8,14),(26,14,30,14),(9,5,11,5),(23,5,25,5))
CARPET=(1245,1246,1247)
RUG=(16,17,18,23)
QUEUE=(14,8,20,12)
FLOOR=760
WALL,WALL_TOP=(542,416)
DESK=(1538,1539)
BENCH=(1569,1570)


def catalog():
    reg=parse((HERE/"extended_registry.json").read_bytes())
    lookup=validate(reg)
    rows=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf-8"))["maps"]
    matches=[r for r in rows if r["key"]==CITY_KEY or r["id"]==CITY]
    need(lookup.get(CITY)==CITY_KEY and reg["maps"][CITY_KEY]["state"]=="reserved" and len(matches)==1 and
         (matches[0]["id"],matches[0]["key"],matches[0]["state"])==(CITY,CITY_KEY,"reference_only"),
         "Heahea parent city changed")
    # The lab is a detached interior design. Never invent a registration, or
    # conflate its logical label with the hotel or the city terrain itself.
    need(not any("dimensional" in r["key"] for r in rows) and
         not any("dimensional" in key and key.startswith("alola:") for key in reg["maps"]),
         "Exact lab identity was reserved separately: re-review scope before serialization")


def features():
    w,h=SIZE
    grid=rectangle((0,0,w-1,h-1))
    rim=grid-rectangle((1,1,w-2,h-2))
    walls=rim|set().union(*(rectangle(b) for b in CUTS))
    desk=rectangle(COUNTER)
    benches=set().union(*(rectangle(b) for b in SEATS))
    open_=grid-walls-desk-benches
    carpet=rectangle(RUG)
    need(not ((desk|benches)&walls or desk&benches) and {ENTRY,APPROACH,LEFT_SEAT,RIGHT_SEAT}<=open_ and
         carpet|rectangle(QUEUE)<=open_,"desk, public queue or waiting wings are obstructed")
    return grid,rim,walls,desk,benches,open_,carpet


def build():
    w,h=SIZE
    grid,_,walls,desk,benches,_,carpet=features()
    layers=[0]*(w*h*3)
    for x,y in grid:
        i=x+y*w
        layers[i]=(WALL_TOP if y==0 and 0<x<w-1 else WALL) if (x,y) in walls else (
            CARPET[x-RUG[0]] if (x,y) in carpet else FLOOR)
        if (x,y) in desk:
            layers[i+w*h]=DESK[x%2]
        if (x,y) in benches:
            layers[i+w*h]=BENCH[x%2]
    return layers


def review(cells):
    w,h=SIZE
    grid,rim,walls,desk,benches,open_,carpet=features()
    p=lambda z,q: cells[q[0]+w*q[1]+w*h*z]
    need(len(cells)==w*h*3 and not any(cells[2*w*h:]),"unsupported third layer")
    need({ENTRY_CAP,BACK_EDGE}<=rim and all(p(0,q) in (WALL,WALL_TOP) for q in rim),
         "city entrance or blank back wall opened")
    need({q for q in grid if p(0,q) in (WALL,WALL_TOP)}==walls and
         {q for q in grid if p(0,q) in CARPET}==carpet,"wall or rug layout changed")
    need({q:p(1,q) for q in grid if p(1,q)}==
         {**{q:DESK[q[0]%2] for q in desk},**{q:BENCH[q[0]%2] for q in benches}},
         "an unauthorized desk/counter interaction surface changed")
    walk=distances(ENTRY,open_)
    need(walk.keys()==open_ and walk[APPROACH]==distances(APPROACH,open_)[ENTRY],
         "an entry, waiting aisle or queue lost its dry return")
    return open_,(walk[APPROACH],walk[LEFT_SEAT],walk[RIGHT_SEAT]),len(desk),len(benches)


def original_palette(src,cells,walkable):
    src=src.resolve(strict=True)
    lab,home=(loads(safe_file(src,f"Data/Map{k:03}.rxdata",4_000_000)).attrs for k in (6,7))
    pid=lab["@tileset_id"]
    t=loads(safe_file(src,"Data/Tilesets.rxdata",8_000_000))[pid].attrs
    png=safe_file(src,"Graphics/Tilesets/Interior general.png",134214)
    need(pid==home["@tileset_id"]==t["@id"] and t["@tileset_name"]==b"Interior general" and
         len(png)==134214 and sha256(png).hexdigest()==ATLAS_SHA and png[:16]==b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" and
         all(sha256(t[k].data).hexdigest()==v for k,v in TABLES.items()),
         "Kanto Oak/home original palette no longer authenticated")
    w,h=struct.unpack_from(">II",png,16)
    usage=set(table_values(lab["@data"])[1])|set(table_values(home["@data"])[1])
    mask=table_values(t["@passages"])[1]
    used=set(cells)-{0}
    need(w==256 and h%32==0 and used<=usage and all(384<=i<min(384+h//4,len(mask)) for i in used),
         "the lobby uses a tile unseen in actual Kanto donor-room usage")
    need(dry_cells(*SIZE,cells,mask)==walkable,"native tile mask differs from lobby layout")
    return pid


def receipt(src=None,cells=None):
    catalog()
    cells=build() if cells is None else cells
    floor,steps,desks,seats=review(cells)
    slot=original_palette(src,cells,floor) if src else 2
    raw=map_bytes(*SIZE,cells,slot)
    m=loads(raw)
    a=m.attrs
    need(m.name=="RPG::Map" and a["@tileset_id"]==slot and table_values(a["@data"])[1]==tuple(cells) and
         a["@events"]=={} and a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
         "dry vestibule serialization cannot contain Story or services")
    city=city_receipt()
    need(city["sha256"]==CITY_SHA and not city["services"] and not city["transfers"],
         "the earlier city or laboratory exterior changed")
    return {"parent_reference":6002,"interior_map_id":None,"size":SIZE,"walkable":len(floor),
            "approach_steps":steps,"desk_cells":desks,"seating_cells":seats,"empty_queue_cells":
            len(rectangle(QUEUE)),"palette_slot":slot,"palette_cells_audited":SIZE[0]*SIZE[1] if src else 0,
            "city_preserved":True,"elevator":False,"story":False,"floor_3":False,"services":False,
            "events":0,"transfers":0,"new_ids":0,"native":False,"installed":False,"sha256":sha256(raw).hexdigest()}


class VestibuleTests(unittest.TestCase):
    def setUp(self):
        self.cells=build()

    def put(self,z,p,t):
        self.cells[p[0]+SIZE[0]*p[1]+z*SIZE[0]*SIZE[1]]=t

    def test_sealed_public_layout(self):
        r=receipt(cells=self.cells)
        self.assertEqual((r["empty_queue_cells"],r["desk_cells"],r["seating_cells"],r["walkable"]),(35,11,16,616))
        self.assertEqual(r["approach_steps"],(15,16,16))
        self.assertTrue(r["city_preserved"])
        self.assertFalse(r["elevator"] or r["story"] or r["floor_3"] or r["services"] or r["events"])
        self.assertIsNone(r["interior_map_id"])

    def test_no_street_exit_open(self):
        self.put(0,ENTRY_CAP,FLOOR)
        with self.assertRaisesRegex(ValueError,"wall opened"):
            review(self.cells)

    def test_no_elevator_void(self):
        self.put(0,BACK_EDGE,FLOOR)
        with self.assertRaisesRegex(ValueError,"wall opened"):
            review(self.cells)

    def test_no_counter_shortcut(self):
        self.put(1,(17,7),0)
        with self.assertRaisesRegex(ValueError,"desk/counter"):
            review(self.cells)

    def test_preserves_waiting_wings(self):
        self.put(1,(8,14),0)
        with self.assertRaisesRegex(ValueError,"desk/counter"):
            review(self.cells)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--frlg",type=Path)
    parser.add_argument("--self-test",action="store_true")
    options=parser.parse_args()
    if options.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(VestibuleTests)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_HEAHEA_DIMENSIONAL_LAB_VESTIBULE_OK "+json.dumps(receipt(options.frlg),sort_keys=True))
