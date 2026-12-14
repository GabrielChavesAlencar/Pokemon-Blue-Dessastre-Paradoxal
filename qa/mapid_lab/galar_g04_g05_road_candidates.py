"""Program approved Route 6–9 terrain as sealed RPG Maker map candidates.

Ground not labelled road stays blocked. Height, grass, water and all routing
must be handled by separate signed adapters, never inferred from a flat mask.
"""
from collections import deque
from functools import lru_cache
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import sys
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_post_ceremony_sealed_layouts as previous
import galar_g02_route2_v3_source_diagnostic as gates

BOARDS={
    "06-rota-06-v2":(7016,(65,52),"a809b21b706a6426ad2f04e24cd57dce5a7605fb","223e71788c5cd90246e66df506928cf6a4e8943ac36b0741f7e2ed52380f1968",(63,42),420,(((1,11),97),)),
    "07-rota-07-v2":(7017,(66,34),"940dc36e26d36043dd0218b64abdc171daf1113d","0c1a5dd243d4156fdcc624f63535cce7312b2b72bff2b5084eb1800896a26fd4",(1,24),329,(((21,1),None),((64,25),68))),
    "08-rota-08-v2":(7018,(48,73),"4123e0aaaa8dbfe154a1e506ba37c701882950e3","fd38932237f959fc80d241e703e7c93081c2e20ff0ee1dd02f6f4a98285e4c1b",(29,71),518,(((30,1),103),)),
    "09-rota-09-v2":(7019,(71,81),"52289649f326a61be2c93086428408b07a3004ef","aa1b3d94e8a65a502d4fcff31f040db7c062dc0a4a61b2fd74876a9495090c61",(19,1),146,(((69,69),None),((69,77),None),((1,73),None))),
}

def distances(begin,cells):
    q=deque([begin])
    d={begin:0}
    while q:
        x,y=q.popleft()
        for dx,dy in ((0,1),(1,0),(0,-1),(-1,0)):
            xy=(x+dx,y+dy)
            if xy in cells and xy not in d:
                d[xy]=d[(x,y)]+1
                q.append(xy)
    return d

# Pack into the stock atlas budget. Only oversized maps get detached
# horizontal bands. Keep the exact full-board image and original movement
# proof; never allocate more live map IDs here.
def split_bands(layers,flags,road,w,h,protected=None):
    token_rows=[]
    for y in range(h):
        by_x=[]
        for x in range(w):
            tiles=[(z,im.crop((x*32,y*32,(x+1)*32,(y+1)*32))) for z,im in enumerate(layers)]
            by_x.append(tuple((tile.tobytes(),int(z==2)) for z,tile in tiles if tile.getbbox()))
        token_rows.append(by_x)

    @lru_cache(maxsize=None)
    def count(lo,hi):
        tokens=set()
        for y in range(lo,hi):
            closed=(8 if y==lo else 0)|(1 if y==hi-1 else 0)
            for x,parts in enumerate(token_rows[y]):
                for blob,z in parts:
                    tokens.add((blob,flags[y][x]|closed,z))
        return len(tokens)

    def bridges(y):
        return [x for x in range(1,w-1) if (x,y-1) in road and (x,y) in road and
                not flags[y-1][x]&1 and not flags[y][x]&8]

    def required_at(y):
        return protected is not None and protected[0]<y<=protected[1]

    def dry_stands(y):
        if not required_at(y) or y<2 or y+1>=h:
            return []
        component=protected[2]
        def legal(cap,side):
            cx,cy=cap
            for bit,dx,dy,back in ((1,0,1,8),(2,-1,0,4),(4,1,0,2),(8,0,-1,1)):
                q=cx-dx,cy-dy
                if q not in component or ((q[1]<y)!=side):
                    continue
                if not (flags[q[1]][q[0]]&bit or flags[cy][cx]&back):return True
            return False
        return [x for x in bridges(y) if (x,y-1) in component and (x,y) in component and
            legal((x,y-1),True) and legal((x,y),False)]

    @lru_cache(maxsize=None)
    def divide(lo,hi):
        variants=count(lo,hi)
        if variants<3700:
            return [(lo,hi,variants)]
        lab.need(hi-lo>1,"single exact row exceeds native atlas capacity")
        midd=(lo+hi)//2
        # Favour fewer cross-band edges, constrained to avoid very narrow
        # bands. Edge rows are explicitly sealed until peer proof is mounted.
        span=max(1,(hi-lo)//6)
        cuts=list(range(max(lo+1,midd-span),min(hi,midd+span+1)))
        if protected is None:
            picked=min(cuts,key=lambda y:(len(bridges(y)),abs(y-midd),y))
            return divide(lo,picked)+divide(picked,hi)
        # When a required route crosses this boundary, retain its exact
        # painted component and two in-band stances. No north/south flags
        # are modified to make an unusable cut legal.
        cuts=list(range(lo+3,hi-2))
        choices=[y for y in cuts if not required_at(y) or dry_stands(y)]
        for y in sorted(choices,key=lambda y:(abs(y-midd),len(bridges(y)),y)):
            a=divide(lo,y);b=divide(y,hi)
            if a is not None and b is not None:return a+b
        return None
    groups=divide(0,h)
    lab.need(groups is not None,"atlas budget cannot retain the exact certified required lane")
    if protected is None:
        return groups, [{"global_south_row":lo,"reciprocal_dry_candidates_x":bridges(lo)}
                        for lo,_,_ in groups[1:]]
    return groups,[{"global_south_row":lo,"reciprocal_dry_candidates_x":bridges(lo),
      "story_crossing_required":required_at(lo),"original_required_candidates":dry_stands(lo)}
      for lo,_,_ in groups[1:]]

def stage(art,seed,out):
    gates.registry()
    reg=json.loads((Path(__file__).with_name("extended_registry.json")).read_bytes())["maps"]
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir() and
             not out.resolve().is_relative_to(lab.gon.ROOT),"need fresh hosted scratch")
    _,role_seed,tables=lab.donor_interior(seed)
    out.mkdir()
    receipt={}
    for slug,(mid,(w,h),meta_pin,png_pin,origin,component,dests) in BOARDS.items():
        raw=(art/(slug+".json")).read_bytes()
        blob=(art/(slug+".png")).read_bytes()
        lab.need(lab.blob(raw)==meta_pin and sha256(blob).hexdigest()==png_pin,"approved source did not match exact pins")
        doc=json.loads(raw)
        im=Image.open(io.BytesIO(blob)).convert("RGBA")
        mask=doc["geometria"]["visual_mask_rows"]
        record=reg["galar:swsh:route_"+slug[:2]]
        lab.need(record["owner"]=="galar" and record["state"]=="reserved" and record["id"]==mid and
                 doc["integrado"] is False and im.size==(w*32,h*32) and im.getchannel("A").getextrema()==(255,255) and
                 len(mask)==h and all(len(row)==w and set(row)<=set("B.WRGPE") for row in mask),
                "stale map identity, board layout or unknown visual glyph")
        road={(x,y) for y in range(1,h-1) for x in range(1,w-1) if mask[y][x]=="P"}
        witness=distances(origin,road)
        lab.need(origin in road and len(witness)==component and
                 all(p in road and witness.get(p)==steps for p,steps in dests),
                "story prerequisite bypassed or authored road witness differs")
        flags=[[15]*w for _ in range(h)]
        for x,y in road:
            flags[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in road)
        visible_grass={(x,y) for y in range(1,h-1) for x in range(1,w-1) if mask[y][x]=="G"}
        layers=previous.render_layers(im,road,visible_grass,w,h)
        targets=[origin]+[p for p,steps in dests if steps is not None]
        protected=(min(y for x,y in targets),max(y for x,y in targets),frozenset(witness)) if len(targets)>1 else None
        groups,seams=split_bands(layers,flags,road,w,h,protected)
        proofs=[]
        for i,(lo,hi,variants) in enumerate(groups,1):
            band_flags=[r[:] for r in flags[lo:hi]]
            for x in range(w):
                band_flags[0][x]|=8
                band_flags[-1][x]|=1
            strip=[im.crop((0,lo*32,w*32,hi*32)) for im in layers]
            name=f"{slug}-band-{i}"
            body,role,atlas=lab.layer.materialize(strip,band_flags,set(),role_seed,tables,1,"QA_GalarRoad_"+name)
            data=lab.gon.loads(body).attrs
            dim,tiles=lab.gon.table_values(data["@data"])
            passmask=lab.gon.table_values(role.attrs["@passages"])[1]
            terrain=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
            lab.need(dim==(3,w,hi-lo,3) and not data["@events"] and not data["@encounter_list"] and
                      all(passmask[t]&15==band_flags[(j//w)%(hi-lo)][j%w] and terrain[t]!=10
                          for j,t in enumerate(tiles) if t),
                     "unapproved water, grass, section seam or authored event")
            (out/(name+".rxdata")).write_bytes(body)
            (out/(name+"-role.rxdata")).write_bytes(lab.gon.serialize([None,role]))
            (out/(name+"-atlas.png")).write_bytes(lab.visual.png(atlas))
            proofs.append({"range_y":[lo,hi],"native_format_sha256":sha256(body).hexdigest(),
                           "variants":variants,"map_id":None,"band_edges_opened":False})
        lab.need(sum(x["range_y"][1]-x["range_y"][0] for x in proofs)==h,"approved frame lost height")
        receipt[slug]={"reserved_id":mid,"bands":proofs,"sealed_seam_candidates":seams,
                       "approved_image_sha256":png_pin,"dry_cells":len(road),"component":component,
                       "origin":origin,"destinations":[(p,witness.get(p)) for p,_ in dests],
                       "visual_grass_only":len(visible_grass)}
    (out/"receipt.json").write_text(json.dumps({"rooms":receipt,"warps":0,"native":False,"installer":False,
             "water_mode":False,"encounters_enabled":False},sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G04_G05_FOUR_ROUTE_ROAD_CANDIDATES_OK rooms=4 route9_wet_branches_closed=true oversized_bands_sealed=true native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
