"""Program Route 8's six exact approved grass habitats in detached source, no encounter rates."""
from collections import deque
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
W,H=48,73
MID=7018
ORIG="Data/Map7018.rxdata"; REG="Data/Tilesets.rxdata"
ART="08-rota-08-v2"; ATLAS="QA_Galar_R08_SignedGrassCohort"
DIR=((1,0,1),(2,-1,0),(4,1,0),(8,0,-1))
ENTRY=(29,71);EXIT=(30,1)
# Exact hand-checked positions inside the only approved G components, not wild rates.
GROUPS=[((34,3),15,(33,6),(33,5),"frost"),((41,6),21,(42,5),(42,6),"frost"),
        ((16,35),15,(15,39),(16,39),"scrub"),((33,35),16,(34,38),(33,38),"scrub"),
        ((18,46),23,(21,49),(21,48),"scrub"),((33,56),20,(31,60),(32,60),"scrub")]
def ck(v,m):
    if not v:raise ValueError(m)
def sha(b):return sha256(b).hexdigest()
def enc(o):return(json.dumps(o,sort_keys=True,separators=(",",":"))+"\n").encode()
def arms(p):
    x,y=p
    return ((f,(x+dx,y+dy)) for f,dx,dy in DIR)
def spread(start,cells):
    q=deque([start]);out={start:0}
    while q:
        p=q.popleft()
        for _,a in arms(p):
            if a in cells and a not in out:out[a]=out[p]+1;q.append(a)
    return out
def bounds(p):
    x,y=p
    return 1<=x<W-1 and 1<=y<H-1
def survey(art):
    m=(art/(ART+".json")).read_bytes();p=(art/(ART+".png")).read_bytes()
    ck(sha1(f"blob {len(m)}\0".encode()+m).hexdigest()=="4123e0aaaa8dbfe154a1e506ba37c701882950e3" and
       sha(p)=="fd38932237f959fc80d241e703e7c93081c2e20ff0ee1dd02f6f4a98285e4c1b",
       "requires exact signed Route 8 visual approval")
    src=json.loads(m);g=src["geometria"];mask=g["visual_mask_rows"]
    img=Image.open(io.BytesIO(p)).convert("RGBA")
    ck(src["dimensoes_grade"]==[W,H] and not src["integrado"] and img.size==(W*32,H*32) and
       len(mask)==H and all(len(r)==W for r in mask) and
       img.getchannel("A").getextrema()==(255,255),"route art shape not original")
    roads={(x,y) for x in range(1,W-1) for y in range(1,H-1) if mask[y][x]=="P"}
    grass={(x,y) for x in range(1,W-1) for y in range(1,H-1) if mask[y][x]=="G"}
    dry=spread(ENTRY,roads)
    ck(ENTRY in roads and dry.get(EXIT)==103 and len(dry)==518 and len(grass)==110 and not grass&roads,
       "old lane or signed grass count changed")
    all_g=set();links=set(); groups=[]
    for start,num,dry_contact,green_contact,biome in GROUPS:
        ck(start in grass and dry_contact in dry,"starter point or committed dry contact is not authentic")
        actorless=set(spread(start,grass))
        choose=sorted((dry[p],p[1],p[0],pt[1],pt[0]) for pt in actorless for _,p in arms(pt) if p in dry)
        ck(len(actorless)==num and actorless.isdisjoint(all_g) and green_contact in actorless and choose and
           choose[0][1:]==(dry_contact[1],dry_contact[0],green_contact[1],green_contact[0]),
           "signed habitat partition or original nearest dry entrance changed")
        all_g|=actorless
        links.add(frozenset((dry_contact,green_contact)))
        groups.append({"biome":biome,"visual_component_start":start,"marked_cells":num,
                       "signed_dry_stand":dry_contact,"native_terrain_tag":10,"signed_first_grass_step":green_contact,
                       "candidate_boundary_adjacencies":len(choose),"legal_boundary_connections":1,
                       "safe_cells":sorted(actorless)})
    ck(all_g==grass and len(links)==6, "grass component overlap or an unauthorized second entry")
    def open_pair(a,b):
        return (a in roads and b in roads) or (a in grass and b in grass) or frozenset((a,b)) in links
    combined=roads|grass
    base=[[15 if (x,y) not in roads else sum(bit for bit,p in arms((x,y)) if p not in roads)
           for x in range(W)] for y in range(H)]
    masks=[[15 if (x,y) not in combined else sum(bit for bit,p in arms((x,y)) if not open_pair((x,y),p))
           for x in range(W)] for y in range(H)]
    ck(all(masks[y][x]==15 for y in range(H) for x in range(W) if mask[y][x] not in ("P","G")) and
       {(x,y) for x,y in roads if base[y][x]!=masks[y][x]}=={slot["signed_dry_stand"] for slot in groups},
       "water, cliffs or unrelated first-route path were unlocked")
    return img,base,masks,roads,grass,groups,sha(m),sha(p)
def traits(attrs,role):
    dims,ids=native.table_values(attrs["@data"])
    p=native.table_values(role.attrs["@passages"])[1]
    g=native.table_values(role.attrs["@terrain_tags"])[1]
    ck(dims==(3,W,H,3) and all(0<=t<len(p) and t<len(g) for t in ids),"incorrect Route 8 table shape")
    return ids,p,g
def stage(world,art,seed,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
       p.resolve().parent==tmp and not p.is_symlink() for p in (world,seed,out)),"fresh hosted source stage only")
    wr=(world/"receipt.json").read_bytes();w=json.loads(wr)
    ck(w["maps"]==53 and w["old_maps_unchanged"]==51 and set(w["bound_regions"])=={"7018","7029"} and
       w["route9_tunnel_bay_outer_remain_unbound"] and w["rose_reception"]==7037 and
       not any(w[k] for k in ("native","installer","launch_permitted","active_bindings","actual_transfers","monorail_open")),
       "base must be the established detached 53-map world")
    before={k:load_checked(world,k,h) for k,h in w["files"].items()}
    files=before.copy()
    encounters=native.loads(before["Data/encounters.dat"])
    ck(isinstance(encounters,dict) and all(e.attrs["@map"]!=MID for e in encounters.values()),
       "Route 8 already has a typed encounter row; do not trigger encounters in this habitat-only stage")
    b=files[ORIG];manifest=w["bound_regions"][str(MID)]
    ck(sha(b)==manifest["map_sha256"] and manifest["dry_walk"]==103,"wrong installed-format Road 8 preimage")
    original=native.loads(b).attrs
    tiles=native.loads(before[REG]);previous=tiles[:]
    slot=original["@tileset_id"]; role=tiles[slot]
    ck(slot==manifest["catalog_slot"] and set(original["@events"])=={1,2} and not original["@encounter_list"],
       "Route 8 held event scope or route slot changed")
    img,base,masks,road,grass,groups,meta,draw=survey(art)
    ids,passage,terrain=traits(original,role)
    ck(all((passage[t]&15)==base[(i//W)%H][i%W] and terrain[t]!=10 for i,t in enumerate(ids) if t),
       "old Route 8 motion differs beyond this signed habitat")
    _,template,donor=lab.donor_interior(seed)
    native_body,new_role,atlas=lab.layer.materialize(visual.render_layers(img,road,grass,W,H),masks,grass,template,donor,1,ATLAS)
    tileset_image=lab.visual.png(atlas)
    change=native.loads(native_body).attrs
    ck(not change["@events"] and not change["@encounter_list"] and new_role.attrs["@id"]==1 and
       new_role.attrs["@tileset_name"]==ATLAS.encode(),"habitat generation tried to add events or wild behavior")
    data,passage,terrain=traits(change,new_role)
    tagged={(i%W,(i//W)%H) for i,t in enumerate(data) if t and terrain[t]==10}
    ck(tagged==grass and all((passage[t]&15)==masks[(i//W)%H][i%W] for i,t in enumerate(data) if t),
       "terrain 10 appears outside signed grass or motion diverges")
    sheet="Graphics/Tilesets/"+ATLAS+".png";manifest_path="CandidateOnly/g05-route8-six-signed-habitats.json"
    ck(sheet not in files and manifest_path not in files and all(not a or a.attrs["@tileset_name"]!=ATLAS.encode() for a in tiles),
       "overlap with previous map cohort")
    slot_new=len(tiles);new_role.attrs["@id"]=slot_new
    tiles.append(new_role)
    binding=native.loads(b)
    binding.attrs["@tileset_id"]=slot_new
    binding.attrs["@data"]=change["@data"]
    final=native.serialize(binding,extra_classes=pages.RULES)
    actual=native.loads(final).attrs
    ck(all(actual[k]==v for k,v in original.items() if k not in ("@data","@tileset_id")) and
       set(actual["@events"])=={1,2},"Route 8 held Actions/metadata changed")
    for key in ("route7","circhester"):
        cap,stand,face=manifest["held_actions"][key]
        check_cell(final,new_role,cap,stand,face)
    moves=distances(final,new_role,ENTRY)
    ck(set(moves)==set(spread(ENTRY,road))|grass and len(moves)==628 and moves.get(EXIT)==103,
       "grass opened a road shortcut, changed a story route or lost a signed habitat")
    files[ORIG]=final;files[REG]=native.serialize(tiles);files[sheet]=tileset_image
    ck(native.loads(files[REG])[:len(previous)]==previous and
       {k for k,v in before.items() if files[k]!=v}=={REG,ORIG} and
       sum(bool(re.fullmatch(r"Data/Map\d+\.rxdata",k)) for k in files)==53,
       "prior native format source outside the approved habitat was changed")
    evidence={"route8_map":MID,"map_pre":sha(b),"map_after":sha(final),"old_slot":slot,"new_slot":slot_new,
       "source_image":draw,"source_metadata":meta,"witness_source":sha(wr),"walk_unchanged_steps":103,
       "held_actions_unchanged":2,"frost_cells":36,"scrub_cells":74,"habitats":groups,
       "source_encounter_rates_confirmed":False,"encounters_mounted":False,"native":False}
    files[manifest_path]=enc(evidence)
    out.mkdir()
    for k,v in files.items():
        q=out/k;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(v)
    previous_regions=w["bound_regions"]
    regions={**previous_regions,str(MID):{**manifest,"pre_habitat_sha256":manifest["map_sha256"],
       "map_sha256":sha(final),"catalog_slot":slot_new,"habitat_receipt":sha(files[manifest_path])}}
    (out/"receipt.json").write_bytes(enc({**w,"base_world":sha(wr),"bound_regions":regions,"route8_signed_grass_cells":110,
       "route8_source_habitat_patches":6,"route8_encounters_mounted":False,"map_bodies_preserved":52,
       "files":{k:sha(v) for k,v in sorted(files.items())}}))
    print("MAPID_GALAR_G05_ROUTE8_SIGNED_SIX_HABITATS_IN_53_MAP_SOURCE_OK maps=53 other_maps_unchanged=52 grass=110 frost=36 scrub=74 dry_steps=103 encounters_mounted=false native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
