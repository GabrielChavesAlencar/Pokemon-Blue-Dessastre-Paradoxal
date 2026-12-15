"""Bind signed full Route 8 and Glimwood native shapes while keeping events held."""
from hashlib import sha256
import json,os,re,sys
from pathlib import Path
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
from galar_g02_south_delta import load_checked
from galar_g02_six_map_bundle import check_cell
from galar_g05_six_map_wild_corridor_source import distances
IDX="Data/MapInfos.rxdata";TS="Data/Tilesets.rxdata"
ROLES={7018:("route_08","Route 8"),7029:("glimwood_tangle","Glimwood Tangle")}
TOUCH={
 7018:{"route7":((29,72),(29,71),2),"circhester":((30,0),(30,1),8)},
 7029:{"stow_on_side":((18,59),(18,58),2),"ballonlea":((43,0),(43,1),8)}
}
def ck(v,m):
    if not v:raise ValueError(m)
def sha(v):return sha256(v).hexdigest()
def enc(v):return(json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def snapshot(folder):
    b=(folder/"receipt.json").read_bytes()
    return b,json.loads(b)
def source(mid,roads,glimwood):
    rb,r=snapshot(roads);gb,g=snapshot(glimwood)
    ck(not any(a["installer"] or a["native"] for a in (r,g)) and
       not(r["warps"] or r["water_mode"] or r["encounters_enabled"] or g["portals_open"] or g["encounters_started"]),
       "source room already armed")
    if mid==7018:
        q=r["rooms"]["08-rota-08-v2"];bp,=q["bands"]
        ck(q["reserved_id"]==mid and q["component"]==518 and q["origin"]==[29,71] and
           q["destinations"]==[[[30,1],103]] and q["approved_image_sha256"]==
           "fd38932237f959fc80d241e703e7c93081c2e20ff0ee1dd02f6f4a98285e4c1b" and
           bp["range_y"]==[0,73] and bp["map_id"] is None and not(bp["band_edges_opened"] or q["sealed_seam_candidates"]),
           "Route 8 no longer provides the full signed board and route")
        return roads,"08-rota-08-v2-band-1",bp["native_format_sha256"],sha(rb),(48,73)
    q=g["boards"]["24-glimwood-tangle-v2"];bp,=q["bands"]
    ck(q["reserved_id"]==mid and q["dry"]==529 and q["guards"]=={"sealed_internal_gate_row":51,"through_before_mural":False} and
       q["stand_candidates"]["stow_approach"]==[18,58] and [43,1] in q["stand_candidates"]["upper_visual_candidates"] and
       q["image_sha256"]=="a630d703ca38ed3f60e94e82cde4f819e0ca48adc5b097ac9a3714e7fa485713" and
       bp["rows"]==[0,60] and bp["map_id"] is None and bp["edge_sealed"] and not q["seam_candidates"],
      "Glimwood lost one full sealed source, original stances or the mural gate")
    return glimwood,"glimwood_tangle-0",bp["sha256"],sha(gb),(54,60)
def install_candidate(mid,roads,glimwood):
    folder,stem,digest,receipt,(w,h)=source(mid,roads,glimwood)
    original=load_checked(folder,stem+".rxdata",digest)
    raw_role=(folder/(stem+"-role.rxdata")).read_bytes()
    atlas=(folder/(stem+"-atlas.png")).read_bytes()
    unused,role=native.loads(raw_role)
    d=native.loads(original).attrs
    name=role.attrs["@tileset_name"]
    ck(name==(b"QA_GalarRoad_08-rota-08-v2-band-1" if mid==7018 else b"QA_GalarG04_glimwood_tangle0") and
       unused is None and role.attrs["@id"]==d["@tileset_id"]==1 and (d["@width"],d["@height"])==(w,h) and
       atlas.startswith(b"\x89PNG\r\n\x1a\n") and len(atlas)<10_000_000 and not (d["@events"] or d["@encounter_list"]),
       "wrong standalone atlas, dimensions or map already altered")
    dims,ids=native.table_values(d["@data"]);masks=native.table_values(role.attrs["@passages"])[1]
    terrain=native.table_values(role.attrs["@terrain_tags"])[1]
    ck(dims==(3,w,h,3) and all(0<=n<len(masks) and terrain[n]!=10 for n in ids if n),"unexpected wild terrain or tile role")
    pairs=TOUCH[mid]
    for cap,stand,face in pairs.values():check_cell(original,role,cap,stand,face)
    reach=distances(original,role,list(pairs.values())[0][1])
    if mid==7018:
        ck(len(reach)==518 and reach.get(pairs["circhester"][1])==103,"Route 8 certified 103-step lane disconnected")
        proof={"dry_cells_reachable":518,"dry_walk":103,"water_locked":True}
    else:
        north=distances(original,role,pairs["ballonlea"][1])
        row51=[ids[k*w*h+51*w+x] for k in range(3) for x in range(w)]
        ck(len(reach)==15 and len(north)==33 and not reach.keys()&north.keys() and
           all(masks[n]&15==15 for n in row51 if n),"Glimwood mural bypass opened")
        proof={"south_reachable":len(reach),"north_reachable":len(north),"row51_sealed":True,
               "crossover_after_mural_unmounted":True}
    actors={}
    for eid,(dst,(cap,stand,face)) in enumerate(pairs.items(),1):
        evt=pages.action(eid,*cap,("GALAR_MIDDLE_ROUTE_HELD_"+str(mid)+"_"+dst).upper(),[
           pages.cmd(355,0,f"BlueGalarMiddleRouteContacts.offer(:{ROLES[mid][0]},:{dst},self) if defined?(BlueGalarMiddleRouteContacts)".encode()),
           pages.cmd(0,0)])
        actors[eid]=evt
    body=pages.mount_only_pages(original,actors);m=native.loads(body);a=m.attrs
    ck(a["@events"]==actors and all(a[k]==v for k,v in d.items() if k!="@events") and
       all(q.attrs["@trigger"]==0 and [x.attrs["@code"] for x in q.attrs["@list"]]==[355,0]
       for e in actors.values() for q in e.attrs["@pages"]), "new source actions alter prior floor, gate or scene")
    pn={**proof,"source_sha256":digest,"atlas_sha256":sha(atlas),"receipt_sha256":receipt,
        "role_sha256":sha(raw_role),"held_actions":pairs,"actual_transfers":0}
    return m,role,atlas,name.decode(),pn
def stage(world,roads,forest,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(p.resolve().parent==tmp and not p.is_symlink()
       for p in (world,roads,forest,out)), "hosting-only source binding")
    wb,w=snapshot(world)
    ck(w["maps"]==51 and w["old_maps_unchanged"]==49 and w["eric_parties"]==3 and
       w["rose_reception"]==7037 and w["cup_story_parties"]==14 and w["late_gym_parties"]==w["midgame_parties"]==4 and
       set(w["towns"])=={"7008","7009"} and set(w["retained_midtowns"])=={"7006","7007"} and
       not any(w[s] for s in ("native","installer","launch_permitted","active_bindings","actual_transfers","monorail_open")) and
       w["route8_route9_and_tunnel_unbound"], "prior four cities not exact and sealed")
    ck(w["towns"]["7008"]["contacts"]["route8"]==[[22,42],[22,41],2,0] and
       w["retained_midtowns"]["7006"]["contacts"]["glimwood"]==[[52,4],[51,4],6,71] and
       w["retained_midtowns"]["7007"]["contacts"]["glimwood"]==[[18,34],[18,33],2,0],
       "opposite city approaches no longer match prior signed holds")
    src={k:load_checked(world,k,h) for k,h in w["files"].items()};files=src.copy()
    idx=native.loads(src[IDX]);tiles=native.loads(src[TS]);old_idx=idx.copy();old_tiles=tiles[:]
    reserved=set(ROLES);unbound=reserved|{7019,7030,7031,7032}
    ck(not unbound&idx.keys() and all(not unbound&{a[0],a[3]} for a in native.loads(src["Data/map_connections.dat"])),
       "route 9 or a previously unowned map has a live registry/connection")
    for n,b in src.items():
        if not re.fullmatch(r"Data/Map\d+\.rxdata",n):continue
        for e in native.loads(b).attrs["@events"].values():
            for p in e.attrs["@pages"]:
                for c in p.attrs["@list"]:
                    a=c.attrs
                    if a["@code"]==201 and a["@parameters"][0]==0:
                        ck(a["@parameters"][1] not in unbound,"previous map already transfers to new held terrain")
    claims=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    proof={}; added=set();order=max(e.attrs["@order"] for e in idx.values())
    for mid,(key,name) in ROLES.items():
        r=claims["galar:swsh:"+key]
        ck((r["id"],r["owner"],r["state"])==(mid,"galar","reserved"),"only the exact held registry role may be indexed")
        m,role,atlas,atlas_name,part=install_candidate(mid,roads,forest)
        rel=f"Data/Map{mid}.rxdata";sheet="Graphics/Tilesets/"+atlas_name+".png"
        ck(rel not in files and sheet not in files and all(not q or q.attrs["@tileset_name"]!=atlas_name.encode() for q in tiles),
           "conflicting source slot")
        slot=len(tiles); m.attrs["@tileset_id"]=role.attrs["@id"]=slot;tiles.append(role)
        order+=1;idx[mid]=native.obj("RPG::MapInfo",name=name.encode(),parent_id=0,order=order,
                                     expanded=False,scroll_x=0,scroll_y=0)
        files[rel]=native.serialize(m,extra_classes=pages.RULES);files[sheet]=atlas;added.update((rel,sheet))
        proof[mid]={**part,"catalog_slot":slot,"map_sha256":sha(files[rel])}
    files[IDX]=native.serialize(idx);files[TS]=native.serialize(tiles)
    ck(sum(bool(re.fullmatch(r"Data/Map\d+\.rxdata",n)) for n in files)==53 and set(files)-set(src)==added and
       {k for k,b in src.items() if files[k]!=b}=={IDX,TS} and native.loads(files[TS])[:len(old_tiles)]==old_tiles and
       {k:v for k,v in native.loads(files[IDX]).items() if k not in reserved}==old_idx,
       "prior maps, parties or unrelated assets changed")
    out.mkdir()
    for n,b in files.items():
        f=out/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
    (out/"receipt.json").write_bytes(enc({"maps":53,"old_maps_unchanged":51,"parent":sha(wb),"bound_regions":proof,
       "held_actions":4,"route9_tunnel_bay_outer_remain_unbound":True,"native":False,"installer":False,
       "launch_permitted":False,"active_bindings":False,"actual_transfers":0,"rose_reception":7037,
       "cup_story_parties":14,"late_gym_parties":4,"midgame_parties":4,"eric_parties":3,"monorail_open":False,
       "blocked_viaduct_maps":w["blocked_viaduct_maps"],"four_prior_towns":{**w["towns"],**w["retained_midtowns"]},
       "files":{k:sha(v) for k,v in sorted(files.items())}}))
    print("MAPID_GALAR_G04_G05_ROUTE8_GLIMWOOD_IN_53_MAP_SOURCE_OK maps=53 previous_unchanged=51 route8=7018 glimwood=7029 route9_closed=true held_actions=4 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
