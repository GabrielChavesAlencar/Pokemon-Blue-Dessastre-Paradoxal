"""Add signed Dusty Bowl and Giant's Cap to the detached 39-map source world."""
import json,os,re,sys
from hashlib import sha256
from pathlib import Path
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
from galar_g02_south_delta import load_checked
from galar_g02_six_map_bundle import check_cell
from galar_g05_dusty_cap_source import ROWS
from galar_g05_six_map_wild_corridor_source import distances

SPEC={7051:("dusty_bowl","Dusty Bowl"),7053:("giants_cap","Giant's Cap")}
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
    ck(w["maps"]==39 and w["blocked_viaduct_maps"]==[7048,7049,7050] and not
       (w["launch_permitted"] or w["active_bindings"] or w["native"] or p["armed"] or p["native"] or p["installer"]) and
       set(p["maps"])=={"7051","7053"},"signed source predecessor changed")
    original={k:load_checked(world,k,hash_) for k,hash_ in sorted(w["files"].items())}
    files=original.copy()
    ids=native.loads(files[IDX]); tiles=native.loads(files[TILES]); oldids=ids.copy();oldtiles=tiles[:]
    order=max(x.attrs["@order"] for x in ids.values())
    ck(count(files)==39 and not set(SPEC)&set(ids) and all(not set(SPEC)&{m[0],m[3]} for m in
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
        proof=p["maps"][str(mid)];root=pair/str(mid);mapping=proof["files"]
        filename=f"Map{mid}.candidate.rxdata"
        raw=load_checked(root,filename,mapping[filename])
        rbytes=load_checked(root,"role.rxdata",mapping["role.rxdata"])
        m=native.loads(raw);r=native.loads(rbytes)[1];a=m.attrs
        board=r.attrs["@tileset_name"].decode("ascii")
        ck(re.fullmatch(r"QA_Galar_CentralRamps_[0-9]+",board) and
           not any(x and x.attrs["@tileset_name"]==board.encode() for x in tiles) and a["@tileset_id"]==r.attrs["@id"]==1,
           "borrowed or overlapping tile role")
        png=board+".png"; atlas=load_checked(root,png,mapping[png])
        dest="Graphics/Tilesets/"+png
        ck(dest not in files and not a["@encounter_list"] and png in mapping and proof["north_south_transfer_held"],
           "changed habitat or atlas identity")
        close=next(z for z in ROWS.values() if z["map"]==mid)
        peer=next(z for z in ROWS.values() if z["map"]!=mid)
        ident=close["id"]
        ck(set(a["@events"])=={ident} and proof["prior_action_unchanged"]==ident and close["destination"][0]==peer["map"]
           and close["destination"][1:3]==peer["stand"],"old authored reciprocal Action drifted")
        action=a["@events"][ident].attrs
        seq=action["@pages"][0].attrs["@list"]
        ck([c.attrs["@code"] for c in seq]==[111,201,0,412,0] and seq[1].attrs["@indent"]==1 and
           seq[1].attrs["@parameters"]==[0,*close["destination"],0],"staged Action ceased to be conditional")
        for k in ("north","side","south"):
            cap,stand,direction=proof[k];check_cell(raw,r,tuple(cap),tuple(stand),direction)
        reachable=distances(raw,r,proof["side"][1])
        ck(tuple(proof["south"][1]) in reachable and tuple(proof["north"][1]) in reachable,
           "signed central path changed")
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
       native.loads(files[TILES])[:len(oldtiles)]==oldtiles and count(files)==41 and
       {k for k,v in original.items() if files[k]!=v}=={IDX,TILES},"prior catalog or map bodies mutated")
    out.mkdir()
    for rel,b in files.items():
        q=out/rel;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b)
    (out/"receipt.json").write_bytes(enc({"maps":41,"unchanged_inherited_maps":39,"registered_pair":report,
        "input_39":sha(wraw),"input_pair":sha(praw),"only_old_candidates_are_held":True,"active_bindings":False,
        "launch_permitted":False,"native":False,"installer":False,"blocked_viaduct_maps":w["blocked_viaduct_maps"],
        "new_transfers":0,"files":{k:sha(v) for k,v in sorted(files.items())}}))
    print("MAPID_GALAR_G05_39_PLUS_2_CENTRAL_RAMPS_SOURCE_OK maps=41 old_maps_unchanged=39 held_pair=2 viaducts_closed=3 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
