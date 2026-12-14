"""Bake two approved G04 exterior boards as fail-closed native candidates.

Classify exact painted road pixels, not every pale tile in the scene. The
Glimwood entry pocket must remain separated by its later mural/Yell gate.
"""
from hashlib import sha256
import io,json,os,sys
from collections import deque
from pathlib import Path
from PIL import Image
import numpy as np
import galar_g02_wedgehurst_lab_stage as lab
import galar_post_ceremony_sealed_layouts as earlier
from galar_g04_g05_road_candidates import distances,split_bands

PINS={
 "16-hammerlocke-v1":(7005,"hammerlocke",(88,41),"a6e4e846184fe61d858200196fb63d1d29dbe847",
   "7ba8607450c4ee4ab8b1ff1cd3289877d2fc429bbd52ebe63f5cf02f09692b31"),
 "24-glimwood-tangle-v2":(7029,"glimwood_tangle",(54,60),"5b2705b4669c60619d2a4f47a9eddc9b1d81e650",
   "a630d703ca38ed3f60e94e82cde4f819e0ca48adc5b097ac9a3714e7fa485713")
}

def painted_floor(im,w,h,samples,threshold,exclude):
    rgb=np.asarray(im,dtype=np.int16)[:,:,:3]
    swatches=[np.median(rgb[y*32+10:y*32+22,x*32+10:x*32+22],axis=(0,1))
              for x,y in samples]
    painted=np.zeros((h*32,w*32),dtype=bool)
    for c in swatches:
        painted|=np.all(np.abs(rgb-c)<=threshold,axis=2)
    area=painted.reshape(h,32,w,32).sum(axis=(1,3))
    return {(x,y) for y in range(1,h-1) for x in range(1,w-1) if (x,y) not in exclude and
            area[y,x]>=540 and painted[y*32+16,x*32+16]}

def vault_frontage(im,w,h,cells,blocked):
    # The approved artwork's path passes behind the western Pokémon Center.
    # The clear lawn just west of it is the only candidate approach: no
    # facade, water, tree, roof or other exterior grass becomes passable.
    lawn=painted_floor(im,w,h,[(12,18),(15,19),(16,17)],14,blocked)
    pocket={p for p in lawn|cells if 12<=p[0]<=17 and 14<=p[1]<=22 and p not in blocked}
    road=distances((1,22),cells)
    stops={p for p in pocket&set(road) if p[1]>=20}
    starts=[p for p in pocket if p[1] in (14,15) and 14<=p[0]<=17 and (p[0],p[1]-1) not in cells]
    candidates=[]
    for origin in starts:
        seen={origin:None}; q=deque([origin])
        while q:
            p=q.popleft()
            if p in stops:
                track=[p]
                while seen[track[-1]] is not None:track.append(seen[track[-1]])
                candidates.append((abs(origin[0]-14)+2*(origin[1]-14),len(track),tuple(reversed(track))))
                break
            x,y=p
            for n in ((x,y+1),(x-1,y),(x+1,y),(x,y-1)):
                if n in pocket and n not in seen:seen[n]=p;q.append(n)
    lab.need(candidates,"no pixel-verified clear-lawn approach to the approved Vault facade")
    _,_,best=min(candidates)
    return best

def stage(art,seed,out):
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir() and
             not out.resolve().is_relative_to(lab.gon.ROOT),"require empty hosted scratch")
    registry=json.loads((Path(__file__).with_name("extended_registry.json")).read_bytes())["maps"]
    _,template,tables=lab.donor_interior(seed)
    out.mkdir();report={}
    for slug,(mid,role_key,(w,h),meta_sha,png_sha) in PINS.items():
        m=(art/(slug+".json")).read_bytes()
        raw=(art/(slug+".png")).read_bytes()
        lab.need(lab.blob(m)==meta_sha and sha256(raw).hexdigest()==png_sha,"signed exterior sources changed")
        doc=json.loads(m)
        im=Image.open(io.BytesIO(raw)).convert("RGBA")
        record=registry["galar:swsh:"+role_key]
        lab.need(doc["integrado"] is False and doc["dimensoes_grade"]==[w,h] and im.size==(w*32,h*32) and
                im.getchannel("A").getextrema()==(255,255) and
                (record["owner"],record["state"],record["id"])==("galar","reserved",mid),
                "Hills/Tangle role or clean result unexpectedly changed")
        geometry=doc["geometria"]
        if role_key=="hammerlocke":
            lab.need(geometry["scene_role_positions"]=="Rota 6:0,22;Rota 7:87,20;Hammerlocke Hills:47,40",
                     "city border contact reference differs")
            blocked={(x,y) for _,l,t,a,b,_ in geometry["site_footprints"] for x in range(l,l+a) for y in range(t,t+b)}
            anchor=(47,39)
            target=[(1,22),(86,20)]
            cells=painted_floor(im,w,h,[anchor,*target,(40,29)],11,blocked)
            approach=vault_frontage(im,w,h,cells,blocked)
            added=[pos for pos in approach if pos not in cells]
            lab.need(0<len(added)<=10 and len(approach)<=15,"Vault fallback is not an exact compact lawn path")
            cells.update(approach)
            reach=distances(anchor,cells)
            lab.need(anchor in cells and set(target)<=set(reach) and approach[0] in reach,"Hammerlocke pavement disconnected from signed entrances")
            lanes={"south":anchor,"route6_approach":target[0],"route7_approach":target[1]}
            guard={"vault_door_candidate_reached":approach[0] in reach,"vault_native_mounted":False,
                   "vault_stand_global":approach[0],"vault_lawn_path":approach,"vault_untagged_lawn_cells":added}
        else:
            cut={(x,51) for x in range(1,w-1)}
            anchor=(18,58)
            cells=painted_floor(im,w,h,[anchor,(18,53),(43,1),(40,7)],13,cut)
            reach=distances(anchor,cells)
            north=[p for p in [(42,1),(43,1),(44,1)] if p in cells]
            lab.need(anchor in cells and len(reach)>=6 and north and not (set(north)&set(reach)),
                     "Glimwood entrance pocket has no dry path or opens the mural gate")
            lanes={"stow_approach":anchor,"upper_visual_candidates":north}
            guard={"sealed_internal_gate_row":51,"through_before_mural":False}
        flags=[[15]*w for _ in range(h)]
        for x,y in cells:
            flags[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in cells)
        pictures=earlier.render_layers(im,cells,set(),w,h)
        protect=None
        if role_key=="hammerlocke":
            endpoints=[anchor,*target,approach[0]]
            protect=(min(y for x,y in endpoints),max(y for x,y in endpoints),frozenset(reach))
        groups,seams=split_bands(pictures,flags,cells,w,h,protect)
        proof=[]
        for i,(lo,hi,count) in enumerate(groups):
            masks=[r[:] for r in flags[lo:hi]]
            masks[0]=[n|8 for n in masks[0]]
            masks[-1]=[n|1 for n in masks[-1]]
            strips=[f.crop((0,lo*32,w*32,hi*32)) for f in pictures]
            body,tile,atlas=lab.layer.materialize(strips,masks,set(),template,tables,1,"QA_GalarG04_"+role_key+str(i))
            key=role_key+"-"+str(i)
            (out/(key+".rxdata")).write_bytes(body)
            (out/(key+"-role.rxdata")).write_bytes(lab.gon.serialize([None,tile]))
            (out/(key+"-atlas.png")).write_bytes(lab.visual.png(atlas))
            proof.append({"rows":[lo,hi],"sha256":sha256(body).hexdigest(),"variants":count,"map_id":None,
                          "edge_sealed":True})
        report[slug]={"reserved_id":mid,"image_sha256":png_sha,"stand_candidates":lanes,"guards":guard,
                      "bands":proof,"seam_candidates":seams,"dry":len(cells)}
    (out/"receipt.json").write_text(json.dumps({"boards":report,"native":False,"installer":False,
                 "portals_open":0,"encounters_started":False},sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G04_HAMMERLOCKE_GLIMWOOD_SEALED_EXTERIORS_OK rooms=2 native=false installer=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
