"""Index only the signed Route 9 Tunnel hallway; no doors, warps or region bridge."""
from hashlib import sha1,sha256
import io,json,os,re,sys
from pathlib import Path
from PIL import Image
import galar_postwick_pilot as native
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
import galar_post_ceremony_sealed_layouts as visual
from galar_g02_south_delta import load_checked
from galar_g02_six_map_bundle import check_cell
from galar_g05_six_map_wild_corridor_source import distances
KEY="galar:swsh:route_9_tunnel";MID=7030
W,H=32,10
ART="21-route-9-tunnel-v1"
LABEL="QA_GalarG05_Route9TunnelSealed"
IDX="Data/MapInfos.rxdata";TS="Data/Tilesets.rxdata"
ROOM="Data/Map7030.rxdata"
CAPS={"west":{"target_role":"route_07","cap":(0,6),"stance":(1,6),"facing":4},
      "east":{"target_role":"outer_spikemuth","cap":(31,6),"stance":(30,6),"facing":6}}
def ck(x,m):
    if not x:raise ValueError(m)
def sha(x):return sha256(x).hexdigest()
def blob(x):return sha1(f"blob {len(x)}\0".encode()+x).hexdigest()
def enc(x):return(json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()
def bake(art,seed):
    raw=(art/(ART+".json")).read_bytes()
    png=(art/(ART+".png")).read_bytes()
    ck(blob(raw)=="7021d09695d4f4a4e0df2ea49db85373f5d44b5e" and
       blob(png)=="b29297c4edc22cdb5b992d22e82c08d05a1d5acf","different approved tunnel image or metadata bytes")
    j=json.loads(raw)
    ck(j["slug"]=="route-9-tunnel" and j["dimensions_tiles"]==[W,H] and j["tile_px"]==32 and
       j["visual_only"] and j["map_id"] is None and not j["authoring_rgss_cells"] and
       j["visual_paths_connected_under_proposal"] and j["reachable_cells_visual"]==96 and
       j["walk_visual_rows"]==["."*W if y in (5,6,7) else "#"*W for y in range(H)] and
       [q["cell"] for q in j["points"]]==[[0,6],[31,6]] and not any(q["active"] for q in j["points"]),
       "tunnel signed footprint or two original end caps changed")
    picture=Image.open(io.BytesIO(png)).convert("RGBA")
    ck(picture.size==(W*32,H*32) and picture.getchannel("A").getextrema()==(255,255),
       "approval image lost original dimensions/opacity")
    # y=7 crosses the painted bottom guardrail, although the visual-only
    # draft's broad . mask includes it. Keep the whole collision row closed.
    # This preserves the safe two interior floor rows without resampling art.
    pix=picture.load()
    swatches={(96,88,96),(85,84,91),(90,89,96),(109,98,103)}
    floor={(x,y) for x in range(1,31) for y in (5,6)}
    ck(all(pix[x*32+16,y*32+16][:3] in swatches for x,y in floor) and
       all(pix[x*32+16,7*32+16][:3] not in swatches for x in range(W)),
       "the approved ground or railing boundary no longer agrees with both physical rows")
    flags=[[15]*W for _ in range(H)]
    for x,y in floor:
        flags[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in floor)
    _,template,tables=lab.donor_interior(seed)
    body,role,atlas=lab.layer.materialize(visual.render_layers(picture,floor,set(),W,H),flags,set(),template,tables,1,LABEL)
    orig=native.loads(body);a=orig.attrs
    dims,q=native.table_values(a["@data"])
    mask=native.table_values(role.attrs["@passages"])[1]
    terrain=native.table_values(role.attrs["@terrain_tags"])[1]
    ck(dims==(3,W,H,3) and not a["@events"] and not a["@encounter_list"] and
       a["@tileset_id"]==role.attrs["@id"]==1 and role.attrs["@tileset_name"]==LABEL.encode() and
       all(mask[t]&15==flags[(i//W)%H][i%W] and terrain[t]!=10 for i,t in enumerate(q) if t),
       "native hallway diverged or gained unapproved events or terrain")
    for c in CAPS.values():
        check_cell(body,role,c["cap"],c["stance"],c["facing"])
    forward=distances(body,role,CAPS["west"]["stance"]);back=distances(body,role,CAPS["east"]["stance"])
    ck(set(forward)==set(back)==floor and forward.get((30,6))==back.get((1,6))==29,
       "exact sealed hallway no longer crosses only signed pavement")
    return orig,role,lab.visual.png(atlas),{"approved_meta_blob":blob(raw),"approved_png_blob":blob(png),
        "native_floor_cells":len(floor),"visual_draft_floor_cells":96,"guardrail_row_sealed":7,
        "walk_between_stances_steps":29,"caps":CAPS,"native_events":0,"transfers":0,"source_body":sha(body)}
def stage(world,art,seed,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(p.resolve().parent==tmp and not p.is_symlink()
       for p in (world,seed,out)), "fresh source-only hosted workspace")
    wb=(world/"receipt.json").read_bytes();w=json.loads(wb)
    ck(w["maps"]==53 and w["map_bodies_preserved"]==52 and w["route8_signed_grass_cells"]==110 and
       w["route8_source_habitat_patches"]==6 and w["route9_party_count"]==2 and w["route9_tunnel_bay_outer_remain_unbound"] and
       not any(w[k] for k in ("native","installer","launch_permitted","active_bindings","actual_transfers","route8_encounters_mounted")),
       "only the verified 53-map candidate and its approved habitat may precede the tunnel")
    reg=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    expected=reg[KEY]
    ck((expected["id"],expected["owner"],expected["state"])==(MID,"galar","reserved") and
       reg["galar:swsh:route_09"]["id"]==7019 and reg["galar:swsh:outer_spikemuth"]["id"]==7032,
       "tunnel reservation distinct from Route 9 or Outer Spikemuth was lost")
    before={n:load_checked(world,n,h) for n,h in w["files"].items()}
    files=before.copy()
    idx=native.loads(files[IDX]);tiles=native.loads(files[TS]);oi=idx.copy();ot=tiles[:]
    locked={7019,MID,7031,7032}
    ck(not locked&idx.keys() and all(not locked&{q[0],q[3]} for q in native.loads(files["Data/map_connections.dat"])),
       "unverified Route 9 roles already present in region roster or map connections")
    for n,b in before.items():
        if not re.fullmatch(r"Data/Map\d+\.rxdata",n):continue
        for actor in native.loads(b).attrs["@events"].values():
            for p in actor.attrs["@pages"]:
                for cmd in p.attrs["@list"]:
                    z=cmd.attrs
                    if z["@code"]==201 and z["@parameters"][0]==0:
                        ck(z["@parameters"][1] not in locked,"existing map transfers to an unverified Route 9 role")
    base,role,atlas,witness=bake(art,seed)
    ap="Graphics/Tilesets/"+LABEL+".png"
    rp="CandidateOnly/g05-signed-route9-tunnel-stances.json"
    ck(not any(n in files for n in (ROOM,ap,rp)) and all(not q or q.attrs["@tileset_name"]!=LABEL.encode() for q in tiles),
       "new indexed role or atlas would replace an earlier one")
    slot=len(tiles);base.attrs["@tileset_id"]=role.attrs["@id"]=slot;tiles.append(role)
    idx[MID]=native.obj("RPG::MapInfo",name="Túnel da Rota 9".encode(),parent_id=0,
                        order=max(a.attrs["@order"] for a in idx.values())+1,expanded=False,scroll_x=0,scroll_y=0)
    files[ROOM]=native.serialize(base,extra_classes=pages.RULES)
    files[ap]=atlas;files[IDX]=native.serialize(idx);files[TS]=native.serialize(tiles)
    native_body=native.loads(files[ROOM]).attrs
    ck(not native_body["@events"] and not native_body["@encounter_list"] and native_body["@tileset_id"]==slot and
       sum(bool(re.fullmatch(r"Data/Map\d+\.rxdata",n)) for n in files)==54 and
       set(files)-set(before)=={ROOM,ap} and {n for n,v in before.items() if files[n]!=v}=={IDX,TS} and
       native.loads(files[TS])[:len(ot)]==ot and {k:v for k,v in native.loads(files[IDX]).items() if k!=MID}==oi,
       "prior 53 maps or protected catalogs changed")
    evidence={**witness,"only_candidate_map":MID,"catalog_slot":slot,"map_sha256":sha(files[ROOM]),
       "atlas_sha256":sha(atlas),"active":False,"candidate_only":True,"caps_are_waypoints_not_warps":True,
       "outside_host_unproved":[7019,7032],"source_world_sha256":sha(wb)}
    files[rp]=enc(evidence)
    out.mkdir()
    for n,v in files.items():
        t=out/n;t.parent.mkdir(parents=True,exist_ok=True);t.write_bytes(v)
    (out/"receipt.json").write_bytes(enc({**w,"maps":54,"old_maps_unchanged":53,"map_bodies_preserved":53,
       "origin_53_sha":sha(wb),"route9_tunnel":evidence,"route9_tunnel_bay_outer_remain_unbound":False,
       "route9_bay_outer_unbound":[7019,7031,7032],"actual_transfers":0,
       "files":{n:sha(v) for n,v in sorted(files.items())}}))
    print("MAPID_GALAR_G05_SIGNED_ROUTE9_TUNNEL_IN_54_MAP_SOURCE_OK maps=54 previous_unchanged=53 tunnel=7030 walk=29 caps_closed=2 events=0 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
