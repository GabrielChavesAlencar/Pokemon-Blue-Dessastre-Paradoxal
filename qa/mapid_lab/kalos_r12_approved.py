"""Prove the exact R12 V1 review and source contracts; the panorama is never mounted."""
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

W,H=81,50
CELLS="5702f01dcb164a02c841f701c7cdb62cb9a8fce3370f8afbd9772aa89ee9dd87"
KIT="906df57836aaf080ed687a4231acd5621265230b04f408bac7a4c8f243bf65a6"
RGB="59d89354edd6de4ba0fe2919aeb04a56e3cf3e29991efd57de5b56f5a6b8be4b"
PREVIEW="de08e30a0e170a7b4087ba1cf8c1def6b16f12f35e0155fda53779f2dc62532d"
ID={"R12_OESTE":5120,"R12_LESTE":5119,"RANCHO_BAA":5133,"SHALOUR":5140,
    "COUMARINE_MARINA":5042,"AZURE_ESTREITO":5019}
DRY={"grass","tall","road","sand","gate","flower","pasture","ranch-lane"}

def sha(x):return sha256(x).hexdigest()

def load_asset(name,digest):
    raw=decompress(b64decode(Path(__file__).with_name("r12-"+name+".b64").read_bytes().strip(),validate=True))
    need(sha(raw)==digest,"approved review data changed")
    return raw

def stage(stock,source,frlg,out):
    need(out.parent.name.startswith("mapid-kalos-r12-approved-") and not out.exists(),"private review workspace only")
    need(subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN,
         "original source commit differs")
    sys.path[:0]=[str(source/"qa/kalos_fossil_windows"),str(source/"scripts/regions"),str(source)]
    import standalone
    import kalos_opening_bundle as b
    import kalos_route12_surf as surf
    import kalos_coumarine_coast as coast
    import kalos_azure_bay as azure
    need(all(Path(m.__file__).resolve().is_relative_to(source) for m in (standalone,b,surf,coast,azure)),
         "wrong source modules")
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    rows={r["symbol"]:r for r in catalog["maps"]}
    need(catalog["source"]==PIN and {a:rows[a]["id"] for a in ID}==ID,"wrong regional identities")
    early=b.opening_layouts(route12_surf_mode=True)
    town=b.opening_layouts(coumarine_coast_mode=True)
    late=b.opening_layouts(azure_bay_mode=True)
    need(set(early["R12_OESTE"]["links"])=={"SHALOUR"} and "R12_LESTE" not in early and
         "AZURE_ESTREITO" not in town["R12_LESTE"]["links"],"source-stage frontier no longer stays closed")
    need(surf.GATE==("SHALOUR","R12_OESTE") and
         ("R12_LESTE","AZURE_ESTREITO") in azure.EDGES,"foreign owner for a guard")
    need((1701,(4,12),"KALOS_R12_BREEDER","lapras") in surf.EVENTS["R12_OESTE"] and
         b'"KALOS_R12_BREEDER", [4, 12]' in Path(surf.__file__).with_name(surf.RUNTIME).read_bytes(),
         "wrong position-bound Lapras source")
    page=b.event_page(warp=(5120,1,13,6),touch=True)
    surf.gate(page,mega_required=True)
    need(page.attrs["@list"][0].attrs["@parameters"]==[12,b"BlueKalosRoute12Surf.route_open?(true)"],
         "Shalour Surf condition differs")
    pair_specs=[
      (early,"SHALOUR","R12_OESTE",([36,13],[35,13]),([0,13],[1,13])),
      (town,"R12_OESTE","R12_LESTE",([30,13],[29,13]),([0,12],[1,12])),
      (town,"R12_LESTE","RANCHO_BAA",([14,0],[14,1]),([13,19],[13,18])),
      (town,"R12_LESTE","COUMARINE_MARINA",([34,12],[33,12]),([0,13],[1,13])),
      (late,"R12_LESTE","AZURE_ESTREITO",([25,0],[25,1]),([12,21],[12,20])),
    ]
    for folder,a,z,front,back in pair_specs:
        lhs,rhs=folder[a]["links"][z],folder[z]["links"][a]
        need((lhs["trigger"],lhs["standing"])==front and (rhs["trigger"],rhs["standing"])==back,
             "source-staged reciprocal port differs: "+a+" / "+z)
    need(town["RANCHO_BAA"]["links"].keys()=={"R12_LESTE","RANCHO_BAA_SEDE"} and
         all("SKIDDO" not in row[2] for row in coast.EVENTS["RANCHO_BAA"]),"ranch roles changed")

    plan=json.loads(load_asset("cells.json",CELLS))
    need(plan["composite_only"] is True and plan["source"]==PIN and plan["size"]==[W,H] and
         plan["kit_entries"]==236,"panorama scope differs")
    for k,(mid,_dims,digest) in plan["base_maps"].items():
        need((mid,digest)==(rows[k]["id"],rows[k]["geometry_sha256"]),"source registry preimage differs")
    dense=plan["cells"]
    need(len(dense)==W*H,"wrong canvas dimensions")
    roles={};tiles={}
    for i,(x,y,role,colors) in enumerate(dense):
        need((x,y)==(i%W,i//W) and 1<=len(colors)<=2,"malformed ordered cell")
        roles[x,y]=role;tiles[x,y]=colors
    marks=plan["visual_anchors"]
    shalour0,a=map(tuple,marks["shalour"])
    harbor0,z=map(tuple,marks["coumarine"])
    dry={p for p,r in roles.items() if r in DRY}
    water={p for p,r in roles.items() if r in ("sea","shallows") and p[0] not in (0,W-1) and p[1] not in (0,H-1)}
    strip=list(map(tuple,marks["surf_sample_strip"]))
    crossing=set(strip[1:-1])
    need(len(crossing)==7 and crossing<=water and strip[0] in travel(dry,a)
         and strip[-1] not in travel(dry,a) and z not in travel(dry,a),"a crossing now bypasses the channel")
    both=dry|crossing
    need(travel(both,a).get(z)==travel(both,z).get(a)==91,"review geometry no longer matches the approved transit")
    need({p for p in dry if p[0] in (0,W-1) or p[1] in (0,H-1)}=={shalour0,harbor0} and
         tuple(marks["azure_direction_only"]) not in both,"unowned rim activation")
    pens=plan["feature_masks"]["pens"]
    need(len(pens)==2 and all((x,y) not in both for q in pens for x in range(q[0],q[2]+1)
         for y in range(q[1],q[3]+1)),"decorative Skiddo enclosure can be entered")
    need(tuple(marks["ranch_approach"]) in travel(both,a) and
         len(plan["feature_masks"]["tree_stamps"])==18,"approved ranch/trees changed")

    sheets,graphics,_=standalone.palettes(frlg,b.loads((stock/"Data/Tilesets.rxdata").read_bytes()))
    found=[raw for p,raw in graphics.items() if p.startswith("Graphics/Tilesets/") and sha(raw)==ATLAS]
    need(bool(found) and all(raw==found[0] for raw in found),"missing exact Kanto atlas")
    atlas=Image.open(BytesIO(found[0])).convert("RGBA")
    kit=Image.open(BytesIO(load_asset("kit-derivado-kanto.png",KIT))).convert("RGBA")
    need(atlas.size==(256,16064) and kit.size==(256,960),"invalid approved palette")
    pic=Image.new("RGBA",(W*32,H*32))
    cache={}
    blanks=set()
    for (x,y),stack in tiles.items():
        for z,t in enumerate(stack):
            need(384<=t<=4635,"unregistered visual tile")
            if t not in cache:
                row,col=divmod(t-(384 if t<4400 else 4400),8)
                origin=atlas if t<4400 else kit
                cache[t]=origin.crop((col*32,row*32,col*32+32,row*32+32))
                if not cache[t].getchannel("A").getbbox():blanks.add(t)
            if t in blanks:need(t==4550 and z==1,"unexpected transparent overlay")
            pic.alpha_composite(cache[t],(x*32,y*32))
    need(blanks=={4550} and sha(pic.convert("RGB").tobytes())==RGB,"exact R12 visual digest differs")
    out.mkdir()
    print("KALOS_R12_APPROVED_V1_SEPARATE_SOURCE_QA_OK "+json.dumps({
        "preview_sha256":PREVIEW,"scene_ids":[5120,5119,5133],"source_pair_checks":len(pair_specs),
        "dry_bypass":False,"water_strip_cells":7,"model_steps_each_way":91,
        "lapras_old_contact_retained":True,"side_modules_not_activated":True,"events_mounted":False,
        "panorama_merged":False,"native":False,"published":False},sort_keys=True))
