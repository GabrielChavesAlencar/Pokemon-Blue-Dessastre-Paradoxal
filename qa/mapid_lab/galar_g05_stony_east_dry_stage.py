"""Prove the sealed east approach of the approved Stony Wilderness board."""
from hashlib import sha256
from pathlib import Path
import io,json,os,sys
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_post_ceremony_sealed_layouts as visual
from galar_g02_six_map_bundle import check_cell
from galar_g05_giants_mirror_dry_stage import blob,ck

W,H=58,28
SLUG="38-stony-wilderness-v2"
PINS=("9ab50bcee9ffaafb87122ff504730f5e0c46fc0d","c0a5e8ff5b3cea9bff878385ef983e16ba45b0a0")
EAST=((57,9),(56,9),6)
INNER=(33,13)
ROLE="QA_Galar05_StonyEastDry"
def sha(b):return sha256(b).hexdigest()
def stage(faces,seed,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.resolve().parent==tmp,"stage scratch only")
    src,jpg=((faces/(SLUG+ext)).read_bytes() for ext in (".json",".png"))
    p=json.loads(src)
    ck((blob(src),blob(jpg))==PINS and sha(jpg)==p["sha256_imagem"] and
       p["dimensoes_grade"]==[W,H] and p["tile_px"]==32 and p["apenas_geometria_visual"] and not p["integrado"],"art pin mismatch")
    geo=p["geometria"]
    ck(["E","Giant’s Mirror",100,34,"encosta"] in geo["walk_intent"] and
       ["S","Bridge Field",53,100,"terra firme"] in geo["walk_intent"] and
       ["viaduto elevado, não atravessável neste plano",49,84] in geo["rendered_props"],"approved contact or deck role drift")
    reg=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]["galar:swsh:stony_wilderness"]
    ck((reg["owner"],reg["id"],reg["state"])==("galar",7050,"reserved"),"map registry conflict")
    im=Image.open(io.BytesIO(jpg)).convert("RGBA")
    ck(im.size==(W*32,H*32) and im.getchannel("A").getextrema()==(255,255),"art pixel format changed")
    px=im.load()
    # Exact authored center color also appears on the verified Giant's Mirror lane.
    road=(197,165,113)
    counts={(x,y):sum(all(abs(t-s)<=9 for t,s in zip(px[32*x+i,32*y+j][:3],road))
            for j in range(32) for i in range(32))
            for x in range(32,W) for y in range(8,18)}
    ck(min(counts.get(q,0) for q in (*EAST[:2],INNER))>=350,"expected east cap, stand or interior landing not on painted dirt")
    usable={(x,y) for (x,y),count in counts.items() if x<W-1 and count>=350}
    active=set(lab.distances(EAST[1],usable))
    if INNER not in active:
        rows={y:{x:counts[x,y] for x in range(32,W) if counts[x,y]>=200} for y in range(8,18)}
        print("STONY_EAST_PAINT",json.dumps(rows,sort_keys=True),flush=True)
    ck(INNER in active and 23<=len(active)<=85,"painted east spine not four-way connected; no exit added")
    masks=[[15]*W for _ in range(H)]
    for x,y in active:
        masks[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in active)
    ck(masks[23].count(15)==masks[24].count(15)==W,"viaduct becomes walkable")
    _,template,table=lab.donor_interior(seed)
    raw,role,atlas=lab.layer.materialize(visual.render_layers(im,active,set(),W,H),masks,set(),template,table,1,ROLE)
    m=lab.gon.loads(raw).attrs
    dims,tiles=lab.gon.table_values(m["@data"])
    f=lab.gon.table_values(role.attrs["@passages"])[1]
    tags=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
    ck(dims==(3,W,H,3) and not m["@events"] and not m["@encounter_list"] and all(
       (f[t]&15)==masks[(i//W)%H][i%W] and tags[t]!=10 for i,t in enumerate(tiles) if t),"unexpected gameplay data")
    check_cell(raw,role,*EAST)
    out.mkdir()
    buf=io.BytesIO()
    atlas.save(buf,format="PNG",optimize=False)
    sheet=buf.getvalue()
    tilebytes=lab.gon.serialize([None,role])
    for k,b in (("Map7050.rxdata",raw),("role.rxdata",tilebytes),(ROLE+".png",sheet)):(out/k).write_bytes(b)
    proof={"map":7050,"east":EAST,"connects_to_visual_peer":7052,"visible_inner_stand":INNER,
           "walkable":len(active),"map_sha256":sha(raw),"role_sha256":sha(tilebytes),"art_sha256":sha(sheet),
           "new_transfers":0,"bridge_walkable":False,"native":False}
    (out/"receipt.json").write_text(json.dumps(proof,sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G05_STONY_EAST_DRY_SOURCE_OK map=7050 east_sealed=true bridge_sealed=true native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
