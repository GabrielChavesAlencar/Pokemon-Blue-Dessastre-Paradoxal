"""Bake Ballonlea, Circhester and Spikemuth from the approved V3 exteriors."""
from hashlib import sha256
import io,json,os,sys
from pathlib import Path
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
from galar_g04_g05_road_candidates import distances,split_bands
from galar_g04_hammerlocke_glimwood_exteriors import painted_floor
import galar_post_ceremony_sealed_layouts as visual

ROWS={
 "18-ballonlea-v3":("ballonlea",7007,(43,35),"13408c8ffad753d3c33e687e3c55a13c69e0b1c5",
   "b518f9eeb9dbfd992592147a6a38d80b79905c89c1ac2379c7188ad8697604c5",
   (18,33),[(30,10),(23,16),(14,16)],[(18,34),(30,9)],[(18,31),(16,19),(22,16),(30,11),(13,16)]),
 "19-circhester-v3":("circhester",7008,(59,43),"d37b2198ab87818969a1af2f8036e7e0256d74ed",
   "94c65630e13714a536be6b106b65eedbc9901c0f7e289cda90a0d772f6c768e6",
   (22,41),[(57,36),(32,8),(24,25),(40,25)],[(22,42),(58,36),(32,7)],
   [(22,41),(27,31),(30,21),(57,36),(42,11),(32,8),(39,16),(26,17)]),
 "20-spikemuth-v3":("spikemuth",7009,(77,26),"d1167d8b6839edb2e06549ba1162b226819ff068",
   "62aa4a84fa94b63fbcaee3fa89fb124db7cb1fecd9188b1ae1eafd31114571bc",
   (1,15),[(69,15),(55,12)],[(0,15),(71,14)],
   [(1,16),(23,16),(53,14),(69,15),(56,12),(63,16)]),
}

def stage(approved,seed,out):
    tmp=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and out.parent.resolve()==tmp and not out.exists(),
             "new hosted scratch only")
    reg=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    _,tpl,tables=lab.donor_interior(seed)
    out.mkdir()
    proof={}
    for board,(town,mid,(w,h),meta,pin,entry,contacts,sealed,swatches) in ROWS.items():
        mb=(approved/(board+".json")).read_bytes()
        png=(approved/(board+".png")).read_bytes()
        lab.need(lab.blob(mb)==meta and sha256(png).hexdigest()==pin,"approved visual source changed")
        doc=json.loads(mb)
        im=Image.open(io.BytesIO(png)).convert("RGBA")
        rd=reg["galar:swsh:"+town]
        lab.need(doc["integrado"] is False and doc["dimensoes_grade"]==[w,h] and doc["tile_px"]==32 and
                 doc["geometria"]["encounter_grass_patches"]==0 and doc["geometria"]["doors_and_masks_unchanged"] and
                 im.size==(w*32,h*32) and im.getchannel("A").getextrema()==(255,255) and
                 (rd["owner"],rd["id"],rd["state"])==("galar",mid,"reserved"),"town role or edition changed")
        block=set(sealed)
        for prop in doc["geometria"]["placements"]:
            x0,y0=prop["position"]; bw,bh=prop["size"]
            block.update((x,y) for x in range(x0//32,(x0+bw+31)//32) for y in range(y0//32,(y0+bh+31)//32))
        if town=="circhester":
            # Keep the fountain, bath water and fences out of the painted list.
            block.update((x,y) for x in range(29,34) for y in range(26,31))
            block.update((x,34) for x in [*range(17,21),*range(25,39)])
        if town=="spikemuth":
            block.update((x,y) for x in range(71,75) for y in range(10,19))
            block.update((x,y) for x in (6,14,22,30,39,48,56,62,70) for y in (11,12,13))
            block.update({(11,13),(25,12),(39,12),(47,17)})
            block.update((x,y) for y in range(1,h-1) for x in range(1,w-1) if not (12<=y<=18 and x<=70))
        dry=painted_floor(im,w,h,swatches,10,block)
        lab.need(entry in dry,"approved route does not meet the town: "+town)
        reach=distances(entry,dry)
        absent=[p for p in contacts if p not in reach]
        signed={"ballonlea":(128,[39,26,21]),"circhester":(439,[48,63,18,34]),"spikemuth":(367,[68,57])}
        lab.need(not absent and (len(reach),[reach.get(p) for p in contacts])==signed[town],
                 "disconnected or changed named town approach: "+town+" "+str(absent))
        dry=set(reach)
        flags=[[15]*w for _ in range(h)]
        for x,y in dry:
            flags[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in dry)
        layers=visual.render_layers(im,dry,set(),w,h)
        bands,edges=split_bands(layers,flags,dry,w,h)
        rows=[]
        for i,(lo,hi,variants) in enumerate(bands):
            mask=[x[:] for x in flags[lo:hi]]
            for x in range(w):
                mask[0][x]|=8
                mask[-1][x]|=1
            cut=[v.crop((0,lo*32,w*32,hi*32)) for v in layers]
            body,role,atlas=lab.layer.materialize(cut,mask,set(),tpl,tables,1,f"QA_Galar05_{town}_{i}")
            m=lab.gon.loads(body).attrs
            dims,tiles=lab.gon.table_values(m["@data"])
            ps=lab.gon.table_values(role.attrs["@passages"])[1]
            tags=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
            lab.need(dims==(3,w,hi-lo,3) and not m["@events"] and not m["@encounter_list"] and
                     all((ps[t]&15)==mask[(j//w)%(hi-lo)][j%w] and tags[t]!=10 for j,t in enumerate(tiles) if t),
                     "city output drift or unapproved encounter")
            label=town+f"-band-{i}"
            role_bytes=lab.gon.serialize([None,role]); atlas_bytes=lab.visual.png(atlas)
            for ext,data in ((".rxdata",body),("-role.rxdata",role_bytes),("-atlas.png",atlas_bytes)):
                (out/(label+ext)).write_bytes(data)
            rows.append({"map_id":None,"y_range":[lo,hi],"tiles":variants,"map_sha256":sha256(body).hexdigest(),
                "role_sha256":sha256(role_bytes).hexdigest(),"atlas_sha256":sha256(atlas_bytes).hexdigest()})
        proof[town]={"reserved":mid,"entry":entry,"approaches":[[p,reach[p]] for p in contacts],"bands":rows,
                     "closed_band_edges":edges,"thresholds_sealed":sealed,"occupied_cells":len(dry),"mount":False}
    (out/"receipt.json").write_text(json.dumps({"towns":proof,"native":False,"installer":False,"warps":0},sort_keys=True)+"\n",
          encoding="utf-8")
    print("MAPID_GALAR_G05_TOWNS_WALK_BATCH_OK towns=3 warps=0 native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
