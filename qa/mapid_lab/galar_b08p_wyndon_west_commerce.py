"""B08p western Wyndon shopping avenue, between plaza and the older hotel fork.

Publisher confirms the boutique/commercial character:
https://www.pokemon.com/us/features/remember-the-region-galar-spotlight
Direct game captures of the avenue's café and telephone frontage:
https://twinfinite.net/wp-content/uploads/2019/12/battle-cafe-wyndon.jpg
https://www.pokeballinsider.com/images/sword-shield/walkthrough/ch10_screen19.jpg
Capture-backed route order (left/right relative to walking north):
https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/the-champion-cup/wyndon/
The published guide corroborates two crossings, a westward bin alcove, east
café after the first crossing, west boutique before the second, west salon
after the second, and separate north pre-hotel stop. Only the new 2D geometry
and its closed local stances are authored. No copied textures, services, items,
actor battles, advertising art or city connections.
"""
from copy import deepcopy
import json
import unittest

import galar_b08b_wyndon_south_plaza as square
import galar_b08d_rondelands_riverwalk_fork as hotel
import galar_b07a_spikemuth_dry_alley as model
from galar_b04b_hulbury_sealed import rectangle
from galar_b05a_route06_terraces import AUTHOR_ARCHIVE_SHA, OUTSIDE_SHA, walk
from galar_b06c_outer_spikemuth_sealed import change
from galar_postwick_pilot import check
from galar_route05 import read

SIZE=(67,47)
CITY_REF=7010
CAP={"plaza":(66,38),"hotel_fork":(29,0),"cafe":(41,27),"boutique":(29,20),"salon":(23,7)}
STANCE={"plaza":(65,38),"hotel_fork":(29,1),"cafe":(40,27),"boutique":(30,20),"salon":(24,7),
       "west_alcove":(15,39),"phone_front":(28,36),"south_bend":(32,32),"upper_bend":(29,14)}
SOUTH_CROSS=rectangle(27,32,37,32)
NORTH_CROSS=rectangle(24,14,39,14)
FACADE=rectangle(41,24,51,30)|rectangle(19,18,29,22)|rectangle(12,5,23,9)
PHONE={(28,35)}
BINS=rectangle(13,36,16,37)
FIX=FACADE|PHONE|BINS
ALCOVE=rectangle(14,37,23,39)
BIN_NECK=rectangle(24,37,24,39)
GROUND=(rectangle(24,36,65,40)|rectangle(27,30,37,35)|rectangle(30,18,40,29)|
        rectangle(24,11,39,17)|rectangle(24,1,33,10)|ALCOVE)-FIX
ROLES={"B":(808,15,0),"X":(1668,15,0),".":(385,0,0),",":(386,0,0),"P":(484,0,0),"C":(487,0,0)}
PROOF_HASHES=("2b7636f062d2835708441b33d6b187ed8daf39f526fcc908702ed9e666585831",
              "64138f2fe153fcf3f0b7c80db2c0a1807efe3155506a6ae4977e3a9727544ac2")


def layout():
    w,h=SIZE
    def at(p):
        x,y=p
        if p in FIX: return "X"
        if p not in GROUND: return "B"
        if p in SOUTH_CROSS or p in NORTH_CROSS: return "C"
        if x%4 in (1,2) or y in (38,39): return "P"
        return "," if (x+y)%3==0 else "."
    return ["".join(at((x,y)) for x in range(w)) for y in range(h)]


def reservations(reg,cat):
    hotel.reservations(reg,cat)
    actual=[m for m in cat["maps"] if m["id"]==CITY_REF]
    check(actual==[{"key":"galar:swsh:wyndon","name":"Wyndon","source_code":"C11",
                   "id":CITY_REF,"state":"reference_only"}] and
          reg["maps"]["galar:swsh:wyndon"]["state"]=="reserved", "Wyndon remains a single reference")
    check(not any("galar" in k and "wyndon" in k and any(n in k for n in
        ("commerce","cafe","salon","boutique","shopping")) for k in set(reg["maps"])|{m["key"] for m in cat["maps"]}),
        "no separate shop/avenue map may be allocated here")


def compile_avenue(rows,proof,prior):
    check((proof["palette_slot"],proof["archive_sha256"],proof["receipt"]["atlas_sha256"]) ==
          (1,AUTHOR_ARCHIVE_SHA,OUTSIDE_SHA), "wrong authenticated Kanto Outside palette")
    for tid,mask,tag in ROLES.values():
        check(proof["roles"].get(str(tid))==[mask,0,tag],"verified role drift")
    f,dry,digest=model.render(rows,SIZE,ROLES,1)
    w,h=SIZE
    check(all(r=="B" for (x,y),r in f.items() if x in (0,w-1) or y in (0,h-1)) and
          all(f[CAP[k]]=="X" for k in ("cafe","boutique","salon")),
          "the five avenue approaches and outer rim must stay capped")
    check({p for p,r in f.items() if r=="X"}==FIX and not FIX&dry and dry==GROUND,
          "shop fronts, phone box, bins and exact dry approach changed")
    check({p for p,r in f.items() if r=="C"}==SOUTH_CROSS|NORTH_CROSS and (SOUTH_CROSS|NORTH_CROSS)<=dry,
          "exact first/second pedestrian crossings must be dry and distinct")
    p=STANCE["plaza"]
    steps=walk(p,dry)
    check(set(steps)==dry and set(STANCE.values())<=dry and
          all(steps[st]==walk(st,dry)[p] for st in STANCE.values()) and
          all(cap not in dry and sum(abs(i-j) for i,j in zip(cap,STANCE[k]))==1 for k,cap in CAP.items()),
          "every closed storefront needs a dry reversible stance")
    check(STANCE["cafe"][1]<32 and 14<STANCE["boutique"][1]<STANCE["cafe"][1] and
          STANCE["salon"][1]<14 and CAP["cafe"][0]>STANCE["cafe"][0] and
          all(CAP[k][0]<STANCE[k][0] for k in ("boutique","salon")),
          "after first crossing: cafe east, boutique west, then salon west after second")
    for cut,seen in ((SOUTH_CROSS,{"west_alcove","phone_front"}),(NORTH_CROSS,{"west_alcove","phone_front","cafe","boutique"})):
        landed=walk(p,dry-cut)
        check({k for k in ("west_alcove","phone_front","cafe","boutique","salon","hotel_fork")
               if STANCE[k] in landed}==seen, "crossing cut cannot gain a shop or hotel bypass")
    no_bins=walk(p,dry-BIN_NECK)
    check(BIN_NECK<=dry and STANCE["west_alcove"] not in no_bins and
          all(STANCE[k] in no_bins for k in ("phone_front","cafe","boutique","salon","hotel_fork")),
          "bin alcove is a dead-end spur, not a shortcut")
    a,b=prior
    check((a["map_sha256"],b["map_sha256"])==PROOF_HASHES and a["closed_approaches"]==3 and
          b["closed_approaches"]==4 and a["events"]==b["events"]==a["transfers"]==b["transfers"]==0,
          "existing plaza and hotel river fork must remain exact and detached")
    return {"marker":"MAPID_GALAR_B08P_WYNDON_WEST_COMMERCE_SOURCE_OK","wyndon_reference_only":CITY_REF,
            "size":SIZE,"dry":len(dry),"closed_caps":len(CAP),"crosswalk_tiles":[len(SOUTH_CROSS),len(NORTH_CROSS)],
            "dry_steps_each_way":{k:steps[v] for k,v in STANCE.items() if k!="plaza"},
            "fixed_footprints":len(FIX),"storefronts":3,"independent_bin_spur":True,
            "hotel_link":False,"plaza_link":False,"retail":False,"interiors":False,"cafe_battle":False,
            "new_ids":0,"events":0,"transfers":0,"native":False,"installed":False,"map_sha256":digest}


def neighbor(proof):
    return (square.compile_square(square.layout(),proof,square.prior_station()),
            hotel.compile_fork(hotel.layout(),proof,hotel.prior(proof)))


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof=read("galar_route05_source_roles.json")
        cls.prior=neighbor(cls.proof)

    def test_local_geometry_not_shop_activation(self):
        a=compile_avenue(layout(),self.proof,self.prior)
        self.assertEqual(a,compile_avenue(layout(),self.proof,self.prior))
        self.assertEqual((a["closed_caps"],a["storefronts"],a["new_ids"],a["events"],a["transfers"]),(5,3,0,0,0))
        self.assertFalse(a["hotel_link"] or a["retail"] or a["cafe_battle"])

    def test_both_city_boundaries_and_shops_do_not_open(self):
        for point in CAP.values():
            rows=layout()
            change(rows,point,".")
            with self.subTest(point=point),self.assertRaisesRegex(ValueError,"stay capped"):
                compile_avenue(rows,self.proof,self.prior)

    def test_no_new_approach_or_fixture_skip(self):
        for point in ((28,35),(14,37),(23,40),(41,17)):
            rows=layout()
            change(rows,point,".")
            with self.subTest(point=point),self.assertRaisesRegex(ValueError,"exact dry approach"):
                compile_avenue(rows,self.proof,self.prior)

    def test_crossing_markings_count_and_order(self):
        for point in ((31,32),(27,14)):
            rows=layout()
            change(rows,point,".")
            with self.assertRaisesRegex(ValueError,"pedestrian crossings"):
                compile_avenue(rows,self.proof,self.prior)

    def test_proven_masks_and_neighbor_hash_mandatory(self):
        p=deepcopy(self.proof)
        p["roles"]["487"][0]=15
        with self.assertRaisesRegex(ValueError,"role drift"):
            compile_avenue(layout(),p,self.prior)
        a,b=self.prior
        with self.assertRaisesRegex(ValueError,"remain exact"):
            compile_avenue(layout(),self.proof,(a,{**b,"closed_approaches":3}))

    def test_no_shop_or_road_id(self):
        r,c=read("extended_registry.json"),read("galar_lab_candidate.json")
        reservations(r,c)
        r["maps"]["galar:swsh:wyndon_boutique"]={"id":7088,"owner":"galar","state":"reserved"}
        with self.assertRaisesRegex(ValueError,"no separate shop"):
            reservations(r,c)


if __name__=="__main__":
    reservations(read("extended_registry.json"),read("galar_lab_candidate.json"))
    Contract.setUpClass()
    print(json.dumps(compile_avenue(layout(),Contract.proof,Contract.prior),sort_keys=True))
    unittest.main(verbosity=2)
