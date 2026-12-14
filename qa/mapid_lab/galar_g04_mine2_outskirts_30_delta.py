"""Produce detached Galar Mine 2/Outskirts corridor over the exact 28-map world."""
from hashlib import sha256
import json,os,sys
from pathlib import Path
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
from galar_g02_south_delta import load_checked,audit_stock
from galar_g02_six_map_bundle import check_cell

PAIR={
 "hulbury_to_mine":("hulbury",7004,7680,(55,45),(54,45),6,"mine_to_hulbury"),
 "mine_to_hulbury":("mine",7027,7681,(12,0),(12,1),8,"hulbury_to_mine"),
 "mine_to_outskirts":("mine",7027,7682,(29,47),(29,46),2,"outskirts_to_mine"),
 "outskirts_to_mine":("outskirts",7028,7683,(58,10),(58,11),8,"mine_to_outskirts"),
 "outskirts_to_motostoke":("outskirts",7028,7684,(0,15),(1,15),4,"motostoke_to_outskirts"),
 "motostoke_to_outskirts":("motostoke",7002,7685,(71,13),(70,13),6,"outskirts_to_motostoke")
}
ADDED={7027,7028}
OPP={2:8,8:2,4:6,6:4}
INDEX="Data/MapInfos.rxdata";TILES="Data/Tilesets.rxdata"
def sha(b):return sha256(b).hexdigest()
def enc(x):return(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(world,stock,mine,actions,outskirts,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(p.resolve().parent==tmp and not p.is_symlink()
        for p in (world,mine,actions,outskirts,out)),"isolated candidate folder only")
    wb=(world/"receipt.json").read_bytes();w=json.loads(wb)
    mb=(mine/"receipt.json").read_bytes();m=json.loads(mb)
    ab=(actions/"receipt.json").read_bytes();a=json.loads(ab)
    ob=(outskirts/"receipt.json").read_bytes();o=json.loads(ob)
    ck(w["candidate_maps"]==28 and w["rekeyed_hulbury_interiors"] and w["typed_first_three_and_lunch"] and
       not w["expanded_boot_permitted"] and all(not r["native"] and not r["installer"] for r in (w,m,a,o)) and
       a["board_proof"]==sha(mb) and not a["missions_mounted"] and o["map"]==7028 and o["bridge_required"] and
       not o["encounters_active"] and o["active_warps"]==0 and not m["normal_encounters"],"stale or already activated corridor")
    ck(o["west"]==[[0,15],[1,15],4,7002] and o["east"]==[[58,10],[58,11],8,7027],"Outskirts contact anchors drifted")
    for key,mid in (("galar_mine_2",7027),("motostoke_outskirts",7028)):
        reg=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]["galar:swsh:"+key]
        ck((reg["id"],reg["owner"],reg["state"])==(mid,"galar","reserved"),"extended MapID authority changed")
    def read_world(rel):return load_checked(world,rel,w["files"][rel])
    ice=native.loads(read_world(INDEX));tiles=native.loads(read_world(TILES))
    ck(not ADDED&set(ice) and not ADDED&{x for v in native.loads(read_world("Data/map_connections.dat")) for x in (v[0],v[3])} and
       not any(f"Data/Map{n}.rxdata" in w["files"] for n in ADDED),"new role already has another mount")
    proof=audit_stock(stock,json.loads(read_world("Runtime/rail-stock-audit.json")),watch=ADDED)
    ck(proof["southern_ids_absent_in_stock"]==sorted(ADDED),"the original engine has occupied MapID")
    by_id={"hulbury":7004,"mine":7027,"outskirts":7028,"motostoke":7002}
    bodies={"hulbury":read_world("Data/Map7004.rxdata"),"motostoke":read_world("Data/Map7002.rxdata")}
    mp=m["roles"]["mine2"];act=a["roles"]["mine2"]
    ck(act["after"]!=act["before"]==mp["candidate"] and act["role"]==mp["role_sha256"] and mp["reserved_map_id"]==7027,
       "Mine 2 scene is not based on the signed board")
    bodies["mine"]=load_checked(actions,"mine2.candidate.rxdata",act["after"])
    bodies["outskirts"]=load_checked(outskirts,"Map7028.rxdata",o["map_sha256"])
    roles={k:tiles[native.loads(bodies[k]).attrs["@tileset_id"]] for k in ("motostoke","hulbury")}
    roles["mine"]=native.loads(load_checked(mine,"mine2-role.rxdata",mp["role_sha256"]))[1]
    roles["outskirts"]=native.loads(load_checked(outskirts,"outskirts-role.rxdata",o["role_sha256"]))[1]
    # Preserve the native-formatted mine cast and all previously approved city events.
    pre={k:native.loads(b) for k,b in bodies.items()}
    ck(set(pre["mine"].attrs["@events"])==set(range(7370,7376)) and not pre["outskirts"].attrs["@events"] and
       all(not pre[k].attrs["@encounter_list"] for k in ("mine","outskirts")) and
       {7520,7521,7522,7660,7662}==set(pre["hulbury"].attrs["@events"]) and
       7360 in pre["motostoke"].attrs["@events"],"lost existing event or authorized an encounter")
    edits={k:{} for k in bodies};seats={}
    for key,(role,mid,eid,cap,stand,face,back) in PAIR.items():
        other,target,_,destcap,deststand,destface,_=PAIR[back]
        ck(mid==by_id[role] and target==by_id[other] and eid not in pre[role].attrs["@events"] and
           not any((e.attrs["@x"],e.attrs["@y"]) in (cap,stand) for e in pre[role].attrs["@events"].values()),
           "door replaced a signed actor/door")
        check_cell(bodies[role],roles[role],cap,stand,face)
        check_cell(bodies[other],roles[other],destcap,deststand,destface)
        arr=[target,*deststand,OPP[destface]]
        name="GALAR_MINE2_ROUTE_"+key.upper()
        cond=("defined?(BlueGalarMine2Travel) && BlueGalarMine2Travel.authorize!(:%s,self)"%key).encode()
        edits[role][eid]=pages.action(eid,*cap,name,[pages.cmd(111,0,12,cond),pages.cmd(201,1,0,*arr,0),
                 pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)])
        seats[key]={"map":mid,"id":eid,"cap":cap,"stand":stand,"face":face,"target":arr,"event_name":name}
    delta={}
    for role in bodies:
        b=native.loads(pages.mount_only_pages(bodies[role],edits[role]))
        old=b.attrs["@events"].copy()
        ck(all(old.pop(eid)==event for eid,event in edits[role].items()) and old==pre[role].attrs["@events"] and
           all(b.attrs[k]==v for k,v in pre[role].attrs.items() if k!="@events"),"changed original scene")
        if role in ("mine","outskirts"):
            name_by={"mine":"QA_Galar04_mine2","outskirts":"QA_Galar04_MotostokeOutskirts"}
            name=name_by[role]
            tile=roles[role]
            ck(tile.attrs["@tileset_name"]==name.encode() and b.attrs["@tileset_id"]==tile.attrs["@id"]==1 and
               not any(v and v.attrs["@tileset_name"]==name.encode() for v in tiles),"tileset overlap")
            tile.attrs["@id"]=b.attrs["@tileset_id"]=len(tiles);tiles.append(tile)
            rel=f"Graphics/Tilesets/{name}.png"
            ck(rel not in w["files"],"existing tileset alias collision")
            delta[rel]=load_checked(mine,"mine2-atlas.png",mp["atlas_sha256"]) if role=="mine" else load_checked(outskirts,name+".png",o["atlas_sha256"])
            ck(delta[rel][:8]==b"\x89PNG\r\n\x1a\n","bad authentic atlas")
            label="Galar Mine No. 2" if role=="mine" else "Motostoke Outskirts"
            ice[by_id[role]]=native.obj("RPG::MapInfo",name=label.encode(),parent_id=7004 if role=="mine" else 7027,
               order=max(x.attrs["@order"] for x in ice.values())+1,expanded=False,scroll_x=0,scroll_y=0)
        delta[f"Data/Map{by_id[role]}.rxdata"]=native.serialize(b,extra_classes=pages.RULES)
    delta[INDEX]=native.serialize(ice);delta[TILES]=native.serialize(tiles)
    seen=set()
    files=set(w["files"])|set(delta)
    for rel in files:
        if not(rel.startswith("Data/Map") and rel.endswith(".rxdata") and rel[8:-7].isdigit()):continue
        mid=int(rel[8:-7]);b=native.loads(delta[rel] if rel in delta else read_world(rel))
        for eid,e in b.attrs["@events"].items():
            for page in e.attrs["@pages"]:
                seq=page.attrs["@list"]
                for inst in seq:
                    if inst.attrs["@code"]!=201:continue
                    opts=inst.attrs["@parameters"]
                    if mid not in ADDED and (opts[0]!=0 or opts[1] not in ADDED):continue
                    tags=[k for k,row in seats.items() if (row["map"],row["id"])==(mid,eid)]
                    ck(len(tags)==1 and tags[0] not in seen and inst.attrs["@indent"]==1 and
                       [q.attrs["@code"] for q in seq]==[111,201,0,412,0] and opts==[0,*seats[tags[0]]["target"],0],
                       "new map reachable by unguarded or mismatched transfer")
                    seen.add(tags[0])
    ck(seen==set(PAIR),"missing certified route")
    out.mkdir()
    for rel,b in delta.items():
        f=out/"delta"/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
    (out/"receipt.json").write_bytes(enc({"base":sha(wb),"map_count":30,"new_ids":sorted(ADDED),
      "guarded_ports":seats,"mine_story_actions":act["contacts"],"prior_cities_untouched_except_doors":True,
      "requires_mine_character_graphics":True,"encounters_armed":False,"native":False,"installer":False,"armed":False,
      "delta":{k:{"before":w["files"].get(k),"after":sha(v)} for k,v in delta.items()}}))
    print("MAPID_GALAR_G04_MINE2_OUTSKIRTS_30_MAP_DELTA_OK maps=30 guards=6 story_actors=6 bridge_only=true native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
