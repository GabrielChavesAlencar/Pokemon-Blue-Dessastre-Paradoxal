"""Bind three approved Miloch and Giant's Seat crops as independent dry source rooms."""
from hashlib import sha1,sha256
import io,json,os,re,sys
from pathlib import Path
from PIL import Image
import galar_postwick_pilot as native
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
import galar_post_ceremony_sealed_layouts as visual
from galar_g02_south_delta import load_checked
from galar_g05_six_map_wild_corridor_source import distances
IDX="Data/MapInfos.rxdata";TS="Data/Tilesets.rxdata"
SPEC={
 7045:("south_lake_miloch","South Lake Miloch","33-south-lake-miloch-v2",(39,52),
       "2459fe8dfb7472a282a2ccfcd46097cbbb33aa66","5a1061b13745fcb981680082aab5e54104263b37725e448721fa0c6c329e7c4a",
       {"north-lake-miloch":([409,603],"shore"),"rolling-fields":([396,732],"land"),
        "east-lake-axewell":([360,640],"land"),"giants-seat":([439,650],"lateral bridge")}),
 7046:("giants_seat","Giant's Seat","35-giants-seat-v2",(26,48),
       "38c73c535a0e1b7db1bd035559561a09e1f3ccca","b184a31a60fbce5f058d7e74f34a11df6d78ba44f5b4820ab80e424829521992",
       {"north-lake-miloch":([470,588],"land"),"south-lake-miloch":([439,650],"lateral bridge")}),
 7047:("north_lake_miloch","North Lake Miloch","34-north-lake-miloch-v2",(57,29),
       "0834cade4d8c0610a92909cc1a7618a97f8349f8","962619549aa52beeb4e862d1c32115c3bbfa7ada9a118c5e942cabf808d4eacb",
       {"east-lake-axewell":([339,547],"land"),"south-lake-miloch":([409,603],"shore"),"giants-seat":([470,588],"land")})
}
PAIR={("south-lake-miloch","north-lake-miloch"):([409,603],"shore"),
      ("south-lake-miloch","giants-seat"):([439,650],"lateral bridge"),
      ("north-lake-miloch","giants-seat"):([470,588],"land")}
# Independently surveyed from these exact approved PNGs. Native-format
# movement must reproduce the closed signed topology without extra ground.
SIGNED_PAVEMENT={
 7045:[(205,170,107),144,17,[29,21,19,18,18,17,8,6,6,2]],
 7046:[(205,170,107),74,8,[31,22,17,4]],
 7047:[(213,178,115),79,0,[26,26,12,11,2,2]],
}
def ck(x,m):
    if not x:raise ValueError(m)
def sha(x):return sha256(x).hexdigest()
def blob(x):return sha1(f"blob {len(x)}\0".encode()+x).hexdigest()
def enc(x):return(json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()
def tan(a):
    return 202<=a[0]<=224 and 167<=a[1]<=189 and 104<=a[2]<=126
def groups(floor):
    remain=set(floor);sizes=[]
    while remain:
        q=set(lab.distances(min(remain),floor))
        sizes.append(len(q));remain-=q
    return sorted(sizes,reverse=True)
def build(art,seed,mid):
    key,title,slug,(w,h),jpin,pin,expected_topology=SPEC[mid]
    b=(art/(slug+".json")).read_bytes();png=(art/(slug+".png")).read_bytes()
    j=json.loads(b)
    ck(blob(b)==jpin and sha(png)==pin==j["sha256_imagem"] and j["dimensoes_grade"]==[w,h] and
       j["integrado"] is False and j["apenas_geometria_visual"],"changed or unproven approved crop")
    g=j["geometria"];raw=g["visual_neighbor_proposals"]
    ck(len(raw)==len(expected_topology) and j["slug"]==key.replace("_","-") and
       {n["neighbor"]:(n["anchor_global"],n["kind"]) for n in raw}==expected_topology and
       not any(n["active"] for n in raw),"changed original contact topology or live geography claims")
    im=Image.open(io.BytesIO(png)).convert("RGBA")
    ck(im.size==(w*32,h*32) and im.getchannel("A").getextrema()==(255,255),"crop artwork was not intact")
    pix=im.load()
    palette,approved_count,painted_decks,approved_components=SIGNED_PAVEMENT[mid]
    # Unproved water/raised travel doesn't acquire walkable cells even
    # where the illustration touches a painted tan path.
    restricted={p for a in raw if a["kind"]!="land"
      for p in ((x,y) for x in range(1,w-1) for y in range(1,h-1))
      if max(abs(p[0]-a["anchor_local_grid"][0]),abs(p[1]-a["anchor_local_grid"][1]))<=2}
    deck={(x,y) for x in range(1,w-1) for y in range(1,h-1) if pix[x*32+16,y*32+16][:3]==(209,181,130)}
    floor=set()
    for x in range(1,w-1):
        for y in range(1,h-1):
            if (x,y) in restricted:continue
            xx,yy=x*32,y*32
            if pix[xx+16,yy+16][:3]!=palette:continue
            if sum(tan(pix[xx+i,yy+j]) for j in range(32) for i in range(32))>=640:
                floor.add((x,y))
    isolated={q for q in floor if all((q[0]+dx,q[1]+dy) not in floor for _,dx,dy,_ in lab.DIRS)}
    floor-=isolated
    ck(len(floor)==approved_count and groups(floor)==approved_components and len(deck)==painted_decks and
       not floor&(restricted|deck),f"wrong signed ground or open bridge role {mid}: {len(floor)} dry / {len(deck)} decks")
    flags=[[15]*w for _ in range(h)]
    for x,y in floor:
        flags[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in floor)
    name="QA_Galar_SignedWild_"+key
    _,template,src=lab.donor_interior(seed)
    body,role,atlas=lab.layer.materialize(visual.render_layers(im,floor,set(),w,h),flags,set(),template,src,1,name)
    m=native.loads(body);a=m.attrs
    dims,ids=native.table_values(a["@data"])
    p=native.table_values(role.attrs["@passages"])[1]
    t=native.table_values(role.attrs["@terrain_tags"])[1]
    ck(dims==(3,w,h,3) and a["@tileset_id"]==role.attrs["@id"]==1 and not a["@events"] and
       not a["@encounter_list"] and all(p[q]&15==flags[(i//w)%h][i%w] and t[q]!=10 for i,q in enumerate(ids) if q),
       "dry map acquired wild encounter data, a warp, or unsafe collision")
    # Check the native source respects every component's exact closure and
    # internal path distances, not just a few chosen endpoints.
    seen=set();targets=[]
    for start in sorted(floor):
        if start in seen:continue
        expected=lab.distances(start,floor)
        actual=distances(body,role,start)
        ck(actual==expected and not seen&set(actual),"native movement deviates from signed floor")
        seen.update(actual)
        dest=max(actual,key=lambda q:(actual[q],q))
        targets.append((start,dest,actual[dest]))
    ck(seen==floor,"native room lost a signed ground cell")
    sizes=groups(floor)
    # This is art, not a physical connector: report a nearest known local
    # dry tile for later comparison, never a map transition or source actor.
    proposals={}
    for n in raw:
        u,v=n["anchor_local_grid"]
        option=min((abs(x-u)+abs(y-v),y,x) for x,y in floor)
        proposals[n["neighbor"]]={"proposed_global":n["anchor_global"],"proposed_local":n["anchor_local_grid"],
             "kind":n["kind"],"nearest_internal_dry":(option[2],option[1]),"anchor_gap_cells":option[0],
             "active":False,"warp_assigned":False}
    rep={"map_width":w,"map_height":h,"painted_dry_cells":len(floor),"separate_components":sizes,
         "checked_dry_distances":targets,"approved_json_blob":jpin,"approved_art_sha256":pin,
         "held_geographic_proposals":proposals,"bridge_and_shore_travel_open":False,"terrain10_cells":0,
         "native_events":0,"actual_transfers":0,"preindex_map_sha256":sha(body),
         "closed_shore_and_bridge_cells":sorted(restricted),"isolated_ground_made_nonwalkable":sorted(isolated),
         "painted_bridge_deck_cells_held":sorted(deck),"approved_center_palette":palette,
         "perimeter_closed":True}
    return m,role,lab.visual.png(atlas),title,name,rep
def signed_overlap(art):
    surfaces={}
    for role,_,slug,_,_,_,_ in SPEC.values():
        m=json.loads((art/(slug+".json")).read_bytes())
        im=Image.open(io.BytesIO((art/(slug+".png")).read_bytes())).convert("RGBA")
        surfaces[role.replace("_","-")]=(m["geometria"]["visual_bounds"],im)
    decisions={}
    for (a,b),(xy,kind) in PAIR.items():
        patches=[];local=[]
        for role in (a,b):
            bounds,im=surfaces[role]
            cx,cy=((xy[i]-bounds[i])*8 for i in range(2))
            ck(all(isinstance(v,int) for v in (cx,cy)) and
               15<=cx<im.width-16 and 15<=cy<im.height-16,"signed crop contact outside exact atlas overlap")
            patches.append(im.crop((cx-15,cy-15,cx+17,cy+17)))
            local.append((cx,cy))
        pa,pbpatch=patches
        aa=list(pa.get_flattened_data());bb=list(pbpatch.get_flattened_data())
        same=sum(x==y for x,y in zip(aa,bb))
        exact_ground=sum(x==y and tan(x) for x,y in zip(aa,bb))
        ck(same==1024 and exact_ground==(1016 if kind=="land" else 0),
           "signed reciprocal pixel evidence changed")
        # Projection witnesses alone are not a native edge/warp and cannot
        # certify elevation or require Fly/Surf/Rotom.
        decisions[a+"|"+b]={"source_global_anchor":xy,"local_pixels":local,"equal_pixels":same,
          "matching_paved_pixels":exact_ground,"matching_projection_sha256":[sha(pa.tobytes()),sha(pbpatch.tobytes())],
          "signed_proposal_kind":kind,"native_connection":None,"active":False}
    return decisions

def stage(world,art,seed,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
       p.resolve().parent==tmp and not p.is_symlink() for p in (world,seed,out)),"isolated hosted source scratch only")
    wraw=(world/"receipt.json").read_bytes();w=json.loads(wraw)
    ck(w["maps"]==57 and w["old_maps_unchanged"]==54 and
       set(w["southwest_wild_source_roles"])=={"7040","7041","7043"} and w["same_pavement_source_witnesses"]==1 and w["route9_tunnel"]["only_candidate_map"]==7030 and
       w["route9_bay_outer_unbound"]==[7019,7031,7032] and w["route8_signed_grass_cells"]==110 and
       w["blocked_viaduct_maps"]==[7048,7049,7050] and w["route9_party_count"]==2 and
       not any(w[k] for k in ("native","installer","launch_permitted","actual_transfers","active_bindings","route8_encounters_mounted")),
       "requires fully verified 57-map candidate with all unrelated blockers held")
    claims=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    original={k:load_checked(world,k,h) for k,h in w["files"].items()};files=original.copy()
    idx=native.loads(files[IDX]);tiles=native.loads(files[TS]);oi=idx.copy();ot=tiles[:]
    locked=set(SPEC)
    ck(not locked&idx.keys() and all(not locked&{v[0],v[3]} for v in native.loads(files["Data/map_connections.dat"])),
       "new named reserve already has native connectivity")
    for name,b in original.items():
        if not re.fullmatch(r"Data/Map\d+\.rxdata",name):continue
        for a in native.loads(b).attrs["@events"].values():
            for p in a.attrs["@pages"]:
                for cmd in p.attrs["@list"]:
                    z=cmd.attrs
                    if z["@code"]==201 and z["@parameters"][0]==0:
                        ck(z["@parameters"][1] not in locked,"older source tried opening an unproven geography")
    proof={};created=set();order=max(q.attrs["@order"] for q in idx.values())
    for mid in SPEC:
        record=claims["galar:swsh:"+SPEC[mid][0]]
        ck((record["id"],record["owner"],record["state"])==(mid,"galar","reserved"),"outside registry reservation")
        m,role,atlas,title,label,b=build(art,seed,mid)
        mp=f"Data/Map{mid}.rxdata";ap="Graphics/Tilesets/"+label+".png"
        ck(mp not in files and ap not in files and all(not q or q.attrs["@tileset_name"]!=label.encode() for q in tiles),
           "another native map or atlas occupies slot")
        slot=len(tiles);role.attrs["@id"]=m.attrs["@tileset_id"]=slot
        tiles.append(role);order+=1
        idx[mid]=native.obj("RPG::MapInfo",name=title.encode(),parent_id=0,order=order,expanded=False,scroll_x=0,scroll_y=0)
        files[mp]=native.serialize(m,extra_classes=pages.RULES);files[ap]=atlas;created.update((mp,ap))
        proof[mid]={**b,"body_sha256":sha(files[mp]),"atlas_sha256":sha(atlas),"catalog_slot":slot}
    named={SPEC[mid][0].replace("_","-"):v["held_geographic_proposals"] for mid,v in proof.items()}
    for (a,b),(p,kind) in PAIR.items():
        ck(named[a][b]["proposed_global"]==p==named[b][a]["proposed_global"] and
           named[a][b]["kind"]==named[b][a]["kind"]==kind and
           not(named[a][b]["active"] or named[b][a]["active"]),"geographic visual proposal lost reciprocity or enabled a warp")
    overlap=signed_overlap(art)
    ck(len(overlap)==3 and all(not d["active"] for d in overlap.values()),"held reciprocity was lost")
    files[IDX]=native.serialize(idx);files[TS]=native.serialize(tiles)
    ck(sum(bool(re.fullmatch(r"Data/Map\d+\.rxdata",k)) for k in files)==60 and
       {n for n,b in original.items() if files[n]!=b}=={IDX,TS} and set(files)-set(original)==created and
       native.loads(files[TS])[:len(ot)]==ot and {k:v for k,v in native.loads(files[IDX]).items() if k not in locked}==oi,
       "older 57 native-format maps, registries or data were altered")
    out.mkdir()
    for n,b in files.items():
        f=out/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
    (out/"receipt.json").write_bytes(enc({**w,"maps":60,"old_maps_unchanged":57,"map_bodies_preserved":57,
       "source_prev":sha(wraw),"miloch_seat_source_roles":proof,"miloch_seat_held_reciprocals":3,"miloch_seat_exact_overlap":overlap,
       "miloch_seat_shared_pavement_projections":1,
       "physically_certified_intermap_links":0,"open_viaducts":0,"actual_transfers":0,
       "files":{n:sha(v) for n,v in sorted(files.items())}}))
    print("MAPID_GALAR_G05_MILOCH_SEAT_IN_60_MAP_SOURCE_OK maps=60 previous_unchanged=57 south=7045 seat=7046 north=7047 dry_cells=144,74,79 bridge_decks_held=25 held_reciprocals=3 shared_pavement=1 physical_warps=0 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
