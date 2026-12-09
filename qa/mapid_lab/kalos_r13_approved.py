"""Prove the exact R13 V1 review and source contracts; the panorama is never mounted."""
from base64 import b64decode
from gzip import decompress
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image
from qa.mapid_lab.kalos_r06_approved import need, PIN, ATLAS
from qa.mapid_lab.kalos_r02_authored_kanto import travel

W,H=130,86
CELLS="73fdf198281b9dcdb911e50081f1b1f54bba1de7cbb85b0646bc2554074eedbb"
KIT="07dc525f0824ba0fa708b7a9d728c7f4c872f1740cfa2e9c3ae141240b44b99d"
RGB="f948f4e8dc57880b372cfedd152ae3637c1b2f41caa5aa506258858e4670374d"
PREVIEW="64e3ca44fa36b0de55bc4eac5d2890b8a562de1ca603a5099335ead3d54b87da"
ID={"R13_NORTE":5121,"R13_SUL":5122,"COUMARINE_ALTA":5037,"USINA_ENTRADA":5158,"LUMIOSE_NORTE":5097}
DRY={"sand","path","green","stair","catwalk","north_gate","courtyard"}

def sha(x):return sha256(x).hexdigest()

def load_asset(name,digest):
    p=Path(__file__)
    packed=(b"".join(p.with_name(f"r13-{name}.part{i}").read_bytes() for i in range(3))
            if name.endswith(".png") else p.with_name("r13-"+name+".b64").read_bytes())
    raw=decompress(b64decode(packed.strip(),validate=True))
    need(sha(raw)==digest,"approved review data changed")
    return raw

def stage(stock,source,frlg,out):
    need(out.parent.name.startswith("mapid-kalos-r13-approved-") and not out.exists(),"private review workspace only")
    need(subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN,
         "original source commit differs")
    sys.path[:0]=[str(source/"qa/kalos_fossil_windows"),str(source/"scripts/regions"),str(source)]
    import standalone
    import kalos_opening_bundle as b
    import kalos_route13_fly as fly
    import kalos_power_plant as plant
    import kalos_lumiose_north as power
    need(all(Path(m.__file__).resolve().is_relative_to(source) for m in (standalone,b,fly,plant,power)),
         "wrong source modules")
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={r["symbol"]:r for r in catalog["maps"]}
    need(catalog["source"]==PIN and {a:rows[a]["id"] for a in ID}==ID,"wrong regional identities")
    early=b.opening_layouts(route13_fly_mode=True)
    joined=b.opening_layouts(power_plant_mode=True)
    late=b.opening_layouts(lumiose_north_mode=True)
    need(set(early["R13_NORTE"]["links"])=={"COUMARINE_ALTA"} and "R13_SUL" not in early and
         "LUMIOSE_NORTE" not in joined["R13_SUL"]["links"],"source frontier no longer stays closed")
    specs=[
      (early,"COUMARINE_ALTA","R13_NORTE",([18,23],[18,22]),([13,0],[13,1])),
      (joined,"R13_NORTE","R13_SUL",([21,22],[21,21]),([14,0],[14,1])),
      (joined,"R13_SUL","USINA_ENTRADA",([6,10],[6,11]),([9,14],[9,13])),
      (late,"R13_SUL","LUMIOSE_NORTE",([27,22],[27,21]),([4,0],[4,1])),
    ]
    for folder,a,z,front,back in specs:
        lhs,rhs=folder[a]["links"][z],folder[z]["links"][a]
        need((lhs["trigger"],lhs["standing"])==front and (rhs["trigger"],rhs["standing"])==back,
             "source reciprocal port differs: "+a+" / "+z)
    for gate,callback,wanted in (
            (("COUMARINE_ALTA","R13_NORTE"),fly.gate,b"BlueKalosRoute13Fly.route_open?"),
            (("R13_SUL","USINA_ENTRADA"),lambda pg:plant.gate(pg,"access"),b"BlueKalosPowerPlant.access_open?"),
            (("R13_SUL","LUMIOSE_NORTE"),power.gate,b"BlueKalosLumioseNorth.north_open?")):
        a,z=gate
        page=b.event_page(warp=(ID[z],1,1,6),touch=True)
        callback(page)
        need(page.attrs["@list"][0].attrs["@parameters"]==[12,wanted],"source guard changed: "+a+" / "+z)

    plan=json.loads(load_asset("cells.json",CELLS))
    need(plan["composite_only"] is True and plan["source"]==PIN and plan["extent"]==[W,H] and
         plan["kit_tiles"]==223,"panorama scope differs")
    for k,(mid,_dims,digest) in plan["maps"].items():
        need((mid,digest)==(rows[k]["id"],rows[k]["geometry_sha256"]),"source registry preimage differs")
    dense=plan["cells"]
    need(len(dense)==W*H,"wrong canvas dimensions")
    roles={};tiles={}
    for i,(x,y,role,_height,colors) in enumerate(dense):
        need((x,y)==(i%W,i//W) and 1<=len(colors)<=2,"malformed ordered cell")
        roles[x,y]=role;tiles[x,y]=colors
    marks=plan["visual"]
    gate,a=map(tuple,marks["north"])
    south,plant_apron=map(tuple,(marks["south_apron"],marks["plant_apron"]))
    dry={p for p,r in roles.items() if r in DRY}
    reach=travel(dry,a)
    need(reach.get(south)==travel(dry,south).get(a)==102 and reach.get(plant_apron)==124,
         "approved geometry differs")
    need({p for p in dry if p[0] in (0,W-1) or p[1] in (0,H-1)}=={gate} and
         all(tuple(marks[k]) not in dry for k in ("south_sealed","plant_sealed")),"unowned exit opened")
    need(len(marks["hatches"])==5 and all(tuple(x) not in dry for x in marks["hatches"].values()) and
         len(marks["rails"])==6 and len(plan["tree_stamps"])==9,"sealed landmarks changed")

    sheets,graphics,_=standalone.palettes(frlg,b.loads((stock/"Data/Tilesets.rxdata").read_bytes()))
    found=[raw for p,raw in graphics.items() if p.startswith("Graphics/Tilesets/") and sha(raw)==ATLAS]
    need(bool(found) and all(raw==found[0] for raw in found),"missing exact Kanto atlas")
    atlas=Image.open(BytesIO(found[0])).convert("RGBA")
    kit=Image.open(BytesIO(load_asset("kit-derivado-kanto.png",KIT))).convert("RGBA")
    need(atlas.size==(256,16064) and kit.size==(256,896),"invalid approved palette")
    pic=Image.new("RGBA",(W*32,H*32))
    cache={}
    blanks=set()
    for (x,y),stack in tiles.items():
        for z,t in enumerate(stack):
            need(384<=t<=4622,"unregistered visual tile")
            if t not in cache:
                row,col=divmod(t-(384 if t<4400 else 4400),8)
                origin=atlas if t<4400 else kit
                cache[t]=origin.crop((col*32,row*32,col*32+32,row*32+32))
                if not cache[t].getchannel("A").getbbox():blanks.add(t)
            if t in blanks:need(t in {4455,4462,4477},"unexpected transparent overlay")
            pic.alpha_composite(cache[t],(x*32,y*32))
    need(blanks=={4455,4462,4477} and sha(pic.convert("RGB").tobytes())==RGB,"exact R13 visual digest differs")
    out.mkdir()
    print("KALOS_R13_APPROVED_V1_SEPARATE_SOURCE_QA_OK "+json.dumps({
        "preview_sha256":PREVIEW,"scene_ids":[5121,5122],"source_pair_checks":len(specs),
        "steps_to_lumiose_apron":102,"steps_to_plant_apron":124,"only_coumarine_edge":True,
        "plant_and_lumiose_sealed":True,"events_mounted":False,"panorama_merged":False,
        "native":False,"published":False},sort_keys=True))
