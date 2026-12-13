"""Bake four approved G04 interior candidates from exact art and authored collision.

The three Stow stages are separate walk components until native course/trainer
receipts are mounted. The Vault and Opal quiz use conservative dry floor masks.
"""
from hashlib import sha256
from collections import deque
import io
import json
import os
from pathlib import Path
import sys
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_post_ceremony_sealed_layouts as previous

PINS={
    "16-hammerlocke-vault-tapecarias-v1":("ae93c96977007010bfa859a116b7b48d608a77fb","c2e38bd6c884a1f0f553cfaa11f49752e4c3fbb6fb31f76e45403e0fa9290aba",(34,20)),
    "17-stow-on-side-estadio-missao-sword-v1":("02076d6ca2da5050a7e57d6329186645ba4d5549","92de0748127d5f03b32a3ca1f82993b68b41c0e2b401a346f7fb019927758e5d",(30,42)),
    "17-stow-on-side-estadio-missao-shield-v1":("25624ac69e982f5507b85e2be6886392d46d5050","28435de96e10a87fd29b8c1b28784df014eea5f2b68dbcf7ff307330953dffa7",(30,42)),
    "18-ballonlea-estadio-quiz-v1":("fc4fe19409384635dc6f22798cae181fea3aa889","07122340b2cfe7747f736852d4a203677afdb41f685cfdc59d57906e4f375d83",(28,19)),
}

def components(cells):
    todo=set(cells)
    sizes=[]
    while todo:
        p=todo.pop()
        q=deque([p])
        n=1
        while q:
            x,y=q.popleft()
            for dx,dy in ((0,1),(1,0),(-1,0),(0,-1)):
                k=x+dx,y+dy
                if k in todo:
                    todo.remove(k);q.append(k);n+=1
        sizes.append(n)
    return sorted(sizes)

def native_components(groups):
    owners={}
    for i,g in enumerate(groups):
        lab.need(g and len(components(g))==1,"disconnected signed room section")
        for xy in g:
            lab.need(xy not in owners,"overlapping Stow course segments")
            owners[xy]=i
    return owners

def stage(art,seed,course_file,out):
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir() and
             not out.resolve().is_relative_to(lab.gon.ROOT),"need fresh hosted scratch")
    stow=json.loads(course_file.read_bytes())
    lab.need(len(stow)==3 and stow[0][0]==[15,4] and [p[-1] for p in stow]==[[14,15],[12,27],[17,39]],
             "authored Stow course endpoints no longer match the approved layout")
    routes=[set(tuple(xy) for xy in leg) for leg in stow]
    for original,group in zip(stow,routes):
        lab.need(len(original)==len(group) and all(abs(a[0]-b[0])+abs(a[1]-b[1])==1 for a,b in zip(original,original[1:])),
                 "Stow movement is not a signed cardinal course")
    _,role_seed,tables=lab.donor_interior(seed)
    out.mkdir()
    rooms={}
    for name,(meta_sha,png_sha,(w,h)) in PINS.items():
        raw=(art/(name+".json")).read_bytes()
        png=(art/(name+".png")).read_bytes()
        lab.need(lab.blob(raw)==meta_sha and sha256(png).hexdigest()==png_sha,"approved G04 source revision changed")
        art_doc=json.loads(raw)
        image=Image.open(io.BytesIO(png)).convert("RGBA")
        lab.need(art_doc["tiles"]==[w,h] and art_doc["tilepx"]==32 and art_doc["mapid"] is None and
                 art_doc["collision_authored"] is False and image.size==(w*32,h*32) and image.getchannel("A").getextrema()==(255,255),
                 "invalid dimensions or unexpected active approved room")
        if "stow" in name:
            groups=routes
        elif "vault" in name:
            groups=[{(x,y) for y in range(7,19) for x in range(1,33)}|{(17,6)}]
        else:
            furniture={(8,11),(14,12),(20,11),(5,5),(6,5),(5,6),(6,6),(20,5),(21,5),(20,6),(21,6)}
            groups=[{(x,y) for y in range(5,18) for x in range(1,27)}-furniture]
        owners=native_components(groups)
        flags=[[15]*w for _ in range(h)]
        for (x,y),owner in owners.items():
            lab.need(0<x<w-1 and 0<y<h-1,"structural room opened its perimeter")
            flags[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if owners.get((x+dx,y+dy))!=owner)
        layers=previous.render_layers(image,set(owners),set(),w,h)
        body,role,atlas=lab.layer.materialize(layers,flags,set(),role_seed,tables,1,"QA_GalarG04_"+name[:2]+"_"+name[3:])
        loaded=lab.gon.loads(body).attrs
        dims,tiles=lab.gon.table_values(loaded["@data"])
        mask=lab.gon.table_values(role.attrs["@passages"])[1]
        tags=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
        lab.need(dims==(3,w,h,3) and not loaded["@events"] and not loaded["@encounter_list"] and
            all((mask[t]&15)==flags[(i//w)%h][i%w] and tags[t]!=10 for i,t in enumerate(tiles) if t),
            "sealed interior geometry changed or accidental path opened")
        (out/(name+".rxdata")).write_bytes(body)
        (out/(name+"-role.rxdata")).write_bytes(lab.gon.serialize([None,role]))
        (out/(name+"-atlas.png")).write_bytes(lab.visual.png(atlas))
        rooms[name]={"art_sha256":png_sha,"map_hash":sha256(body).hexdigest(),
                     "sections":[len(g) for g in groups],"mapid":None,"events":0,"warps":0}
    (out/"receipt.json").write_text(json.dumps({"rooms":rooms,"native":False,"installer":False,
        "native_course_mechanics":False,"quiz_stays_in_battle":True},sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G04_VAULT_STOW_OPAL_SEALED_CANDIDATES_OK rooms=4 native=false installer=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
