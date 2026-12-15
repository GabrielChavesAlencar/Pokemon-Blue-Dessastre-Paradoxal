"""Bind signed White Hill and Route 10 to the detached 41-map source world."""
import json,os,re,sys
from hashlib import sha256
from pathlib import Path
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
from galar_g02_south_delta import load_checked
from galar_g02_six_map_bundle import check_cell
from galar_g06_whitehill_route10_stage import PIN
from galar_g05_six_map_wild_corridor_source import distances

SPEC={7020:("route_10","Route 10"),7033:("white_hill_station","White Hill Station")}
IDX="Data/MapInfos.rxdata";TILES="Data/Tilesets.rxdata"
def sha(b):return sha256(b).hexdigest()
def enc(d):return(json.dumps(d,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(v,label):
    if not v:raise ValueError(label)
def count(files):return len([k for k in files if re.fullmatch(r"Data/Map[0-9]+\.rxdata",k)])
def stage(world,pair,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and
       all(p.resolve().parent==tmp and not p.is_symlink() for p in (world,pair,out)),"isolated hosted tree only")
    wraw=(world/"receipt.json").read_bytes()
    praw=(pair/"receipt.json").read_bytes()
    w,p=map(json.loads,(wraw,praw))
    ck(w["maps"]==41 and w["blocked_viaduct_maps"]==[7048,7049,7050] and not
       (w["launch_permitted"] or w["active_bindings"] or w["native"] or p["installed"] or p["native"] or p["installer"]) and
       p["wyndon_edge_sealed"] and not p["direct_wyndon_train_before_discovery"] and set(p["roles"])=={"route_10","white_hill_station"},"signed source predecessor changed")
    original={k:load_checked(world,k,hash_) for k,hash_ in sorted(w["files"].items())}
    files=original.copy()
    ids=native.loads(files[IDX]); tiles=native.loads(files[TILES]); oldids=ids.copy();oldtiles=tiles[:]
    order=max(x.attrs["@order"] for x in ids.values())
    ck(count(files)==41 and not set(SPEC)&set(ids) and all(not set(SPEC)&{m[0],m[3]} for m in
       native.loads(files["Data/map_connections.dat"])),"overlap with an existing room or unguarded exit")
    for rel,raw in original.items():
        if not re.fullmatch(r"Data/Map[0-9]+\.rxdata",rel):continue
        for actor in native.loads(raw).attrs["@events"].values():
            for page in actor.attrs["@pages"]:
                for cmd in page.attrs["@list"]:
                    a=cmd.attrs
                    if a["@code"]==201 and a["@parameters"][0]==0:
                        ck(a["@parameters"][1] not in SPEC,"earlier map has an unapproved fixed entry to this pair")
    reg=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    report={}
    for mid,(slug,label) in SPEC.items():
        e=reg["galar:swsh:"+slug]
        ck((e["id"],e["owner"],e["state"])==(mid,"galar","reserved"),"reserved role changed")
        proof=p["roles"][slug];root=pair
        filename=slug+".rxdata"
        ck(proof["reserved_map"]==mid,"different existing source reservation")
        raw=load_checked(root,filename,proof["candidate_sha256"])
        rbytes=(root/(slug+"-role.rxdata")).read_bytes()
        m=native.loads(raw);r=native.loads(rbytes)[1];a=m.attrs
        board=r.attrs["@tileset_name"].decode("ascii")
        ck(re.fullmatch(r"QA_Galar06_(?:route_10|white_hill_station)",board) and
           not any(x and x.attrs["@tileset_name"]==board.encode() for x in tiles) and a["@tileset_id"]==r.attrs["@id"]==1,
           "borrowed or overlapping tile role")
        png=board+".png"; atlas=(root/(slug+"-atlas.png")).read_bytes()
        dest="Graphics/Tilesets/"+png
        ck(dest not in files and not a["@encounter_list"] and atlas[:8]==b"\x89PNG\r\n\x1a\n","changed habitat or atlas identity")
        ident,cap,stand,face=proof["entry_action"]
        ck(set(a["@events"])=={ident},"station or route Action disappeared")
        action=a["@events"][ident].attrs
        seq=action["@pages"][0].attrs["@list"]
        other=next(v for v in p["roles"].values() if v["reserved_map"]!=mid)
        receiving_face=8 if mid==7020 else 2
        ck(proof["receiving_map"]==other["reserved_map"] and proof["receiving_stand"]==other["entry_action"][2] and
          [c.attrs["@code"] for c in seq]==[111,201,0,412,0] and seq[1].attrs["@indent"]==1 and
          seq[1].attrs["@parameters"]==[0,proof["receiving_map"],*proof["receiving_stand"],receiving_face,0],
          "the only authorized station transfer was replaced")
        check_cell(raw,r,tuple(cap),tuple(stand),face)
        walk=distances(raw,r,stand)
        _,d=native.table_values(a["@data"])
        z,wid,hei,layers=native.table_values(a["@data"])[0]
        _,tags=native.table_values(r.attrs["@terrain_tags"])
        grasses={(i%wid,(i//wid)%hei) for i,k in enumerate(d) if k and tags[k]==10}
        if mid==7020:
            ck(len(grasses)==proof["signed_grass_cells"]==172 and walk.get((26,1))==107 and (26,0) not in walk,
              "canonical stair/grass corridor or held northern edge changed")
        else:
            ck(not grasses and walk.get((4,7))==12 and mid==p["first_train_target"],"wrong first train station arrival")
        n=len(tiles);r.attrs["@id"]=a["@tileset_id"]=n;tiles.append(r)
        order+=1
        ids[mid]=native.obj("RPG::MapInfo",name=label.encode(),parent_id=0,order=order,expanded=False,scroll_x=0,scroll_y=0)
        new=native.serialize(m,extra_classes=pages.RULES)
        before=native.loads(raw).attrs;after=native.loads(new).attrs
        ck(all(after[k]==v for k,v in before.items() if k!="@tileset_id"),"catalog binding modified game data")
        files[f"Data/Map{mid}.rxdata"]=new;files[dest]=atlas
        report[mid]={"map":sha(new),"source":sha(raw),"atlas":sha(atlas),"tileset":n,"held_event":ident}
    files[IDX]=native.serialize(ids);files[TILES]=native.serialize(tiles)
    ck({k:v for k,v in native.loads(files[IDX]).items() if k not in SPEC}==oldids and
       native.loads(files[TILES])[:len(oldtiles)]==oldtiles and count(files)==43 and
       {k for k,v in original.items() if files[k]!=v}=={IDX,TILES},"prior catalog or map bodies mutated")
    out.mkdir()
    for rel,b in files.items():
        q=out/rel;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b)
    (out/"receipt.json").write_bytes(enc({"maps":43,"unchanged_inherited_maps":41,"registered_pair":report,
        "input_41":sha(wraw),"input_pair":sha(praw),"only_old_candidates_are_held":True,"active_bindings":False,
        "launch_permitted":False,"native":False,"installer":False,"blocked_viaduct_maps":w["blocked_viaduct_maps"],
        "new_transfers":0,"files":{k:sha(v) for k,v in sorted(files.items())}}))
    print("MAPID_GALAR_G06_41_PLUS_2_WHITEHILL_R10_SOURCE_OK maps=43 old_maps_unchanged=41 held_pair=2 route10_grass=172 wyndon_edge_closed=true native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
