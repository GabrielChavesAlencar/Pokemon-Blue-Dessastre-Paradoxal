"""Compile all approved Circhester story rooms into a single isolated candidate."""
from collections import deque
from hashlib import sha256
import io,json,os,sys
from pathlib import Path
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_post_ceremony_sealed_layouts as visual

PINS=json.loads("[[\"19-circhester-estadio-arena-shield-v1\",\"259ce368bf9beb11b3f387a83ca63145633a815f\",\"c602a7a04c75724a5160f07d7506a109a8decee941c3a2af85ac7ec3f8e51a70\",[34,24],{\"soleira sul visual\":[17,23],\"acesso norte visual\":[17,4],\"oponente visual\":[17,10],\"posição de entrada visual\":[17,19]}],[\"19-circhester-estadio-arena-sword-v1\",\"c98ec2a5f01c44f982f3f4a0262adfa5766e19af\",\"e6b5cd2962ac7bbb56d094e481f2a9c0449a02f9fcd10981b3da9b6d7e5accd1\",[34,24],{\"soleira sul visual\":[17,23],\"acesso norte visual\":[17,4],\"oponente visual\":[17,10],\"posição de entrada visual\":[17,19]}],[\"19-circhester-estadio-missao-shield-v1\",\"607a860ebb395452f61a8ba305007eaf03d74254\",\"38118def5e90d1d5e7a7c5da46bd1e94597b7bb4baac2e3dd011804b3af9c6af\",[34,40],{\"soleira sul visual\":[17,39],\"acesso norte visual\":[17,4],\"área 1\":[9,30],\"área 2\":[26,21],\"último trecho com baixa visibilidade\":[17,8],\"detector visual / início\":[17,38]}],[\"19-circhester-estadio-missao-sword-v1\",\"171bbc91e7bff86f878529065ca52e411f7629cb\",\"4f8f64e43aa54c9195fb4a7cceb84472d00936cbf891c6dcf3e77571366394df\",[34,40],{\"soleira sul visual\":[17,39],\"acesso norte visual\":[17,4],\"área 1\":[9,30],\"área 2\":[26,21],\"último trecho com baixa visibilidade\":[17,8],\"detector visual / início\":[17,38]}],[\"19-circhester-estadio-recepcao-v1\",\"dc9903cbf4441cc59cfb77261594c6a7f0e7499f\",\"d4a6aa4b9c0dda12a0efb5380d968bf5d7a665bae80201a740bb4e183901958f\",[29,19],{\"soleira sul visual\":[14,18],\"acesso norte visual\":[14,4],\"encontro com Hop\":[14,10]}],[\"20-circhester-bobs-your-uncle-v1\",\"e3d92031c1bb41e7685024000a7f949a07d9348b\",\"83bf0350b2b7fdb057730c8f1e7735dfa581f3398cf19476a408e9c332933b4a\",[31,22],{\"soleira sul visual\":[12,21],\"mesa da cena Sonia e Hop\":[25,12],\"tapeçaria da cena\":[26,6]}]]")
# These cells are authored for the approved 2D art, not claimed as the
# trap positions of the original 3D game. The pads mark where sections join.
PITS={(13,9),(22,10),(26,10),(18,11),(10,12),(14,13),(26,13),(8,14),(19,14),
      (17,19),(12,22),(18,23),(7,25),(15,25),(23,25),
      (11,31),(7,32),(23,32),(18,34),(9,35),(25,35)}
PROPS={(6,8),(6,9),(25,8),(25,9),(27,11),(27,12),(6,12),(6,13),
       (6,19),(6,20),(25,19),(25,20),(27,22),(27,23),(6,23),(6,24),
       (6,30),(6,31),(25,30),(25,31),(6,34),(6,35),(27,33),(27,34),(27,35)}
PROPS|={(x,y) for y,a,b in ((8,16,18),(11,6,8),(21,25,27),(24,5,7),(30,8,10),(33,21,23)) for x in range(a,b+1)}

def rect(x1,x2,y1,y2):
    return {(x,y) for x in range(x1,x2+1) for y in range(y1,y2+1)}
def sha(raw):
    return sha256(raw).hexdigest()

def geometry(slug):
    if "-missao-" in slug:
        # Signed joins prevent walking round all three courses along the walls.
        fields=rect(5,28,29,36)|rect(5,28,18,25)|rect(5,28,7,14)
        passes=rect(14,19,37,38)|rect(7,10,26,28)|rect(23,26,15,17)|rect(15,18,5,6)
        dry=(fields|passes)-(PROPS|PITS)
        return dry,(17,38),[(9,31),(9,27),(24,21),(24,16),(17,9),(17,5)],[(17,4),(17,39)]
    if "-arena-" in slug:
        return rect(15,19,9,22),(17,19),[(17,11),(17,10)],[(17,4),(17,23)]
    if "-recepcao-" in slug:
        return rect(12,16,6,17)|{(14,5)},(14,17),[(14,10),(14,11),(14,5)],[(14,18),(14,4)]
    # Stop on the near side of the eastern table, never on its furniture.
    return rect(10,14,13,20)|rect(14,23,12,13)|{(24,12),(24,13)},(12,20),[(24,12)],[(12,21)]

def distances(start,dry):
    todo=deque([start]); d={start:0}
    while todo:
        x,y=todo.popleft()
        for _,dx,dy,_ in lab.DIRS:
            q=x+dx,y+dy
            if q in dry and q not in d:
                d[q]=d[(x,y)]+1
                todo.append(q)
    return d

def stage(approved,seed,out):
    tmp=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    lab.need(os.environ.get("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.resolve()==tmp,
             "new hosted scratch required")
    _,tpl,tables=lab.donor_interior(seed)
    out.mkdir()
    rooms={}
    for slug,meta_pin,png_pin,(w,h),anchors in PINS:
        mb=(approved/(slug+".json")).read_bytes()
        art=(approved/(slug+".png")).read_bytes()
        doc=json.loads(mb)
        lab.need(lab.blob(mb)==meta_pin and sha(art)==png_pin and doc["mapid"] is None and
                 doc["tiles"]==[w,h] and doc["tilepx"]==32 and doc["anchors_visual_only"]==anchors and
                 not any(doc[k] for k in ("events_added","collision_authored","engine_tested")),
                 "Circhester board changed: "+slug)
        image=Image.open(io.BytesIO(art)).convert("RGBA")
        lab.need(image.size==(w*32,h*32),"Circhester board grid is wrong")
        dry,entry,contacts,thresholds=geometry(slug)
        lab.need(all(0<x<w-1 and 0<y<h-1 for x,y in dry) and not any(p in dry for p in thresholds),
                 "boundary unexpectedly open")
        reach=distances(entry,dry)
        # A few cells behind painted rocks can become disconnected; seal
        # those off rather than creating a hidden second route or spawn.
        lab.need(all(p in reach for p in contacts),"a painted landmark is not reachable: "+slug)
        dry=set(reach)
        if "-missao-" in slug:
            for y_cut,x_lo,x_hi in ((27,7,10),(16,23,26)):
                row={p for p in dry if p[1]==y_cut}
                lab.need(row and all(x_lo<=x<=x_hi for x,_ in row) and
                         contacts[-1] not in distances(entry,dry-row),
                         "route bypasses an authored course checkpoint")
        flags=[[15]*w for _ in range(h)]
        for x,y in dry:
            flags[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in dry)
        body,role,atlas=lab.layer.materialize(visual.render_layers(image,dry,set(),w,h),flags,set(),tpl,tables,1,"QA_Galar05_"+slug)
        m=lab.gon.loads(body).attrs
        dims,tiles=lab.gon.table_values(m["@data"])
        mask=lab.gon.table_values(role.attrs["@passages"])[1]
        tags=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
        lab.need(dims==(3,w,h,3) and not m["@events"] and not m["@encounter_list"] and
                 all((mask[t]&15)==flags[(j//w)%h][j%w] and tags[t]!=10 for j,t in enumerate(tiles) if t),
                 "engine tile flags changed")
        ra=lab.gon.serialize([None,role]); ar=lab.visual.png(atlas)
        for suffix,raw in ((".rxdata",body),("-role.rxdata",ra),("-atlas.png",ar)):
            (out/(slug+suffix)).write_bytes(raw)
        rooms[slug]={"map_id":None,"size":[w,h],"entry":entry,"contacts":contacts,"sealed":thresholds,
            "steps_to_contacts":[reach[p] for p in contacts],"map_sha256":sha(body),
            "role_sha256":sha(ra),"atlas_sha256":sha(ar),"art_sha256":png_pin,"events":0,"warps":0,
            "pit_art_candidates":sorted(PITS) if "-missao-" in slug else [],
            "safe_cells":sorted(dry) if "-missao-" in slug else []}
    for name in ("arena","missao"):
        a,b=[rooms[f"19-circhester-estadio-{name}-{e}-v1"] for e in ("sword","shield")]
        lab.need(a["atlas_sha256"]!=b["atlas_sha256"],"editions cannot be distinguished")
    (out/"receipt.json").write_text(json.dumps({"rooms":rooms,"mechanics_mounted":False,"native":False,
        "installer":False},sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G05_CIRCHESTER_ROOMS_OK rooms=6 editions=2 warps=0 native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
