"""Merge the signed first Motostoke visit into a detached Galar world."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

from galar_g02_south_delta import audit_stock,load_checked
from galar_g02_sonia_native_pages import RULES,mount_only_pages
import galar_g02_sonia_native_pages as pages
import galar_g02_r03_hop_page as hop
from galar_g02_six_map_bundle import check_cell
from collections import deque
import galar_postwick_pilot as native

ROOT=Path(__file__).resolve().parents[2]
CITY="Data/Map7002.rxdata"
INDEX="Data/MapInfos.rxdata"
TILES="Data/Tilesets.rxdata"
RESIDENCE={"lobby":7101,"budew":7102,"arena":7103}
FOCUSED={7002,7023,7038,7039,7042,7099,*RESIDENCE.values()}
CITY_ACTIONS={7345,7346,7347,7348,7350,7352}
ROOM_ACTIONS={"lobby":[7340,7349,7351],"budew":[7332,7333,7334,7335,7336,7337,7353],
              "arena":[7341,7342,7343]}
TARGETS={(7002,7345):[0,7002,55,16,8,0],(7002,7346):[0,7002,55,22,2,0],
         (7101,7340):[0,7103,19,27,8,0],(7103,7341):[0,7101,12,3,2,0]}
def sha(b):return sha256(b).hexdigest()
def enc(x):return (json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)

def authored_hop(raw,role):
    m=native.loads(raw).attrs
    w,h=m["@width"],m["@height"]
    _,planes=native.table_values(m["@data"])
    _,passages=native.table_values(role.attrs["@passages"])
    blocked={tuple([e.attrs["@x"],e.attrs["@y"]]) for e in m["@events"].values()}
    flags={}
    for y in range(h):
        for x in range(w):
            pos=y*w+x
            bits={passages[planes[i*w*h+pos]]&15 for i in range(3) if planes[i*w*h+pos]}
            ck(len(bits)==1,"city ground/overlay mismatch")
            flags[x,y]=next(iter(bits))
    dirs=((2,0,1,1,8),(4,-1,0,2,4),(6,1,0,4,2),(8,0,-1,8,1))
    def wander(start,excluded):
        seen={start:0};q=deque([start])
        while q:
            x,y=q.popleft()
            for _,dx,dy,to,back in dirs:
                n=x+dx,y+dy
                if n in seen or n in excluded or flags[x,y]&to or flags.get(n,15)&back:continue
                seen[n]=seen[x,y]+1;q.append(n)
        return seen
    anchors={(55,16),(1,13)}
    options=[]
    for x in range(2,9):
        for y in range(11,17):
            xy=x,y
            if xy in blocked or flags.get(xy,15)==15:continue
            reached=wander((1,13),blocked|{xy})
            if not anchors<=reached.keys():continue
            for face,dx,dy,_to,_back in dirs:
                stand=x-dx,y-dy
                if 1<=stand[0]<=8 and 11<=stand[1]<=16 and stand!=(1,13) and stand in reached:
                    options.append((reached[stand],xy,stand,face))
    ck(options,"No safe post-ceremony Hop contact on west Motostoke")
    _,xy,stand,face=min(options)
    c=dict(actor=xy,stand=stand,face=face,sprite="trainer_BLUE_GALAR_HOP_QA")
    i,event=hop.page(pages=pages,check=ck,probe=check_cell,
       actor_probe=lambda _m,_r,a,s,d:(a,s,d)==(xy,stand,face),city=raw,role=role,certified_city=sha(raw),contact=c)
    return mount_only_pages(raw,{i:event}),dict(id=i,map=7002,xy=xy,stand=stand,face=face,
        sprite=c["sprite"],name="GALAR_CEREMONY_R03_HOP")

def stage(world,visit,finished,catalog,stock,out):
    home=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and all(p.resolve().parent==home and not p.is_symlink()
       for p in (world,visit,finished,catalog,out)) and not out.exists(),"must use a new runner scratch tree")
    start=(world/"receipt.json").read_bytes()
    w=json.loads(start)
    v=json.loads((visit/"receipt.json").read_bytes())
    f=(finished/"receipt.json").read_bytes()
    plan=json.loads(f)
    c=(catalog/"receipt.json").read_bytes()
    cat=json.loads(c)
    ck(w["candidate_maps"]==15 and w["rekeyed_south"] is True and
       not any(w[k] for k in ("native","installer","mounted","south_source_armed")) and
       plan["allocated_roles"]==0 and not any(plan[k] for k in ("native","mounted","installer")) and
       [cat[k] for k in ("stock_preserved","route2_preserved","native","mounted","installer","partner_active")]
       ==[True,True,False,False,False,False],"only unmounted matching source snapshots")
    pins=w["files"]
    def read(path):return load_checked(world,path,pins[path])
    original=read(CITY)
    proposal=load_checked(finished,"city.candidate.rxdata",plan["cohort"]["city"]["candidate"])
    old=native.loads(original);new=native.loads(proposal)
    ck(old.name==new.name=="RPG::Map" and
       {k:v for k,v in old.attrs.items() if k not in ("@events","@tileset_id")}==
       {k:v for k,v in new.attrs.items() if k not in ("@events","@tileset_id")} and
       sorted(old.attrs["@events"])==[7336] and new.attrs["@events"][7336]==old.attrs["@events"][7336],
       "compiled city lost its way back to the Wild Area")
    added_city={k:x for k,x in new.attrs["@events"].items() if k!=7336}
    ck(set(added_city)==CITY_ACTIONS,"wrong city story pack")
    changed={CITY:mount_only_pages(original,added_city)}
    idx=native.loads(read(INDEX));tiles=native.loads(read(TILES))
    slot=old.attrs["@tileset_id"]
    ck(tiles[slot] is not None and tiles[slot].attrs["@id"]==slot,"wrong compiled Motostoke role")
    changed[CITY],hop_contact=authored_hop(changed[CITY],tiles[slot])
    ck(any(name.endswith('/trainer_BLUE_GALAR_HOP_QA.png') for name in pins),'missing signed Hop field sprite')
    old_meta=set(idx)
    blockers=set(RESIDENCE.values())
    registry=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    ck(not blockers&(old_meta|{r["id"] for r in registry.values()}),"provisional interior role already owned")
    st=json.loads(read("Runtime/rail-stock-audit.json"))
    stock_proof=audit_stock(stock,st,watch=blockers)
    ck(stock_proof["southern_ids_absent_in_stock"]==sorted(blockers),"new interiors not verified against stock")
    graph=native.loads(read("Data/map_connections.dat"))
    ck(all(not blockers&{e[0],e[3]} for e in graph),"provisional interior has unguarded continuous link")
    roles=v["lobby"]
    ck(roles["id"] is None,"independent room allocated too early")
    added={"Graphics/Trainers/BLUE_GALAR_MOTOSTOKE_R03_HOP.png":read("Graphics/Trainers/BLUE_GALAR_HOP_QA.png")}
    descriptors={}
    from galar_g02_motostoke_room_layers import PINS as ROOM_FIRST_ART
    for name,mid in RESIDENCE.items():
        row=plan["cohort"][name]
        body=load_checked(finished,name+".candidate.rxdata",row["candidate"])
        obj=native.loads(body)
        ck(obj.name=="RPG::Map" and sorted(obj.attrs["@events"])==ROOM_ACTIONS[name],
           "reviewed room has unrelated pages")
        proof=v["room_assets"][name]
        raw=load_checked(visit/"rooms",name+"-role.rxdata",proof["role_sha256"])
        role=native.loads(raw)[1]
        filename=role.attrs["@tileset_name"].decode()
        ck(tuple([obj.attrs["@width"],obj.attrs["@height"]])==ROOM_FIRST_ART[name]["size"] and filename=="QA_Galar_Motostoke_"+name and
           role.attrs["@id"]==obj.attrs["@tileset_id"]==1 and
           not any(x and x.attrs["@tileset_name"]==filename.encode() for x in tiles),"role identity or art differs")
        role_id=len(tiles)
        role.attrs["@id"]=obj.attrs["@tileset_id"]=role_id
        tiles.append(role)
        idx[mid]=native.obj("RPG::MapInfo",name=("Galar QA Motostoke "+name).encode(),parent_id=7002,
              order=max(x.attrs["@order"] for x in idx.values())+1,expanded=False,scroll_x=0,scroll_y=0)
        path=f"Data/Map{mid}.rxdata"
        art=f"Graphics/Tilesets/{filename}.png"
        added[path]=native.serialize(obj,extra_classes=RULES)
        added[art]=load_checked(visit/"rooms",name+"-atlas.png",proof["atlas_sha256"])
        descriptors[name]={"qa_id":mid,"tileset":role_id,"map_sha256":sha(added[path]),"atlas_sha256":sha(added[art])}
    ck(set(idx)-old_meta==blockers,"stock map index altered")
    changed[INDEX]=native.serialize(idx);changed[TILES]=native.serialize(tiles)
    all_bytes={**changed,**added}
    expected=dict(TARGETS)
    for h in plan["city_entry_seats"].values():
        expected[(h["map"],h["id"])]=[0,*h["target"],0]
    seen=set();maps=0
    for path in sorted(set(pins)|set(added)):
        part=path[8:-7]
        if not(path.startswith("Data/Map") and path.endswith(".rxdata") and part.isdigit()):continue
        mid=int(part);maps+=1
        raw=all_bytes.get(path) or read(path)
        for eid,event in native.loads(raw).attrs["@events"].items():
            for page in event.attrs["@pages"]:
                seq=page.attrs["@list"]
                for cmd in seq:
                    if cmd.attrs["@code"]!=201:continue
                    params=cmd.attrs["@parameters"]
                    key=(mid,eid)
                    if key not in expected and (params[0]!=0 or params[1] not in blockers):continue
                    ck(key not in seen and expected.get(key)==params and cmd.attrs["@indent"]==1 and
                        [x.attrs["@code"] for x in seq]==[111,201,0,412,0],"unexpected fixed transfer into a story room")
                    seen.add(key)
    ck(maps==18 and seen==set(expected),"prior main world or new story edges are missing")
    for name,extra in (("trainer_types.dat",4),("trainers.dat",10),("items.dat",1)):
        desc=cat["files"][name]
        ck(desc["introduced"]==extra,"unexpected Motostoke catalog")
        blob=load_checked(catalog,name,desc["sha256"])
        changed["Data/"+name]=blob
    out.mkdir()
    for path,payload in {**changed,**added}.items():
        dest=out/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(payload)
    (out/"receipt.json").write_bytes(enc(dict(base_world=sha(start),motostoke_doors=sha(f),typed_motostoke_catalog=sha(c),
      r03_hop=hop_contact,qa_room_roles=descriptors,added_maps=3,map_count=18,confirmed_motostoke_transfers=len(seen),stock_proof=stock_proof,
      changed={k:dict(before=pins[k],after=sha(v)) for k,v in changed.items()},added={k:sha(v) for k,v in added.items()},
      native=False,installer=False,mounted=False,armed=False,provisional_motostoke_room_ids=True,
      route3_closed=True,outskirts_closed=True,requires_exact_boot_rekey=True)))
    print("MAPID_GALAR_G02_MOTOSTOKE_WORLD_DELTA_STAGED maps=18 new_rooms=3 verified_actions=8 native=false armed=false")

if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
