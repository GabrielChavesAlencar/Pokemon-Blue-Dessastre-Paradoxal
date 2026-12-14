"""Materialize only the approved painted road through Hammerlocke Hills."""
from hashlib import sha1,sha256
from pathlib import Path
import io,json,os,sys
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_post_ceremony_sealed_layouts as visual
from galar_g02_six_map_bundle import check_cell
SLUG="42-hammerlocke-hills-v2"
PINS=("ab93e1fad9a871493a60b78f8b8cd75d09e91dd7","1ad76f8fc32475a8a9b8cba1cf9f4fe97f2c845d")
SIZE=(56,28)
MID=7055
NORTH=((28,2),(28,3),8)
def blob(b):return sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
def sha(b):return sha256(b).hexdigest()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(approved,seed,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==tmp and not out.exists(),"authored scratch only")
    meta=(approved/(SLUG+".json")).read_bytes();png=(approved/(SLUG+".png")).read_bytes()
    g=json.loads(meta);w,h=SIZE
    ck(tuple(map(blob,(meta,png)))==PINS and g["sha256_imagem"]==sha(png) and
       tuple(g["dimensoes_grade"])==SIZE and g["tile_px"]==32 and not g["integrado"] and g["apenas_geometria_visual"] and
       ["N","Hammerlocke",50,0,"portão visual"] in g["geometria"]["walk_intent"],"wrong approved frontage")
    reg=json.loads((Path(__file__).with_name("extended_registry.json")).read_bytes())["maps"]["galar:swsh:hammerlocke_hills"]
    ck((reg["id"],reg["owner"],reg["state"])==(MID,"galar","reserved"),"central registry does not grant map")
    im=Image.open(io.BytesIO(png)).convert("RGBA")
    ck(im.size==(w*32,h*32) and im.getchannel("A").getextrema()==(255,255),"invalid approved art")
    pix=im.load()
    road=pix[28*32,4*32+16][:3]
    ck(road[0]>150 and road[0]>road[1]>road[2] and road[1]>100,"expected sampled paved colors")
    def road_pixels(x,y):
        return sum(all(abs(a-z)<=9 for a,z in zip(pix[32*x+i,32*y+j][:3],road))
                   for i in range(32) for j in range(32))
    stand=NORTH[1]
    # Only the broad middle of the painted road; no grass tiles are enabled.
    counts={(x,y):road_pixels(x,y) for y in range(1,h-1) for x in range(1,w-1)}
    ck(counts[stand]>=530,"unsafe north gate stand")
    paths={p for p,n in counts.items() if n>=350}-{NORTH[0]}
    candidates=lab.distances(stand,paths)
    # Exact color inspection on the pinned board found only 28/1024
    # safe road pixels at the southwestern bottleneck. Do not turn its
    # adjacent trees/cliff into walkable cells to force a second exit.
    ck(len(candidates)==76 and (52,21) in candidates and (11,26) not in candidates,
       "pinned dry northeast-to-southeast approach changed")
    active=set(candidates)
    masks=[[15]*w for _ in range(h)]
    for x,y in active:
        masks[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in active)
    _,template,tables=lab.donor_interior(seed)
    name="QA_Galar05_HammerlockeHills"
    body,role,atlas=lab.layer.materialize(visual.render_layers(im,active,set(),w,h),masks,set(),template,tables,1,name)
    m=lab.gon.loads(body).attrs
    dims,ids=lab.gon.table_values(m["@data"])
    passages=lab.gon.table_values(role.attrs["@passages"])[1]
    tags=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
    ck(dims==(3,w,h,3) and not m["@events"] and not m["@encounter_list"] and all(
        (passages[t]&15)==masks[(i//w)%h][i%w] and tags[t]!=10 for i,t in enumerate(ids) if t),"changed dry passage semantics")
    check_cell(body,role,*NORTH)
    out.mkdir()
    rt=lab.gon.serialize([None,role]);img=lab.visual.png(atlas)
    for f,data in (("Map7055.rxdata",body),("role.rxdata",rt),(name+".png",img)):(out/f).write_bytes(data)
    (out/"receipt.json").write_text(json.dumps({"map":MID,"map_sha256":sha(body),"role_sha256":sha(rt),
      "atlas_sha256":sha(img),"walkable":len(active),"north":NORTH,"active_transfers":0,"southwest_sealed":True,"encounters":False,"native":False,
      "installer":False},sort_keys=True)+"\n")
    print("MAPID_GALAR_G04_HAMMERLOCKE_HILLS_GATE_ROAD_SOURCE_OK map=7055 north_gate=true dry_only=true native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
