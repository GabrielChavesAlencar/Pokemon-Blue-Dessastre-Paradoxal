"""Bind three signed southwestern Wild Area maps as independent, closed source rooms."""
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
 7040:("dappled_grove","Dappled Grove","28-dappled-grove-v2",(29,41),
       "88ccc2dd7db909fa4642ffc88ae909eb9df8bb96","6d3ec7d3f38b2907cbdeed6c03940921e222531620c85c7f1d07fbc37098a5f0",
       [41,27,6],[((16,1),(6,21),30),((8,24),(20,33),21),((11,5),(6,17),17)]),
 7041:("watchtower_ruins","Watchtower Ruins","29-watchtower-ruins-v2",(30,31),
       "3279a477433b94b7cd40292d785f8d0673f569c7","15701d6b876ce3a88b53c2b663c3ba7aff1f586b5b2ed6ff0dcbec065408e8cf",
       [16,6,5],[((8,24),(14,19),11),((16,15),(15,17),3)]),
 7043:("west_lake_axewell","West Lake Axewell","30-west-lake-axewell-v2",(37,58),
       "4dff5febb4e74de0a2963bb837a83cf960e19620","cd8cf0471379d6cdd40e78c0e9da3be2caf3ab82c9c0742a73bfe4d3a16407f2",
       [42,27,10,6,4,1],[((31,21),(26,33),17),((31,21),(33,17),6),((28,46),(17,56),21),((5,27),(1,31),8)])
}
PAIR={("dappled-grove","watchtower-ruins"):[80,649],
      ("watchtower-ruins","west-lake-axewell"):[147,627],
      ("dappled-grove","west-lake-axewell"):[104,720]}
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
    key,title,slug,(w,h),jpin,pin,sizes,targets=SPEC[mid]
    b=(art/(slug+".json")).read_bytes();png=(art/(slug+".png")).read_bytes()
    j=json.loads(b)
    ck(blob(b)==jpin and sha(png)==pin==j["sha256_imagem"] and j["dimensoes_grade"]==[w,h] and
       j["integrado"] is False and j["apenas_geometria_visual"],"changed or unproven approved crop")
    g=j["geometria"];raw=g["visual_neighbor_proposals"]
    ck(all(n["active"] is False and n["kind"] in ("land","shore") for n in raw),
       "visual geography illegally claims active connectivity")
    im=Image.open(io.BytesIO(png)).convert("RGBA")
    ck(im.size==(w*32,h*32) and im.getchannel("A").getextrema()==(255,255),"crop artwork was not intact")
    pix=im.load()
    floor=set()
    for x in range(1,w-1):
        for y in range(1,h-1):
            xx,yy=x*32,y*32
            if pix[xx+16,yy+16][:3]!=(213,178,115):continue
            if sum(tan(pix[xx+i,yy+j]) for j in range(32) for i in range(32))>=640:
                floor.add((x,y))
    ck(groups(floor)==sizes and all(a in floor and b in floor for a,b,_ in targets),
       "approved dry-path components or floor changed")
    if mid==7043:
        # The painted bridge deck and lake do not authorize cross-elevation
        # land travel here. Its preserved graphic must not become a floor.
        ck(pix[25*32+16,38*32+16][:3]==(209,181,130) and all((25,y) not in floor for y in range(32,45)),
           "bridge deck shortcut through the lake")
        ck((28,46) not in lab.distances((31,21),floor),"raised crossing opened without physical proof")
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
    for enter,land,steps in targets:
        ck(distances(body,role,enter).get(land)==steps,"native path disagrees with signed dry seating")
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
         "native_events":0,"actual_transfers":0,"preindex_map_sha256":sha(body)}
    return m,role,lab.visual.png(atlas),title,name,rep
def signed_overlap(art,named):
    surfaces={}
    for role,_,slug,_,_,_,_,_ in SPEC.values():
        m=json.loads((art/(slug+".json")).read_bytes())
        im=Image.open(io.BytesIO((art/(slug+".png")).read_bytes())).convert("RGBA")
        surfaces[role.replace("_","-")]=(m["geometria"]["visual_bounds"],im)
    decisions={}
    for (a,b),xy in PAIR.items():
        patches=[];local=[]
        for role in (a,b):
            bounds,im=surfaces[role]
            cx,cy=((xy[i]-bounds[i])*8 for i in range(2))
            ck(all(isinstance(v,int) for v in (cx,cy)) and
               15<=cx<im.width-16 and 15<=cy<im.height-16,"signed crop contact outside exact atlas overlap")
            patches.append(im.crop((cx-15,cy-15,cx+17,cy+17)))
            local.append((cx,cy))
        pa,pbpatch=patches
        ck(pa.tobytes()==pbpatch.tobytes(),"reciprocal authored pixels don't match at geographic proposal")
        # Same projected point is not enough. Only the Grove–Ruins pair has
        # the original shared pavement; tree and water matches remain blocked.
        count=sum(tan(c) for c in pa.get_flattened_data())
        proved=a=="dappled-grove" and b=="watchtower-ruins"
        ck(count==(987 if proved else 0) and
           (not proved or all(link["anchor_gap_cells"]<=1 for link in (named[a][b],named[b][a]))),
           "new physical ground proof contradicts the approved pavement witnesses")
        decisions[a+"|"+b]={"source_global_anchor":xy,"local_pixels":local,"equal_pixels":1024,
          "matching_paved_pixels":count,"overlap_sha256":sha(pa.tobytes()),
          "same_approved_dry_pavement":proved,"native_connection":None,"active":False}
    return decisions

def stage(world,art,seed,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
       p.resolve().parent==tmp and not p.is_symlink() for p in (world,seed,out)),"isolated hosted source scratch only")
    wraw=(world/"receipt.json").read_bytes();w=json.loads(wraw)
    ck(w["maps"]==54 and w["old_maps_unchanged"]==53 and w["route9_tunnel"]["only_candidate_map"]==7030 and
       w["route9_bay_outer_unbound"]==[7019,7031,7032] and w["route8_signed_grass_cells"]==110 and
       w["blocked_viaduct_maps"]==[7048,7049,7050] and w["route9_party_count"]==2 and
       not any(w[k] for k in ("native","installer","launch_permitted","actual_transfers","active_bindings","route8_encounters_mounted")),
       "requires fully verified 54-map candidate with all unrelated blockers held")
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
    for (a,b),p in PAIR.items():
        ck(named[a][b]["proposed_global"]==p==named[b][a]["proposed_global"] and
           not(named[a][b]["active"] or named[b][a]["active"]),"geographic visual proposal lost reciprocity or enabled a warp")
    ck(named["watchtower-ruins"]["west-lake-axewell"]["anchor_gap_cells"]>=10 and
       named["west-lake-axewell"]["dappled-grove"]["anchor_gap_cells"]>=7,
       "new dry cells suggest invalid unsigned shoreline/end connections")
    overlap=signed_overlap(art,named)
    ck(sum(1 for row in overlap.values() if row["same_approved_dry_pavement"])==1,"unexpected new physical ground proof")
    files[IDX]=native.serialize(idx);files[TS]=native.serialize(tiles)
    ck(sum(bool(re.fullmatch(r"Data/Map\d+\.rxdata",k)) for k in files)==57 and
       {n for n,b in original.items() if files[n]!=b}=={IDX,TS} and set(files)-set(original)==created and
       native.loads(files[TS])[:len(ot)]==ot and {k:v for k,v in native.loads(files[IDX]).items() if k not in locked}==oi,
       "older 54 native-format maps, registries or data were altered")
    out.mkdir()
    for n,b in files.items():
        f=out/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
    (out/"receipt.json").write_bytes(enc({**w,"maps":57,"old_maps_unchanged":54,"map_bodies_preserved":54,
       "source_prev":sha(wraw),"southwest_wild_source_roles":proof,"held_visual_reciprocals":3,"same_pavement_source_witnesses":1,"exact_art_overlap":overlap,
       "physically_certified_intermap_links":0,"open_viaducts":0,"actual_transfers":0,
       "files":{n:sha(v) for n,v in sorted(files.items())}}))
    print("MAPID_GALAR_G05_SW_WILD_COHORT_IN_57_MAP_SOURCE_OK maps=57 previous_unchanged=54 dappled=7040 ruins=7041 west_lake=7043 held_reciprocals=3 shared_pavement=1 new_transfers=0 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
