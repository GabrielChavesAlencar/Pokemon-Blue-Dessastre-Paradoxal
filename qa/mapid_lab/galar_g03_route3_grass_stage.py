"""Classify approved Route 3 bands and rematerialize grass roles without live spawns."""
from hashlib import sha256
import io,json,sys
from pathlib import Path
from PIL import Image
import galar_post_ceremony_sealed_layouts as sealed
import galar_g03_first_mine_materialize as corridor
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages

def components(pending):
    pending=set(pending)
    groups=[]
    while pending:
        a=min(pending)
        pending.remove(a); chain=[a]
        for x,y in chain:
            for _,dx,dy,_ in lab.DIRS:
                q=(x+dx,y+dy)
                if q in pending:
                    pending.remove(q);chain.append(q)
        group=sorted(chain)
        groups.append(group)
    return sorted(groups)

def sha(raw):return sha256(raw).hexdigest()

def stage(faces,inside,seed,pins,out):
    bodies,roles,proof=corridor.stage(faces,inside,seed,pins,out)
    return assemble(faces,seed,bodies["r03"],roles["r03"],out)

def assemble(faces,seed,old,old_role,out):
    slug,_,mid,(w,h),meta_pin,art_pin,entry,end,_,caps=sealed.BOARDS["r03"]
    meta_raw=(faces/(slug+".json")).read_bytes()
    art=(faces/(slug+".png")).read_bytes()
    lab.need(mid==7013 and lab.blob(meta_raw)==meta_pin and lab.blob(art)==art_pin,"unexpected exact Route 3 input")
    im=Image.open(io.BytesIO(art)).convert("RGBA")
    cells,grass=sealed.role_flags("r03",w,h,json.loads(meta_raw),im)
    bands=components(grass)
    boxes=[(min(x for x,y in g),min(y for x,y in g),max(x for x,y in g),max(y for x,y in g)) for g in bands]
    expected={(13,9,16,15):20,(24,14,29,18):22,(29,28,36,32):22,(41,30,48,33):24,(47,24,55,27):29}
    lab.need({b:len(g) for b,g in zip(boxes,bands)}==expected and len(grass)==117,
             "a signed painted grass band was moved or split")
    mine=sorted(p for b,g in zip(boxes,bands) if b[0]<29 for p in g)
    city=sorted(grass-set(mine))
    lab.need((len(mine),len(city))==(42,75) and (set(caps)&grass)==set() and
              lab.distances(entry,cells-grass).get(end)==64,"wild habitat overlaps the dry story passage")
    flags=[[15]*w for _ in range(h)]
    for x,y in cells:
        flags[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in cells)
    _,template,tables=lab.donor_interior(seed)
    staged,revised_role,atlas=lab.layer.materialize(sealed.render_layers(im,cells-grass,grass,w,h),
           flags,grass,template,tables,1,"QA_Galar03_r03")
    d=lab.gon.loads(staged).attrs
    dims,indices=lab.gon.table_values(d["@data"])
    tags=lab.gon.table_values(revised_role.attrs["@terrain_tags"])[1]
    live={(i%w,(i//w)%h) for i,t in enumerate(indices) if t and tags[t]==10}
    lab.need(dims==(3,w,h,3) and live==grass and
        all((tags[t]==10)==(i//(w*h)==1 and (i%w,(i//w)%h) in grass)
            for i,t in enumerate(indices) if t),"wrong layer or unapproved TallGrass terrain")
    merged=lab.gon.loads(old)
    original=dict(merged.attrs)
    lab.need(merged.attrs["@tileset_id"]==d["@tileset_id"] and not merged.attrs["@encounter_list"],
            "wrong normalized role or pre-existing encounter")
    merged.attrs["@data"]=d["@data"]
    final=lab.gon.serialize(merged,extra_classes=pages.RULES)
    read=lab.gon.loads(final).attrs
    lab.need({k:v for k,v in read.items() if k!="@data"}=={k:v for k,v in original.items() if k!="@data"},
        "Route 3 story page or another protected field changed")
    previous=corridor.flags(old,old_role)
    current=corridor.flags(final,revised_role)
    lab.need(all(tuple(p for p,_ in previous[i])==tuple(p for p,_ in current[i]) for i in previous),
        "terrain tag overlay changed signed movement")
    role_bytes=lab.gon.serialize([None,revised_role])
    (out/"Map7013_tall_grass.rxdata").write_bytes(final)
    (out/"Route3TallGrassRole.rxdata").write_bytes(role_bytes)
    (out/"QA_Galar03_r03.png").write_bytes(lab.visual.png(atlas))
    report={"map":mid,"candidate":sha(final),"tileset":sha(role_bytes),"base":sha(old),"mine":mine,
            "motostoke":city,"signed_story_events":sorted(read["@events"]),
            "stock_encounter_catalog_activated":False,"native":False,"installer":False}
    (out/"route3-grass-receipt.json").write_text(json.dumps(report,sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G03_ROUTE3_TALLGRASS_BANDS_OK bands=5 mine=42 motostoke=75 encounters_loaded=false native=false")

    return final,revised_role,report

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
