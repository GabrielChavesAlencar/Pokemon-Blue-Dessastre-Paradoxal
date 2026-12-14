"""Stage the approved Giant's Mirror dry north/south spine with every exit sealed."""
from hashlib import sha256,sha1
from pathlib import Path
import io,json,os,sys
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_post_ceremony_sealed_layouts as visual
from galar_g02_six_map_bundle import check_cell
ROOT=Path(__file__).resolve().parent
SLUG="40-giants-mirror-v2"
PINS=("b9ba39abb58c29188e138596ffda535170af1cee","ae4e31313d201be1c92983c6bae5c2fe89fffb45")
W,H=30,46
NORTH=((16,0),(16,1),8)
SOUTH=((13,45),(13,44),2)
def sha(a):return sha256(a).hexdigest()
def blob(a):return sha1(f"blob {len(a)}\0".encode()+a).hexdigest()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(approved,seed,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.resolve().parent==tmp,"scratch only")
    meta=(approved/(SLUG+".json")).read_bytes(); png=(approved/(SLUG+".png")).read_bytes()
    g=json.loads(meta)
    ck((blob(meta),blob(png))==PINS and g["sha256_imagem"]==sha(png) and g["dimensoes_grade"]==[W,H]
       and g["tile_px"]==32 and g["apenas_geometria_visual"] and not g["integrado"],"changed approved Giant's Mirror")
    paths=g["geometria"]["walk_intent"]
    ck(["N","Hammerlocke Hills",54,0,"encosta"] in paths and ["S","Stony Wilderness",44,100,"encosta"] in paths,"changed artistic portals")
    reg=json.loads((ROOT/"extended_registry.json").read_bytes())["maps"]["galar:swsh:giants_mirror"]
    ck((reg["id"],reg["state"],reg["owner"])==(7052,"reserved","galar"),"map reservation changed")
    im=Image.open(io.BytesIO(png)).convert("RGBA")
    ck(im.size==(W*32,H*32) and im.getchannel("A").getextrema()==(255,255),"invalid approved art")
    px=im.load(); road=px[16*32+8,3*32+10][:3]
    ck(road[0]>150 and road[0]>road[1]>road[2] and road[1]>100,"northern sample is not painted dry road")
    counts={(x,y):sum(all(abs(a-b)<=9 for a,b in zip(px[32*x+i,32*y+j][:3],road))
       for j in range(32) for i in range(32)) for x in range(W) for y in range(H)}
    ck(all(counts[q]>=350 for q in [*NORTH[:2],*SOUTH[:2]]),"the four approved road-cap cells lack dry art")
    # The central lane follows the reference. No arbitrary lawn, lake,
    # grass patches, west Dusty Bowl branch or south lake shores are armed.
    # Row windows follow the continuous north/south road on the signed image.
    # Junctions at rows 20-24 and 28-36 still have painted side branches;
    # those pixels are not part of this corridor's seal.
    profile=((1,8,15,16),(9,13,14,15),(14,18,14,15),
             (19,25,14,15),(26,29,13,15),(30,32,12,13),
             (33,42,11,12),(43,44,11,13))
    allowed={(x,y) for y0,y1,x0,x1 in profile for y in range(y0,y1+1)
             for x in range(x0,x1+1) if counts[x,y]>=350}
    active=set(lab.distances(NORTH[1],allowed))
    if SOUTH[1] not in active or not 45<=len(active)<=110:
        # Show exact painted coverage without changing any collision or gate.
        for y in range(H):
            road_row={str(x):counts[x,y] for x in range(5,24) if counts[x,y]>=200}
            active_row=sorted(x for x,yy in active if yy==y)
            print(f"MIRROR_PAINT_ROW y={y} connected={active_row} painted={json.dumps(road_row, separators=(',',':'))}",flush=True)
        print(f"MIRROR_PAINT_SUMMARY north_rgb={road} active={len(active)} south_connected={SOUTH[1] in active}",flush=True)
    ck(SOUTH[1] in active and 45<=len(active)<=110 and all((y in range(1,H-1) and 9<=x<=17) for x,y in active),
       "road needs a visibly safe four-way north-south corridor")
    masks=[[15]*W for _ in range(H)]
    for x,y in active:
        masks[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in active)
    _,template,tables=lab.donor_interior(seed)
    name="QA_Galar05_GiantsMirrorDry"
    raw,role,atlas=lab.layer.materialize(visual.render_layers(im,active,set(),W,H),masks,set(),template,tables,1,name)
    m=lab.gon.loads(raw).attrs
    td,tiles=lab.gon.table_values(m["@data"])
    flags=lab.gon.table_values(role.attrs["@passages"])[1]
    tt=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
    ck(td==(3,W,H,3) and not m["@events"] and not m["@encounter_list"] and all(
       (flags[t]&15)==masks[(i//W)%H][i%W] and tt[t]!=10 for i,t in enumerate(tiles) if t),"bad collision or encounters")
    check_cell(raw,role,*NORTH); check_cell(raw,role,*SOUTH)
    out.mkdir()
    buffer=io.BytesIO()
    atlas.save(buffer,format="PNG",optimize=False)
    sheet=buffer.getvalue(); tileset=lab.gon.serialize([None,role])
    for file,data in (("Map7052.rxdata",raw),("role.rxdata",tileset),(name+".png",sheet)):(out/file).write_bytes(data)
    report={"map":7052,"north":NORTH,"south":SOUTH,"walkable":len(active),"map_sha256":sha(raw),"role_sha256":sha(tileset),
        "atlas_sha256":sha(sheet),"active_transfers":0,"encounters":False,"native":False,"installer":False}
    (out/"receipt.json").write_text(json.dumps(report,sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G05_GIANTS_MIRROR_DRY_SOURCE_OK map=7052 gates_sealed=2 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
