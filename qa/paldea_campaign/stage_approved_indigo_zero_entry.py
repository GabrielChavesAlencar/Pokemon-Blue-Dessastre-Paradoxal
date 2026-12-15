"""Stage only the signed Zero Lab <-> Indigo E06 approach. Unproven deeper seams stay sealed."""
import argparse
from collections import deque
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import struct
from zipfile import ZipFile
from PIL import Image

from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES, event_page, ruby
from mount_approved_cabo_poco_path import ROOT, loads, serialize
from paldea_cabo_poco import RubyData
from stage_approved_opening_art import require

LAB="Data/Map8056.rxdata"
DEPTHS="Data/Map8057.rxdata"
BASE_SHA="7b94ae7c20dada4d3a0b303a480b24ba5a8c0f98c2662903770bcf1b5f00fa5e"
DEPTHS_SHA="358759ab4c997ec3dfcf5f86f38be0a36806bc873510a8028ad992f35547568e"
ART="cavernas/e06-arquivo-e-passagem-glimmora/mapa.png"
E05="cavernas/e05-profundezas-area-zero-base/mapa.png"
ART_SHA="8361d84cecb31a8c078f59d41e6bbb7e6421b95fcc72810cfdc8de1f6147da7d"
BASE_EVENT=b"Paldea: Zero Lab elevator [QA]"
RETURN_ACTOR=b"Paldea: retorno da entrada de Indigo [QA]"
ARCH=(10,31)
APRON=(10,30)
ANCHOR=(11,22)
CROP=(9,17,22,30)
READ_LIMIT=8_000_000

def digest(b): return sha256(b).hexdigest()

def pinned_zip(path,sha):
    size=path.stat().st_size
    require(0<size<=READ_LIMIT,"Unexpected sealed-archive size")
    b=path.read_bytes()
    require(digest(b)==sha,"Exact archive SHA required")
    return ZipFile(BytesIO(b))

def member(z,name):
    matches=[i for i in z.infolist() if i.filename==name or i.filename.endswith("/"+name)]
    require(len(matches)==1 and matches[0].file_size<=READ_LIMIT,"Unexpected member "+name)
    return z.read(matches[0])

def command(code,indent,args):
    return ruby("RPG::EventCommand",code=code,indent=indent,parameters=args)

def xy(event):
    return (event.attrs["@x"],event.attrs["@y"])

def route(cells,start,end):
    queue=deque([start]);prev={start:None}
    while queue:
        cur=queue.popleft()
        if cur==end:
            path=[cur]
            while prev[path[-1]] is not None: path.append(prev[path[-1]])
            return list(reversed(path))
        x,y=cur
        for nxt in ((x,y-1),(x+1,y),(x,y+1),(x-1,y)):
            if nxt in cells and nxt not in prev:
                prev[nxt]=cur
                queue.append(nxt)
    return None

def floor_candidates(art):
    # Only on the visible, local level apron south of the archive papers.
    # Dark bay, crystal feet and the original elevator outline are not passable.
    def ok(p):
        r,g,b=p
        return 64<=r<=151 and 14<=g-r<=44 and 38<=b-r<=70 and 116<=b<=193
    x0,x1,y0,y1=CROP
    return {(x,y) for y in range(y0,y1+1) for x in range(x0,x1+1)
            if all(ok(art.getpixel((32*x+a,32*y+b))) for a,b in
                   ((8,8),(16,8),(24,8),(8,16),(16,16),(24,16),(8,24),(16,24),(24,24)))}

def native_owner(key,mid):
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    require([k for k,v in owners.items() if v["id"]==mid]==["paldea:sv:"+key] and
            owners["paldea:sv:"+key]["owner"]=="paldea","Unexpected owner")

def summarize_geometry(floor,native,shape):
    w,h=shape
    require(len(floor)==w*h*3 and not native.attrs["@encounter_list"],"Unexpected collision geometry")
    return {(i%w,i//w) for i,t in enumerate(floor[:w*h]) if t==385}

def run(base,overlay,archive,out):
    require(not out.exists(),"Expected a clean staging output")
    native_owner("zero_lab",8056)
    native_owner("area_zero_underdepths",8057)
    with pinned_zip(base,BASE_SHA) as stock:
        lab_body=member(stock,LAB)
        receipt=json.loads(member(stock,"area-zero-return-receipt.json"))
    with pinned_zip(overlay,DEPTHS_SHA) as old:
        deep_body=member(old,DEPTHS)
        donor_doc=json.loads(member(old,"manifest.json"))
        info=member(old,"Data/Tilesets.rxdata")
    require(digest(lab_body)==receipt["files"][LAB] and receipt["qa_only"] and
            receipt["preserves_starfall"],"Expected exact post-epilogue Zero Lab preimage")
    require(digest(deep_body)==donor_doc["files"][DEPTHS] and digest(info)==donor_doc["files"]["Data/Tilesets.rxdata"],
            "Expected exact signed Underdepths preimage")
    lab,lab_shape,lab_data=read_cells(lab_body)
    dep,shape,dep_data=read_cells(deep_body)
    lab_floor=summarize_geometry(lab_data,lab,lab_shape)
    dep_floor=summarize_geometry(dep_data,dep,shape)
    original_lab=read_cells(lab_body)[0]
    require(not dep.attrs["@events"],"Expected the sealed archive sectors")
    table=loads(info)
    require(table[dep.attrs["@tileset_id"]].attrs["@name"]==b"PaldeaApprovedGeometry8057",
            "Wrong dedicated map collision tileset")
    record=json.loads((archive/"index.json").read_text(encoding="utf8"))["maps"]
    e05=[r for r in record if any(f["file"]==E05 for f in r["files"])]
    artrec=[(r,f) for r in record for f in r["files"] if f["file"]==ART]
    require(len(e05)==1 and "não é a extensão Indigo Disk" in " ".join(e05[0]["notes"]),
            "Do not substitute the base cave for the Indigo entrance")
    require(len(artrec)==1 and artrec[0][0]["index"]=="E06" and artrec[0][1]["sha256"]==ART_SHA,
            "Not the approved first Indigo artwork")
    art_raw=(archive/ART).read_bytes()
    require(digest(art_raw)==ART_SHA,"Unexpected entrance art bytes")
    art=Image.open(BytesIO(art_raw)).convert("RGB")
    e06,=[row for row in donor_doc["scenarios"] if row[0]=="e06"]
    require(e06[1]==8057 and e06[5]==ANCHOR[1],"Terrain artifact did not walk the first DLC sector")
    offset=e06[4]-ANCHOR[0]
    require(offset==e05[0]["files"][0]["tiles"][0]+6,"Archive sector placed under a different owner")
    to_global=lambda p: (p[0]+offset,p[1])
    # Validate the published archive reachability from actual floor, not from a map label.
    candidates=floor_candidates(art)
    old_local={(x-offset,y) for x,y in dep_floor if offset<=x<offset+art.width//32}
    print("E06 exact ingress probe",offset,"existing",sorted(old_local),
          "new candidates",sorted(candidates),flush=True)
    path=route(candidates|old_local,APRON,ANCHOR)
    require(APRON in candidates|old_local and path is not None and ARCH not in candidates|old_local,
            "No continuous original E06 dry apron to the signed archive; leave sealed")
    require(len(path)<=16 and all(p in candidates|old_local for p in path),
            "Unexpected E06 transition length")
    permitted={to_global(p) for p in path if p not in old_local}
    require(all(p[0]>=offset and p[0]<offset+art.width//32 for p in permitted),
            "Collision change outside this original Indigo sheet")
    w,h=shape
    for x,y in permitted:
        require(dep_data[y*w+x]==384,"Unrelated original tile changed")
        dep_data[y*w+x]=385
    dep.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,3*w*h)+struct.pack(f"<{3*w*h}H",*dep_data))

    eid,event=[(k,e) for k,e in lab.attrs["@events"].items() if e.attrs["@name"]==BASE_EVENT][0]
    require(sum(e.attrs["@name"]==BASE_EVENT for e in lab.attrs["@events"].values())==1 and xy(event) in lab_floor,
            "Expected exact original Zero Lab elevator scene")
    pages=event.attrs["@pages"]
    old_pg=pages[0]
    old_commands=list(old_pg.attrs["@list"])
    require(len(pages)==1 and old_pg.attrs["@trigger"]==1 and len(old_commands)==4 and
            old_commands[0].attrs["@code"]==111 and
            b"PaldeaAreaZeroFinaleScene.elevator?(:elevator" in old_commands[0].attrs["@parameters"][1] and
            old_commands[1].attrs["@code"]==201 and old_commands[1].attrs["@parameters"][:2]==[0,8056],
            "Base elevator is not the authorized signed preimage")
    back_old,=[e for e in lab.attrs["@events"].values() if e.attrs["@name"]==b"Paldea: Zero Lab leave_chamber [QA]"]
    return_code=back_old.attrs["@pages"][0].attrs["@list"][1]
    require(return_code.attrs["@code"]==201 and return_code.attrs["@parameters"][:2]==[0,8056],
            "No authentic reciprocal lobby destination")
    back=tuple(return_code.attrs["@parameters"][2:4])
    require(back in lab_floor and back!=xy(event) and route(lab_floor,back,xy(event)) is not None,
            "Reverse landing would strand the player or replay a transfer")
    to=to_global(APRON)
    prefix=[command(111,0,[12,b"PaldeaIndigoDepthsEntry.elevator?(@event_id,get_character(0))"]),
            command(201,1,[0,8057,*to,8,0]),command(115,1,[]),command(412,0,[])]
    old_pg.attrs["@list"]=prefix+old_commands

    rid=1
    plate=event_page(script="PaldeaIndigoDepthsEntry.back?(@event_id,get_character(0))")
    require(plate.attrs["@trigger"]==0,"Return needs deliberate interaction")
    plate.attrs["@list"]=[command(111,0,[12,b"PaldeaIndigoDepthsEntry.back?(@event_id,get_character(0))"]),
                          command(201,1,[0,8056,*back,2,0]),command(412,0,[]),command(0,0,[])]
    dep.attrs["@events"][rid]=ruby("RPG::Event",id=rid,name=RETURN_ACTOR,x=to_global(ARCH)[0],y=ARCH[1],pages=[plate])
    lab_out=serialize(lab,EVENT_CLASSES)
    dep_out=serialize(dep,EVENT_CLASSES)
    la,lsh,layers=read_cells(lab_out)
    de,dsh,tiles=read_cells(dep_out)
    require(lsh==lab_shape and layers==lab_data and dsh==shape and tiles==dep_data,
            "Native collision planes did not round-trip")
    for k,e in original_lab.attrs["@events"].items():
        if k!=eid:
            require(la.attrs["@events"][k]==e,"Unrelated base finale scene changed")
    require(la.attrs["@events"][eid].attrs["@pages"][0].attrs["@list"][-len(old_commands):]==old_commands,
            "Original lab elevator fallthrough lost")
    require(set(la.attrs["@events"])==set(original_lab.attrs["@events"]) and set(de.attrs["@events"])=={rid},
            "Unplanned event change")
    module=(Path(__file__).with_name("paldea_indigo_depths_entry.rb")).read_text(encoding="utf8")
    template={"elevator":[8056,list(xy(event)),BASE_EVENT.decode()],"return_to_lab":[8057,list(to),RETURN_ACTOR.decode()]}
    bindings="{"+",".join(f"{k}: {json.dumps(v)}" for k,v in template.items())+"}"
    module+="\nPaldeaIndigoUnderdepths.install_bindings!("+bindings+")\n"
    outputs={LAB:lab_out,DEPTHS:dep_out,"paldea-indigo-entry-runtime.rb":module.encode()}
    for rel,payload in outputs.items():
        file=out/rel
        file.parent.mkdir(parents=True,exist_ok=True)
        file.write_bytes(payload)
    report={"qa_only":True,"engine_launched":False,"laboratory_origin":xy(event),
            "laboratory_return":back,"underdepths_apron":to,"underdepths_interaction":to_global(ARCH),
            "approach_path":[to_global(p) for p in path],"collision_cells_added":sorted(permitted),"preserved_base_elevator":True,
            "unchanged_other_lab_events":len(original_lab.attrs["@events"])-1,
            "chapter_receipts_require_applicable_story":True,"blocked_after_archive":True,
            "excluded_e05_base_cave":True,"original_art_sha256":ART_SHA,
            "map_preimages":{LAB:digest(lab_body),DEPTHS:digest(deep_body)},
            "files":{k:digest(v) for k,v in outputs.items()}}
    (out/"indigo-zero-entry-receipt.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print("PALDEA_INDIGO_ZERO_SIGNED_ENTRY_OK",len(path),len(permitted),xy(event),to,back)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","overlay","archive","out"): p.add_argument(n,type=Path)
    a=p.parse_args()
    run(a.base,a.overlay,a.archive,a.out)
