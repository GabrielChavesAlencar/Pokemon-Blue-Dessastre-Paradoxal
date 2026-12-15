"""Index the signed Circhester and Spikemuth exterior roles, all gates held."""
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
 7008:("circhester","Circhester","19-circhester-v3",59,43,
       "d37b2198ab87818969a1af2f8036e7e0256d74ed","94c65630e13714a536be6b106b65eedbc9901c0f7e289cda90a0d772f6c768e6",
       (22,41),478,{"route8":((22,42),(22,41),2,0),"route9":((58,36),(57,36),6,48),
                    "arena":((32,7),(32,8),8,63),"hotel_west":((24,23),(24,24),8,19),
                    "hotel_east":((40,23),(40,24),8,35)}),
 7009:("spikemuth","Spikemuth","20-spikemuth-v3",77,26,
       "d1167d8b6839edb2e06549ba1162b226819ff068","62aa4a84fa94b63fbcaee3fa89fb124db7cb1fecd9188b1ae1eafd31114571bc",
       (1,15),492,{"outer_spikemuth":((0,15),(1,15),4,0),"piers_stage":((71,14),(70,14),6,70)})
}
def ck(v,m):
    if not v:raise ValueError(m)
def sha(v):return sha256(v).hexdigest()
def enc(v):return(json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def ruled(mid,x,y,c):
    if mid==7008:
        # Circhester public street, rim and stone stairs are distinct palettes.
        # Never accept the pool, fountain or snow as an alternative ground path.
        return ((17<=x<=44 and 24<=y<=32 and c in ((173,162,166),(149,139,143)) and (x-30.5)**2+(y-28)**2>4)
          or (c in ((139,142,153),(110,120,136),(120,122,132)) and
              (19<=x<=30 and 32<=y<=41 or 27<=x<=33 and 18<=y<=24))
          or (c in ((158,146,156),(119,119,133)) and x>=33 and 32<=y<=38)
          or (c in ((170,165,163),(143,155,170)) and 24<=x<=42 and 7<=y<=17)
          or (c in ((147,149,158),(155,157,166),(163,165,174),(170,173,183)) and 38<=x<=40 and 15<=y<=18))
    # Spikemuth's main pavement and northern bypass connect to the stage apron.
    # The raised red platform interior is not a through-floor.
    return ((x<=60 and 12<=y<=18 and c in ((107,87,99),(92,75,85)))
           or (50<=x<=59 and 11<=y<=15 and c in ((119,100,117),(77,62,81)))
           or (61<=x<=75 and 9<=y<=19 and c in ((81,70,85),(120,101,117),(103,87,101))))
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
    reachable-={cap for cap,_,_,_ in contacts.values()}
    ck(entry in reachable,"unproven entry in signed city")
    walk=lab.distances(entry,reachable)
    ck(len(walk)==num and all(cap not in walk and walk.get(stand)==steps for cap,stand,_,steps in contacts.values()),
       "incorrect painted town route or public threshold")
    if mid==7008:
        ck((walk.get((37,17)),walk.get((39,17)),walk.get((41,17)),walk.get((42,10)))==(39,41,43,51) and
           (34,12) not in walk and (31,28) not in walk,"bath stairs and rim must not cut illegally through water")
    else:
        ck((walk.get((52,11)),walk.get((61,15)))==(55,60) and (72,14) not in walk,
           "Spikemuth bypass or stage boundary altered")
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
    ck(w["maps"]==49 and w["rose_reception"]==7037 and w["cup_story_parties"]==14 and
       w["late_gym_parties"]==w["midgame_parties"]==4 and set(w["towns"])=={"7006","7007"} and not any(w[x] for x in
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
    ck(sum(bool(re.fullmatch(r"Data/Map\d+\.rxdata",k)) for k in files)==51 and set(files)-set(old)==news and
       {k for k,b in old.items() if files[k]!=b}=={IDX,TS} and native.loads(files[TS])[:len(ot)]==ot and
       {k:v for k,v in native.loads(files[IDX]).items() if k not in ids}==oi,"changed any prior 49 maps or unrelated assets")
    out.mkdir()
    for k,b in files.items():
        p=out/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    (out/"receipt.json").write_bytes(enc({"maps":51,"old_maps_unchanged":49,"parent":sha(prior),"towns":report,
       "held_actions":7,"native":False,"installer":False,"launch_permitted":False,"active_bindings":False,
       "actual_transfers":0,"rose_reception":7037,"cup_story_parties":14,"late_gym_parties":4,"midgame_parties":4,
       "eric_parties":w.get("eric_parties",0),"monorail_open":False,"blocked_viaduct_maps":w["blocked_viaduct_maps"],
       "retained_midtowns":w["towns"],"route8_route9_and_tunnel_unbound":True,"circhester_variants_and_spikemuth_stage_unassigned":True,
       "files":{k:sha(b) for k,b in sorted(files.items())}}))
    print("MAPID_GALAR_G05_CIRCHESTER_SPIKEMUTH_IN_51_MAP_SOURCE_OK maps=51 previous_unchanged=49 circhester=7008 spikemuth=7009 held_actions=7 transfers=0 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
