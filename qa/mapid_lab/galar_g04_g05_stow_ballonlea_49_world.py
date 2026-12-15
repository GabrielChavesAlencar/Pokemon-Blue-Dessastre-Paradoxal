"""Index the signed Stow-on-Side and Ballonlea exterior roles, all gates held."""
from hashlib import sha256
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
IDX="Data/MapInfos.rxdata";TS="Data/Tilesets.rxdata"
SPEC={
 7006:("stow_on_side","Stow-on-Side","17-stow-on-side-v3",53,35,
       "8b4204a78b3172ed267d419c050d8db48e751df9","4e4803028fe14d4281a75271d69053d260cd0c7f5ec34ad95b8eafc2ff6700ca",
       (51,27),417,{"route6":((52,27),(51,27),6,0),"arena":((23,8),(23,9),8,46),"glimwood":((52,4),(51,4),6,71)}),
 7007:("ballonlea","Ballonlea","18-ballonlea-v3",43,35,
       "13408c8ffad753d3c33e687e3c55a13c69e0b1c5","b518f9eeb9dbfd992592147a6a38d80b79905c89c1ac2379c7188ad8697604c5",
       (18,33),137,{"glimwood":((18,34),(18,33),2,0),"arena":((30,9),(30,10),8,39)})
}
STAIR={177,181,185,188,192,196,199,203,207,211}
def ck(v,m):
    if not v:raise ValueError(m)
def sha(v):return sha256(v).hexdigest()
def enc(v):return(json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def ruled(mid,x,y,c):
    if mid==7006:
        return ((c==(204,155,108) and 14<=x<=37 and 19<=y<=29)
          or (c==(214,171,121) and (x>=37 and 23<=y<=29 or x>=23 and 3<=y<=9))
          or (c==(184,147,104) and 23<=x<=31 and y==9)
          or (c[0] in STAIR and 23<=x<=27 and 10<=y<=19))
    return ((c in ((99,83,101),(97,81,100),(112,89,110)) and y>=10 and 7<=x<=35)
          or (c==(170,121,91) and 20<=x<=26 and 15<=y<=17))
def bake(art,seed,mid):
    role,label,slug,width,height,meta_hash,png_hash,entry,num,contacts=SPEC[mid]
    src=(art/(slug+".json")).read_bytes();png=(art/(slug+".png")).read_bytes()
    j=json.loads(src);g=j["geometria"]
    ck(lab.blob(src)==meta_hash and sha(png)==png_hash==j["sha256_imagem"] and j["dimensoes_grade"]==[width,height] and
       j["apenas_geometria_visual"] and not j["integrado"] and g["doors_and_masks_unchanged"] and g["encounter_grass_patches"]==0,
       "signed city footprint changed")
    im=Image.open(io.BytesIO(png)).convert("RGBA")
    ck(im.size==(width*32,height*32) and im.getchannel("A").getextrema()==(255,255),"visual dimensions changed")
    pix=im.load()
    def wall(x,y):
        a=x*32+16;b=y*32+16
        return any(l<=a<l+w and t<=b<t+h for (l,t),(w,h) in
                   ((p["position"],p["size"]) for p in g["placements"]))
    reachable={(x,y) for y in range(1,height-1) for x in range(1,width-1) if
         not wall(x,y) and ruled(mid,x,y,pix[x*32+16,y*32+16][:3])}
    ck(entry in reachable,"unproven entry in signed city")
    walk=lab.distances(entry,reachable)
    ck(len(walk)==num and all(cap not in walk and walk.get(stand)==steps for cap,stand,_,steps in contacts.values()),
       "incorrect painted town route or public threshold")
    if mid==7006:
        ck((walk.get((25,19)),walk.get((25,10)))==(34,43),"approved stair approach not traversed")
    else:
        ck((walk.get((20,16)),walk.get((26,16)))==(23,29) and all((x,16) in walk for x in range(20,27)),
           "bridge cannot be walked or relies on river")
    floor=set(walk)
    flags=[[15]*width for _ in range(height)]
    for x,y in floor:
        flags[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in floor)
    name="QA_Galar_Middle_"+role
    _,template,tables=lab.donor_interior(seed)
    original,ts,atlas=lab.layer.materialize(visual.render_layers(im,floor,set(),width,height),flags,set(),template,tables,1,name)
    old=native.loads(original).attrs
    for cap,stand,face,_ in contacts.values():
        check_cell(original,ts,cap,stand,face)
    ck(not old["@events"] and not old["@encounter_list"],"unsigned events preexist")
    actions={}
    for eid,(key,(cap,stand,face,_)) in enumerate(contacts.items(),1):
        witness=pages.action(eid,*cap,("GALAR_MIDDLE_TOWN_HELD_"+role+"_"+key).upper(),[
          pages.cmd(355,0,f"BlueGalarMiddleTownsHeld.offer(:{role},:{key},self) if defined?(BlueGalarMiddleTownsHeld)".encode()),
          pages.cmd(0,0)])
        actions[eid]=witness
    raw=pages.mount_only_pages(original,actions)
    map_=native.loads(raw);d=map_.attrs
    dims,tiles=native.table_values(d["@data"])
    masks=native.table_values(ts.attrs["@passages"])[1]
    terrain=native.table_values(ts.attrs["@terrain_tags"])[1]
    ck(dims==(3,width,height,3) and d["@events"]==actions and all(d[k]==v for k,v in old.items() if k!="@events") and
       all(masks[q]&15==flags[(i//width)%height][i%width] and terrain[q]!=10 for i,q in enumerate(tiles) if q),
       "authored paths or native cells did not round-trip")
    for a in d["@events"].values():
        page,=a.attrs["@pages"]
        ck(page.attrs["@trigger"]==0 and [x.attrs["@code"] for x in page.attrs["@list"]]==[355,0],"active event or warp appeared")
    return map_,ts,lab.visual.png(atlas),name,label,{"entry":entry,"floor":num,"contacts":contacts,
           "action_ids":sorted(actions),"art_sha256":png_hash,"prior_mission_and_connections_required":True}
def stage(world,art,seed,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
       q.resolve().parent==tmp and not q.is_symlink() for q in (world,seed,out)), "fresh hosted stage only")
    prior=(world/"receipt.json").read_bytes();w=json.loads(prior)
    ck(w["maps"]==47 and w["rose_reception"]==7037 and w["cup_story_parties"]==14 and
       w["late_gym_parties"]==w["midgame_parties"]==4 and not any(w[x] for x in
       ("native","installer","monorail_open","active_bindings","launch_permitted")),"typed Rose world not established")
    claims=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    for mid,(role,*_) in SPEC.items():
        q=claims["galar:swsh:"+role]
        ck((q["id"],q["owner"],q["state"])==(mid,"galar","reserved"),"town not reserved in proper scope")
    old={k:load_checked(world,k,h) for k,h in w["files"].items()}
    files=old.copy();idx=native.loads(files[IDX]);tiles=native.loads(files[TS]);oi=idx.copy();ot=tiles[:]
    ids=set(SPEC);ck(not ids&idx.keys() and not any(ids&{a[0],a[3]} for a in native.loads(files["Data/map_connections.dat"])),
       "city role already mounted or found in map connections")
    for n,body in old.items():
        if not re.fullmatch(r"Data/Map\d+\.rxdata",n):continue
        for event in native.loads(body).attrs["@events"].values():
            for page in event.attrs["@pages"]:
                for command in page.attrs["@list"]:
                    c=command.attrs
                    if c["@code"]==201 and c["@parameters"][0]==0:
                        ck(c["@parameters"][1] not in ids,"pre-existing unsealed town transfer")
    report={};news=set();order=max(a.attrs["@order"] for a in idx.values())
    for mid in SPEC:
        map_,role,atlas,name,label,proof=bake(art,seed,mid)
        mp=f"Data/Map{mid}.rxdata";ap="Graphics/Tilesets/"+name+".png"
        ck(mp not in files and ap not in files and all(not s or s.attrs["@tileset_name"]!=name.encode() for s in tiles),
           "would override assets or tileset")
        role.attrs["@id"]=map_.attrs["@tileset_id"]=len(tiles);tiles.append(role)
        order+=1;idx[mid]=native.obj("RPG::MapInfo",name=label.encode(),parent_id=0,
                   order=order,expanded=False,scroll_x=0,scroll_y=0)
        files[mp]=native.serialize(map_,extra_classes=pages.RULES);files[ap]=atlas
        report[mid]={**proof,"native_format_sha256":sha(files[mp]),"atlas_sha256":sha(atlas)};news.update((mp,ap))
    files[IDX]=native.serialize(idx);files[TS]=native.serialize(tiles)
    ck(sum(bool(re.fullmatch(r"Data/Map\d+\.rxdata",k)) for k in files)==49 and set(files)-set(old)==news and
       {k for k,b in old.items() if files[k]!=b}=={IDX,TS} and native.loads(files[TS])[:len(ot)]==ot and
       {k:v for k,v in native.loads(files[IDX]).items() if k not in ids}==oi,"changed any prior 47 maps or unrelated assets")
    out.mkdir()
    for k,b in files.items():
        p=out/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    (out/"receipt.json").write_bytes(enc({"maps":49,"old_maps_unchanged":47,"parent":sha(prior),"towns":report,
       "held_actions":5,"native":False,"installer":False,"launch_permitted":False,"active_bindings":False,
       "actual_transfers":0,"rose_reception":7037,"cup_story_parties":14,"late_gym_parties":4,"midgame_parties":4,
       "eric_parties":w.get("eric_parties",0),"monorail_open":False,"blocked_viaduct_maps":w["blocked_viaduct_maps"],
       "glimwood_native_id_unbound":True,"stow_and_ballonlea_arena_ids_unassigned":True,
       "files":{k:sha(b) for k,b in sorted(files.items())}}))
    print("MAPID_GALAR_G04_G05_TWO_TOWNS_IN_49_MAP_SOURCE_OK maps=49 previous_unchanged=47 stow=7006 ballonlea=7007 held_actions=5 transfers=0 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
