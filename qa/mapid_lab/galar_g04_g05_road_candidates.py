"""Program approved Route 6–9 terrain as sealed RPG Maker map candidates.

Ground not labelled road stays blocked. Height, grass, water and all routing
must be handled by separate signed adapters, never inferred from a flat mask.
"""
from collections import deque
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
        body,role,atlas=lab.layer.materialize(layers,flags,set(),role_seed,tables,1,"QA_GalarRoad_"+slug[:2])
        data=lab.gon.loads(body).attrs
        dim,tiles=lab.gon.table_values(data["@data"])
        passmask=lab.gon.table_values(role.attrs["@passages"])[1]
        terrain=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
        lab.need(dim==(3,w,h,3) and not data["@events"] and not data["@encounter_list"] and
                 all(passmask[t]&15==flags[(i//w)%h][i%w] and terrain[t]!=10
                     for i,t in enumerate(tiles) if t),"unapproved water, grass, opening or event in dry-only bake")
        (out/(slug+".rxdata")).write_bytes(body)
        (out/(slug+"-role.rxdata")).write_bytes(lab.gon.serialize([None,role]))
        (out/(slug+"-atlas.png")).write_bytes(lab.visual.png(atlas))
        receipt[slug]={"reserved_id":mid,"native_format_sha256":sha256(body).hexdigest(),
                       "approved_image_sha256":png_pin,"dry_cells":len(road),"component":component,
                       "origin":origin,"destinations":[(p,witness.get(p)) for p,_ in dests],
                       "visual_grass_only":len(visible_grass)}
    (out/"receipt.json").write_text(json.dumps({"rooms":receipt,"warps":0,"native":False,"installer":False,
             "water_mode":False,"encounters_enabled":False},sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G04_G05_FOUR_ROUTE_ROAD_CANDIDATES_OK rooms=4 route9_wet_branches_closed=true native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
