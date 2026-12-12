"""Detached G02: approved Wedgehurst Laboratory as an authored RGSS candidate.

The Center is independently surveyed, but its ID remains unassigned. Door
events are stored as a separate blueprint, not in either playable map.
"""
from collections import deque
from hashlib import sha1, sha256
import ctypes
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw

import galar_approved_opening_b01 as approved
import galar_approved_opening_b01c_art as archive_pin
import galar_postwick_pilot as gon
import galar_postwick_v3_route1_pair as layer
import galar_route01_v3_recipe as visual
import galar_wedgehurst_v1_opening_trio as town

TOWN, LAB, NAME = 7001,7024,"QA_Galar_WedgehurstLab_7024_V1"
ART_COMMIT="217bed1d079259139c46f735fc409262acee48a6"
TOWN_COMMIT="afba0a498a201e47988aae85801aac0c7731a019"
LAB_PIN=("03-laboratorio-v1","18cf046824af1e6f5720bc8f0e43597e77e3e59b13f18c134903a994a9c45d8b",
         "59fa028f13057e528442c2a5a30045e3c6c3e9ce3a0647df5114c6e404d3104f",30,18)
CENTER_PIN=("04-centro-pokemon-v1","1f86d1507f02e57836fa5e58d34c76619ff1a3fb3dd4238d960c30cecfc583bb",
            "f332a2f450b0f1aef337bd949d6431a3957bd9ee4058203adf29748fdfae5635",28,17)
ATLAS_REL="Graphics/Tilesets/Interior general.png"
ATLAS_SHA="4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440"
ROLE_KEYS=("@passages","@priorities","@terrain_tags")
ROLE_SHA=("0295d5c3d2f4600dd39084eff57eb3a2bc260e901a254479437a171486d3f1bd",
          "67759cb8981c23069c02112aad1c3dbc5c241fdfa0ab6b1358bd279f96311aa2",
          "9240ffca69591dbe3602d230def12a320fdf28bf1bf93734fa84b1ebf69961c9")
TOWN_DOORS={"lab":((45,35),(45,36),38),"center":((38,21),(38,22),45)}
LAB_DOOR=((14,17),(14,16))
SONIA=((15,8),(15,9))
LAB_PROPS=((1,3),(2,3),(3,3),(22,6))
CENTER_DOOR=((14,16),(14,15))
DIRS=layer.MASK_STEPS

def sha(b):
    return sha256(b).hexdigest()

def blob(b):
    return sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()

def need(ok,error):
    if not ok:
        raise ValueError(error)

def registry():
    sources=gon.ROOT/"qa"/"mapid_lab"
    rows=json.loads((sources/"extended_registry.json").read_bytes())
    cand=json.loads((sources/"galar_lab_candidate.json").read_bytes())
    need(rows["schema"]=="blue-mapid-lab-extended-v1" and cand["owner"]=="galar","wrong registry scope")
    for key,mid in (("wedgehurst",TOWN),("sonia_lab",LAB)):
        k="galar:swsh:"+key
        matches=[(x,v) for x,v in rows["maps"].items() if v.get("id")==mid or x==k]
        candidates=[m for m in cand["maps"] if m["id"]==mid or m["key"]==k]
        need(len(matches)==len(candidates)==1 and matches[0][0]==k and
             matches[0][1]["owner"]=="galar" and matches[0][1]["id"]==mid and matches[0][1]["state"]=="reserved" and
             candidates[0]["key"]==k and candidates[0]["id"]==mid and candidates[0]["state"]=="reference_only",
             "laboratory or town ID is not its unique candidate reservation")
    names=[k for k,m in rows["maps"].items() if m["owner"]=="galar"]
    names += [m["key"]+" "+m["name"] for m in cand["maps"]]
    need(not any("wedgehurst" in s.lower() and ("center" in s.lower() or "centro" in s.lower()) for s in names),
         "reconcile the newly registered Center before reusing a no-ID survey")

def verified_interior(folder,pin):
    name,msha,psha,w,h=pin
    raw=(folder/f"{name}.json").read_bytes()
    png=(folder/f"{name}.png").read_bytes()
    need(sha(raw)==msha and sha(png)==psha,"approved interior source changed")
    m=json.loads(raw)
    need(m["clean_sha256"]==psha and m["source_atlas"]==ATLAS_REL and m["source_atlas_sha256"]==ATLAS_SHA and
         m["size_tiles"]==[w,h] and m["mapid_assigned"] is None and m["new_ids_allocated"] is False and
         m["active_warps"]==0 and m["version"]=="V1","unexpected installed or reassigned visual source")
    img=Image.open(io.BytesIO(png)).convert("RGBA")
    need(img.size==(w*32,h*32),"approval raster size")
    return m,img

def distances(start,cells):
    need(start in cells,"sealed standing cell")
    q=deque([start]);d={start:0}
    while q:
        x,y=q.popleft()
        for _,dx,dy,_ in DIRS:
            p=x+dx,y+dy
            if p in cells and p not in d:
                d[p]=d[(x,y)]+1
                q.append(p)
    return d

def survey(m,door,*,closed=(),props=()):
    w,h=m["size_tiles"]; cap,stand=door
    rows=m["visual_rows"]
    need(len(rows)==h and all(len(row)==w and set(row)<=set(".#FE") for row in rows),"invalid visual grid")
    cells={(x,y) for y,row in enumerate(rows) for x,v in enumerate(row) if v=="."}
    need(set(props)<=cells,"furniture mask does not target an approved rough-floor cell")
    cells.difference_update(props)
    openings={(x,y) for y,row in enumerate(rows) for x,v in enumerate(row) if v=="E"}
    need(openings=={(13,h-1),(14,h-1),(15,h-1)} and cap in openings and stand==(cap[0],cap[1]-1)
         and all(0<x<w-1 and 0<y<h-1 for x,y in cells),"unexpected threshold or another open exterior")
    d=distances(stand,cells)
    need(cells-set(d)==set(closed),"unexpected isolated interior walk lane")
    anchors=m["visual_anchor_positions"]
    need(tuple(anchors["entrada_wedgehurst"])==cap,"wrong approval entrance")
    need(all(tuple(p) in d for k,p in anchors.items() if k!="entrada_wedgehurst"),"approved interior landmark off route")
    flags=[[15]*w for _ in range(h)]
    for x,y in d:
        flags[y][x]=sum(b for b,dx,dy,_ in DIRS if (x+dx,y+dy) not in d)
    for y,row in enumerate(flags):
        for x,mask in enumerate(row):
            for b,dx,dy,opp in DIRS:
                xx,yy=x+dx,y+dy
                need(bool(mask&b)==bool(flags[yy][xx]&opp) if 0<=xx<w and 0<=yy<h else bool(mask&b),
                     "non-reciprocal or open interior border")
    return flags,d,{k:d[tuple(p)] for k,p in anchors.items() if k!="entrada_wedgehurst"}

def donor_interior(archive):
    need(not archive.is_symlink() and archive.is_file() and archive_pin.hash_file(archive)==archive_pin.FRLG_SHA,
         "wrong FRLG donor archive digest")
    prefix="Essentials FRLG/"
    want={prefix+ATLAS_REL,prefix+"Data/Tilesets.rxdata"}
    p=layer.prior
    if os.name=="nt":
        tar=Path(os.environ["WINDIR"])/"System32"/"tar.exe"
        found={}
        for name in want:
            r=subprocess.run([str(tar),"-xOf",str(archive),name],check=True,capture_output=True,timeout=120)
            need(not r.stderr and 0<len(r.stdout)<=8_000_000,"Windows donor RAR member invalid")
            found[name]=r.stdout
    else:
        reader=p.new();found={}
        need(p.flt(reader)==p.fmt(reader)==0 and p.opn(reader,os.fsencode(archive),65536)==0,"cannot open exact donor")
        e=p.PTR();buffer=ctypes.create_string_buffer(65536)
        try:
            while p.nxt(reader,ctypes.byref(e))==0 and len(found)<len(want):
                name=p.path(e).decode()
                if name not in want:
                    p.skip(reader);continue
                body=bytearray()
                while (n:=p.read(reader,buffer,len(buffer)))>0:
                    body.extend(buffer.raw[:n])
                    need(len(body)<=8_000_000,"oversize donor member")
                need(n==0 and name not in found,"duplicate or broken donor member")
                found[name]=bytes(body)
        finally:
            p.free(reader)
    need(set(found)==want,"incomplete donor output")
    png=found[prefix+ATLAS_REL]
    roles=gon.loads(found[prefix+"Data/Tilesets.rxdata"])
    role=roles[3]
    need(sha(png)==ATLAS_SHA and role.name=="RPG::Tileset" and role.attrs["@id"]==3 and
         role.attrs["@name"]==b"Inside" and role.attrs["@tileset_name"]==b"Interior general" and
         tuple(sha(role.attrs[x].data) for x in ROLE_KEYS)==ROLE_SHA,"wrong atlas or native donor role")
    return Image.open(io.BytesIO(png)).convert("RGBA"),role,[gon.table_values(role.attrs[k])[1] for k in ROLE_KEYS]

def floor_lab():
    size=(960,576)
    b=Image.new("RGBA",size,(91,104,104,255))
    d=ImageDraw.Draw(b)
    for y in range(3,17):
        for x in range(1,29):
            l,t=x*32,y*32
            c=(198,201,197) if (x+y)%2 else (224,229,221)
            d.rectangle((l,t,l+31,t+31),fill=c,outline=(173,182,181))
            a=l+8+(x*11+y*7)%15;bump=t+8+(x*7+y*13)%13
            d.point((a,bump),fill=(173,182,181))
    d.rectangle((34,15,927,101),fill=(182,200,197),outline=(233,234,205),width=5)
    for x in range(62,921,39):
        for y in (27,49,71):
            d.line((x,y,x,y+10),fill=(133,157,158),width=2)
    d.rectangle((5,22,19,539),fill=(182,200,197),outline=(133,157,158),width=2)
    d.rectangle((935,22,949,539),fill=(182,200,197),outline=(133,157,158),width=2)
    d.rectangle((0,544,959,558),fill=(91,104,104))
    d.rectangle((0,559,959,575),fill=(24,38,44))
    d.rectangle((32,544,928,548),fill=(233,234,205))
    return b

def furnish_lab(meta,atlas,ref):
    base=floor_lab()
    floors=Image.new("RGBA",base.size)
    props=Image.new("RGBA",base.size)
    d=ImageDraw.Draw(floors)
    f=ImageDraw.Draw(props)
    def window(a,b,c,h):
        f.rectangle((a,b,c,h),fill=(145,194,197),outline=(107,88,78),width=4)
        for x in range(a+17,c-3,16):
            f.line((x,b+5,x,h-5),fill=(237,241,216),width=2)
        f.line((a+4,(b+h)//2+10,c-4,(b+h)//2+10),fill=(237,241,216),width=2)
        f.line((a-3,h-1,c+3,h-1),fill=(181,150,117),width=4)
    for a in (84,196,320): window(a,24,a+85,95)
    window(36,78,118,135)
    for y in range(160,450,14):
        d.rectangle((64,y,319,min(y+13,449)),fill=(207,157,108),outline=(166,115,83),width=2)
        d.line((65,y+3,318,y+3),fill=(224,177,132),width=2)
        for x in range(75+(y%3)*27,319,48):
            d.line((x,y+3,x,y+13),fill=(166,115,83),width=2)
    for (x,y,r,b),bg,c in [((72,256,300,406),(189,173,136),(210,196,154)),
                          ((374,460,546,516),(128,164,158),(189,201,171)),
                          ((416,526,511,553),(148,114,101),(181,150,117))]:
        d.rectangle((x,y,r,b),fill=bg,outline=(129,122,101) if y<300 else (74,97,99),width=4)
        for yy in range(y+10,b-6,17):
            for xx in range(x+12,r-5,16):
                d.polygon(((xx-4,yy),(xx,yy-4),(xx+4,yy),(xx,yy+4)),fill=c)
    def cabinet(l,t,r,b,base,front,edge):
        f.polygon(((l,t+7),(l+9,t),(r,t),(r,t+7),(r-5,b),(l,b)),fill=edge)
        f.rectangle((l+4,t+9,r-9,b-2),fill=base,outline=front,width=2)
        f.line((l+4,t+10,r-9,t+10),fill=front,width=4)
        for x in range(l+28,r-10,25):
            f.line((x,t+12,x,b-3),fill=edge,width=2)
    cabinet(64,172,313,222,(180,136,97),(166,115,83),(84,68,62))
    for x in (522,615,708,801):
        f.polygon(((x,34),(x+10,25),(x+90,25),(x+90,139),(x+83,142),(x,142)),fill=(84,68,62))
        f.rectangle((x+4,34,x+82,136),fill=(112,83,73))
        for y in (43,55,67):
            f.line((x+5,y,x+80,y),fill=(166,115,83),width=3)
            for a in range(x+6,x+68,11):
                f.rectangle((a,y-5,a+5,y-1),fill=(189,173,136))
    f.ellipse((129,300,251,376),fill=(180,163,131),outline=(112,83,73),width=3)
    f.rectangle((142,350,151,382),fill=(112,83,73))
    f.rectangle((234,350,241,382),fill=(112,83,73))
    f.ellipse((128,291,251,367),fill=(199,182,146),outline=(129,122,101),width=3)
    f.rectangle((187,323,200,331),fill=(179,155,103))
    cabinet(612,224,888,291,(108,129,134),(133,157,158),(74,97,99))
    cabinet(608,344,724,415,(143,170,166),(182,200,197),(74,97,99))
    # Decor assembled from authentic pinned atlas crops. Use the reference to
    # disambiguate fractional anchors, never to sample a tile for the output.
    import numpy as np
    rgba=np.asarray(ref)
    witnesses={}
    for n,p in enumerate(meta["native_atlas_props"]):
        tile=atlas.crop(tuple(p["crop_rgba"]))
        a=np.asarray(tile)
        opaque=a[:,:,3]==255
        need(bool(opaque.any()),"approved crop has no donor pixels")
        x,y=(round(p["position_tiles"][0]*32),round(p["position_tiles"][1]*32))
        best=None
        for yy in range(y-3,y+4):
            for xx in range(x-3,x+4):
                view=rgba[yy:yy+tile.height,xx:xx+tile.width]
                if view.shape!=a.shape:continue
                agree=int(np.count_nonzero(np.all(view[opaque]==a[opaque],axis=1)))
                candidate=agree,-abs(xx-x)-abs(yy-y),xx,yy
                if best is None or candidate>best:best=candidate
        need(best is not None,"prop placement outside room")
        match,_,xx,yy=best
        need(match==int(np.count_nonzero(opaque)),"wrong donor crop or art placement")
        props.alpha_composite(tile,(xx,yy))
        witnesses[f"{n+1}:{p['sprite']}"]={"xy":[xx,yy],"exact_opaque_pixels":match,"opaque_pixels":int(opaque.sum())}
    return [base,floors,props],witnesses

def exact_town(art,archive):
    stem,bsha,psha,dims,_,_=approved.PINS[TOWN]
    raw=(art/f"{stem}.json").read_bytes();ref=(art/f"{stem}.png").read_bytes()
    need(blob(raw)==bsha and sha(ref)==psha,"town comparator/source geometry changed")
    d=json.loads(raw)
    need(tuple(d["dimensoes_grade"])==dims and d["sha256_imagem"]==psha,"wrong Wedgehurst V1 dimensions")
    src,_,_=layer.prior.palette_inputs(archive)
    images,mask=town.render(src)
    need(sha(layer.assemble(images).tobytes())=="b445a248f8e537d020ccc3b08ab690ff58d0c646fffea1a457d1862b9e8d4c46",
         "native-reviewed town recipe has changed")
    flags,route=town.topology(d["geometria"],mask)
    points=set(map(tuple,route))
    depth=distances((16,45),points)
    for _,(cap,stand,steps) in TOWN_DOORS.items():
        need(flags[cap[1]][cap[0]]==15 and depth.get(stand)==steps and flags[stand[1]][stand[0]]&8,
             "a candidate threshold is no longer solid or its approach changed")
    need((10,11) not in points and (7,8) not in points,"old fixture points no longer match negative assumption")
    return flags

def action_blueprint():
    # No binder named BlueGalarG02LabAccess exists in this branch. Pages are
    # fail-closed until the future trusted Wedgehurst controller is explicitly
    # connected and the actual Game.exe reverse transfer has been tested.
    specs=(("to_lab",TOWN,7241,TOWN_DOORS["lab"][0],TOWN_DOORS["lab"][1],8,(0,LAB,*LAB_DOOR[1],8,0)),
           ("from_lab",LAB,7242,LAB_DOOR[0],LAB_DOOR[1],2,(0,TOWN,*TOWN_DOORS["lab"][1],2,0)))
    events={};manifest={}
    for key,mid,i,cap,stand,facing,destination in specs:
        make=lambda code,indent,pars:gon.obj("RPG::EventCommand",code=code,indent=indent,parameters=pars)
        authorize=f"defined?(BlueGalarG02LabAccess) && BlueGalarG02LabAccess.depart!(self, :{key})".encode()
        complete=f"BlueGalarG02LabAccess.arrived!(self, :{key})".encode()
        commands=[make(111,0,[12,authorize]),make(201,1,list(destination)),make(355,1,[complete]),
                  make(0,1,[]),make(412,0,[]),make(0,0,[])]
        condition=gon.obj("RPG::Event::Page::Condition",switch1_valid=False,switch2_valid=False,
              variable_valid=False,self_switch_valid=False,switch1_id=1,switch2_id=1,variable_id=1,
              variable_value=0,self_switch_ch=b"A")
        graphic=gon.obj("RPG::Event::Page::Graphic",tile_id=0,character_name=b"",character_hue=0,
                       direction=2,pattern=0,opacity=255,blend_type=0)
        dummy=gon.obj("RPG::MoveCommand",code=0,parameters=[])
        route=gon.obj("RPG::MoveRoute",repeat=True,skippable=False,list=[dummy])
        p=gon.obj("RPG::Event::Page",trigger=0,condition=condition,graphic=graphic,move_type=0,move_speed=3,
                  move_frequency=3,move_route=route,walk_anime=True,step_anime=False,direction_fix=False,
                  through=False,always_on_top=False,list=commands)
        ev=gon.obj("RPG::Event",id=i,name=f"GALAR_G01I_{key.upper()}".encode(),x=cap[0],y=cap[1],pages=[p])
        events[mid]={i:ev}
        manifest[key]={"source":mid,"candidate_event_id":i,"cap":cap,"standing":stand,
                       "action_facing":facing,"native_transfer_parameters":destination,"name":ev.attrs["@name"].decode()}
    frozen=gon.serialize(events,extra_classes=("RPG::Event","RPG::Event::Page","RPG::Event::Page::Condition",
        "RPG::Event::Page::Graphic","RPG::EventCommand","RPG::MoveCommand","RPG::MoveRoute"))
    need(gon.loads(frozen)==events and list(events)==[TOWN,LAB],"blueprint map/event roundtrip failed")
    for key,row in manifest.items():
        p=events[row["source"]][row["candidate_event_id"]].attrs["@pages"][0]
        a=manifest["from_lab" if key=="to_lab" else "to_lab"]
        need(p.attrs["@trigger"]==0 and p.attrs["@through"] is False and
             list(row["native_transfer_parameters"][2:4])==list(a["standing"]) and
             row["native_transfer_parameters"][1]==a["source"],"wrong reciprocal Action landing")
    return frozen,manifest

def stage(outside,inside,archive,out):
    registry()
    lm,ref=verified_interior(inside,LAB_PIN)
    cm,_=verified_interior(inside,CENTER_PIN)
    flags,d,anchors=survey(lm,LAB_DOOR,props=LAB_PROPS)
    center_closed=((9,3),(9,4),(9,5)) # decorative/isolated behind the Center counter
    cflags,cd,ca=survey(cm,CENTER_DOOR,closed=center_closed)
    need(SONIA[0] in d and d[SONIA[1]]==8,"new Sonia stand blocked or moved")
    need(cflags[16][14]==15 and d[LAB_DOOR[1]]==0,"compiled door stands drifted")
    exact_town(outside,archive)
    blueprint,actions=action_blueprint()
    atlas,template,tab=donor_interior(archive)
    layers,witnesses=furnish_lab(lm,atlas,ref)
    need(len(witnesses)==16 and sum(v["exact_opaque_pixels"] for v in witnesses.values())==28408 and
         len(d)==300 and all(layers[2].getpixel((32*x+16,32*y+16))[3]==0 for x,y in d) and
         all(layers[2].getpixel((32*x+16,32*y+16))[3]==255 for x,y in LAB_PROPS),
         "verified props changed or occlude a dry walking center")
    raw,role,palette=layer.materialize(layers,flags,set(),template,tab,1,NAME)
    m=gon.loads(raw)
    need(m.attrs["@events"]=={} and m.attrs["@encounter_list"]==[] and
         gon.table_values(m.attrs["@data"])[0]==(3,30,18,3),"detached map dimensions or events appeared")
    pas=gon.table_values(role.attrs["@passages"])[1]
    tags=gon.table_values(role.attrs["@terrain_tags"])[1]
    _,data=gon.table_values(m.attrs["@data"])
    need(all(tags[t]==0 for t in data if t) and all(data[:30*18]),"unexpected terrain/base tiles")
    need(all((pas[t]&15)==flags[(i//30)%18][i%30] for i,t in enumerate(data) if t),"collision tables drifted")
    need(not out.exists() and out.parent.is_dir() and not out.resolve().is_relative_to(gon.ROOT),"need empty runner-owned scratch")
    (out/"Data").mkdir(parents=True)
    gfx=out/"Graphics"/"Tilesets"
    gfx.mkdir(parents=True)
    (out/"Data"/"Map7024.rxdata").write_bytes(raw)
    (out/"unmounted-action-blueprint.rxdata").write_bytes(blueprint)
    roles=gon.serialize([None,role])
    (out/"Data"/"Tilesets.rxdata").write_bytes(roles)
    png=visual.png(palette)
    (gfx/f"{NAME}.png").write_bytes(png)
    (out/"fixture-input.json").write_text(json.dumps({"lab_masks":flags,"lab_dry":sorted(d),
        "center_visual_masks_not_allocated":cflags,"center_dry_visual":sorted(cd)}),encoding="utf8")
    report={"schema":"galar-g02-wedgehurst-lab-v1-detached-wire","map_id":LAB,"dimensions":[30,18],
       "lab_registry":"galar:swsh:sonia_lab","art_archive":ART_COMMIT,"town_archive":TOWN_COMMIT,
       "lab_art_sha256":LAB_PIN[2],"center_art_sha256":CENTER_PIN[2],"authenticated_atlas":ATLAS_SHA,
       "source_props":witnesses,"lab_furniture_centers_kept_closed":LAB_PROPS,"lab_dry_cells":len(d),"lab_anchor_steps":anchors,"sonia_candidate":{"xy":SONIA[0],"standing":SONIA[1],"direction":8},
       "town_door_candidates":TOWN_DOORS,"center_map_id":None,"center_local_cap_and_standing":CENTER_DOOR,
       "center_visual_anchor_steps":ca,"center_isolated_cells_kept_closed":center_closed,"unmounted_actions":actions,"action_blueprint_sha256":sha(blueprint),"lab_map_sha256":sha(raw),"lab_role_sha256":sha(roles),"lab_atlas_sha256":sha(png),
       "render_sha256":sha(layer.assemble(layers).tobytes()),"mount":False,"native_game":False,
       "story":False,"center_allocated":False,"events":0,"warps":0,"installer":False}
    (out/"receipt.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print("MAPID_GALAR_G02_WEDGEHURST_LAB_V1_STAGE_OK map=7024 geometry=30x18 center_unassigned=true events=0 installer=false")

if __name__=="__main__":
    if len(sys.argv)!=5:
        raise SystemExit("usage: galar_g02_wedgehurst_lab_stage.py EXTERIOR_REF INTERIOR_REF ORIGINAL_RAR NEW_QA_SCRATCH")
    stage(*map(Path,sys.argv[1:]))
