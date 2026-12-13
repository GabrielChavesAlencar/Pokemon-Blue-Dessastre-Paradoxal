"""Build the signed Route 5 bridge and all five grass polygons, sealed in hosted scratch."""
from collections import Counter
from hashlib import sha256
import io,json,os,sys
from pathlib import Path
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_post_ceremony_sealed_layouts as visual
import galar_g03_route3_grass_stage as field
from galar_g02_six_map_bundle import check_cell

SLUG="05-rota-05-v3"
PINS=("db71dd495ef7a4a973ef2ab58cfe9e8fc790ea13","39b80e35b0089f1ff7465e0686878f85cd6a74de")
W,H=84,35
ENTRY=(1,12)
OUT=(82,14)
DOORS=(((0,12),ENTRY,4),((83,14),OUT,6))

def sha(data):
    return sha256(data).hexdigest()

def stage(approved,archive,out):
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir()
             and not out.resolve().is_relative_to(lab.gon.ROOT),"fresh hosted scratch required")
    manifest=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    for key,mid in (("route_05",7015),("turffield",7003),("hulbury",7004)):
        row=manifest["galar:swsh:"+key]
        lab.need((row["owner"],row["id"],row["state"])==("galar",mid,"reserved"),"wrong regional reservation")
    raw=(approved/(SLUG+".json")).read_bytes()
    png=(approved/(SLUG+".png")).read_bytes()
    lab.need((lab.blob(raw),lab.blob(png))==PINS,"Route 5 source identity changed")
    rec=json.loads(raw)
    g=rec["geometria"]
    im=Image.open(io.BytesIO(png)).convert("RGBA")
    lab.need(rec["integrado"] is False and rec["apenas_geometria_visual"] is True
             and rec["dimensoes_grade"]==[W,H] and rec["tile_px"]==32
             and sha(png)==rec["sha256_imagem"] and im.size==(32*W,32*H)
             and im.getchannel("A").getextrema()==(255,255),"wrong exact Route 5 image")
    lab.need([(p["name"],p["x"],p["y"]) for p in g["connectors"]]==
             [("Turffield",0,36),("Hulbury",100,41)] and g["whole_trees"]==69,
             "approved corridor landmarks changed")
    rows=g["visual_mask_rows"]
    lab.need(len(rows)==H and all(len(s)==W for s in rows) and
         dict(Counter("".join(rows)))==g["visual_counts"],"corrupt approved classification")
    lab.need(all(rows[y][x]=="B" for y in range(H) for x in range(W)
                if x in (0,W-1) or y in (0,H-1)),"unsafe perimeter")
    path={(x,y) for y in range(H) for x in range(W) if rows[y][x]=="P"}
    grass={(x,y) for y in range(H) for x in range(W) if rows[y][x]=="G"}
    route=lab.distances(ENTRY,path)
    clear=path|grass
    # Bridge deck is explicit P, not a shortcut over the ravine. Restrict
    # passability to P/G, not the ambiguous decorative ground next to buildings.
    lab.need(len(path)==401 and len(grass)==159 and len(lab.distances(ENTRY,clear))==560 and
        len(route)==377 and route.get(OUT)==83 and lab.distances(OUT,path).get(ENTRY)==83 and
        all((x,13) in route for x in range(39,55)) and
        len(g["draft_normalized"]["grass"])==5,"dry bridge route or signed habitat changed")
    mask=[[15]*W for _ in range(H)]
    for x,y in clear:
        mask[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in clear)
    _,base,tables=lab.donor_interior(archive)
    body,role,atlas=lab.layer.materialize(visual.render_layers(im,path,grass,W,H),mask,
         grass,base,tables,1,"QA_Galar04_Route5")
    m=lab.gon.loads(body).attrs
    dims,indices=lab.gon.table_values(m["@data"])
    terrain=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
    passable=lab.gon.table_values(role.attrs["@passages"])[1]
    cells={(i%W,(i//W)%H) for i,t in enumerate(indices) if t and terrain[t]==10}
    lab.need(dims==(3,W,H,3) and not m["@events"] and not m["@encounter_list"] and cells==grass
             and all((passable[t]&15)==mask[(i//W)%H][i%W] and
                     (terrain[t]==10)==(i//(W*H)==1 and (i%W,(i//W)%H) in grass)
                     for i,t in enumerate(indices) if t),"unexpected movement, habitat or gameplay activation")
    for cap,stand,facing in DOORS:
        check_cell(body,role,cap,stand,facing)
    ro=lab.gon.serialize([None,role])
    ap=lab.visual.png(atlas)
    out.mkdir()
    (out/"Map7015.rxdata").write_bytes(body)
    (out/"candidate-role.rxdata").write_bytes(ro)
    (out/"QA_Galar04_Route5.png").write_bytes(ap)
    proof={"map":7015,"map_sha256":sha(body),"role_sha256":sha(ro),"atlas_sha256":sha(ap),
           "bridge_dry_steps":83,"walkable":len(clear),"grass":[[list(p) for p in group] for group in field.components(grass)],
           "doors":[{"cap":list(c),"stand":list(s),"facing":f,"peer":p}
                 for (c,s,f),p in zip(DOORS,(7003,7004))],"open_doors":0,
           "events":0,"stock_encounters":False,"native":False,"installer":False}
    (out/"receipt.json").write_text(json.dumps(proof,sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G04_ROUTE5_BRIDGE_SOURCE_OK dry_steps=83 grass=159 clear=560 native=false installer=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
