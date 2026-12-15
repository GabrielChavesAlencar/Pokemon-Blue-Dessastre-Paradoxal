"""Bind Wyndon's signed lower approach to the detached campaign source tree."""
import json,os,re,sys
from hashlib import sha256
from pathlib import Path
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
from galar_g02_south_delta import load_checked
from galar_g02_six_map_bundle import check_cell
from galar_g05_mirror_hills_pair import require_inward

IDX="Data/MapInfos.rxdata"; TILES="Data/Tilesets.rxdata"
ROAD=7020;CITY=7010
CONTACTS={"route_to_wyndon":(ROAD,7618,(26,0),(26,1),8,(CITY,27,28,8)),
          "wyndon_to_route":(CITY,7619,(27,29),(27,28),2,(ROAD,26,1,2))}
def sha(x):return sha256(x).hexdigest()
def enc(x):return(json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)

def stage(world,town,out):
    t=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and
       all(p.resolve().parent==t and not p.is_symlink() for p in (world,town,out)),"hosted candidate only")
    b=(world/"receipt.json").read_bytes()
    wb=(town/"receipt.json").read_bytes()
    w,j=map(json.loads,(b,wb))
    ck(w["maps"]==43 and w["unchanged_inherited_maps"]==41 and not (w["launch_permitted"] or w["active_bindings"] or w["native"]) and
       j["reserved_main_id"]==CITY and j["route10_outbound"]==[ROAD,[26,0],[26,1]] and
       [j["west_hotel_walk"],j["east_stadium_walk"]]==[38,72] and j["wyndon_ports"][0]==[[27,59],[27,58]] and
       not (j["native"] or j["installer"] or j["station_door_proven"]),"wrong source landmarks")
    old={p:load_checked(world,p,z) for p,z in sorted(w["files"].items())}
    files=old.copy()
    ids=native.loads(old[IDX]);tiles=native.loads(old[TILES]);oldids=ids.copy();oldtiles=tiles[:]
    reserve=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]["galar:swsh:wyndon"]
    ck((reserve["id"],reserve["owner"],reserve["state"])==(CITY,"galar","reserved") and
       CITY not in ids and f"Data/Map{CITY}.rxdata" not in old and
       all(CITY not in (x[0],x[3]) for x in native.loads(old["Data/map_connections.dat"])),"Wyndon ID already owned")
    dst=j["roles"]["wyndon_lower"]; upper=j["roles"]["wyndon_upper"]
    ck(dst["live_map_id"] is None and upper["live_map_id"] is None and
       dst["logical_y_offset"]==30 and upper["logical_y_offset"]==0,
       "do not assign a guessed upper-band map ID or shift its graphics")
    road=old[f"Data/Map{ROAD}.rxdata"]
    city=load_checked(town,"wyndon_lower.rxdata",dst["candidate"])
    city_role_raw=(town/"wyndon_lower-role.rxdata").read_bytes()
    city_role=native.loads(city_role_raw)[1]
    road_role=tiles[native.loads(road).attrs["@tileset_id"]]
    bodies={ROAD:road,CITY:city}; roles={ROAD:road_role,CITY:city_role}
    sums={}
    for label,(mid,eid,cap,stand,face,target) in CONTACTS.items():
        raw=bodies[mid];m=native.loads(raw);role=roles[mid];base=m.attrs
        ck(set(base["@events"])==({7371} if mid==ROAD else set()) and not base["@encounter_list"],
           "loses the signed White Hill action or music/encounter predecessor")
        check_cell(raw,role,cap,stand,face)
        require_inward(bodies[target[0]],roles[target[0]],target[1:3],target[3])
        # Intentionally no stock transfer opcode and no loader. A future signed
        # host must attest the first arrival at White Hill and a physical trip.
        cmd=f"BlueGalarWyndonRoadWitness.offer(:{label},self) if defined?(BlueGalarWyndonRoadWitness)".encode()
        event=pages.action(eid,*cap,"GALAR_WYNDON_ROAD_"+label.upper(),[pages.cmd(355,0,cmd),pages.cmd(0,0)])
        new=pages.mount_only_pages(raw,{eid:event}); m=native.loads(new)
        ck(m.attrs["@events"]=={**base["@events"],eid:event} and all(v==m.attrs[k] for k,v in base.items() if k!="@events"),
           "held event modified previous map semantics")
        if mid==CITY:
            name=city_role.attrs["@tileset_name"].decode()
            ck(name=="QA_Galar06_wyndon_lower" and all(not t or t.attrs["@tileset_name"]!=name.encode() for t in tiles) and
               m.attrs["@tileset_id"]==city_role.attrs["@id"]==1,"foreign atlas role")
            rel="Graphics/Tilesets/"+name+".png";img=(town/"wyndon_lower-atlas.png").read_bytes()
            ck(rel not in files and img[:8]==b"\x89PNG\r\n\x1a\n","duplicate or broken atlas")
            files[rel]=img
            city_role.attrs["@id"]=m.attrs["@tileset_id"]=len(tiles);tiles.append(city_role)
            ids[CITY]=native.obj("RPG::MapInfo",name=b"Wyndon",parent_id=0,
                      order=max(v.attrs["@order"] for v in ids.values())+1,expanded=False,scroll_x=0,scroll_y=0)
            new=native.serialize(m,extra_classes=pages.RULES)
        files[f"Data/Map{mid}.rxdata"]=new
        sums[str(mid)]={"before":sha(raw),"after":sha(new),"events":sorted(m.attrs["@events"])}
    files[IDX]=native.serialize(ids);files[TILES]=native.serialize(tiles)
    ck({k:v for k,v in native.loads(files[IDX]).items() if k!=CITY}==oldids and
       native.loads(files[TILES])[:len(oldtiles)]==oldtiles and
       len([k for k in files if re.fullmatch(r"Data/Map[0-9]+\.rxdata",k)])==44 and
       {k for k,v in old.items() if files[k]!=v}=={IDX,TILES,f"Data/Map{ROAD}.rxdata"},"old maps or catalog rows changed")
    out.mkdir()
    for p,raw in files.items():
        q=out/p;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(raw)
    receipt={"maps":44,"old_maps_unchanged":42,"prior_43":sha(b),"signed_wyndon":sha(wb),
       "new_city_map":CITY,"road_overlay":ROAD,"map_evidence":sums,"held_contacts":CONTACTS,
       "upper_role_unnumbered":True,"upper_candidate":upper["candidate"],"next_train_unlock_needs_real_arrival":True,
       "direct_wyndon_train":False,"old_white_hill_guard_needs_7020_rekey":True,"launch_permitted":False,
       "active_bindings":False,"native":False,"installer":False,"active_transfers":0,
       "blocked_viaduct_maps":w["blocked_viaduct_maps"],"files":{k:sha(v) for k,v in sorted(files.items())}}
    (out/"receipt.json").write_bytes(enc(receipt))
    print("MAPID_GALAR_G06_43_PLUS_WYNDON_SOURCE_OK maps=44 old_maps_unchanged=42 road_overlay=1 held_actions=2 active_transfers=0 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
