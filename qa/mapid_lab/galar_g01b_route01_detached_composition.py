"""Assemble a detached Map7011 package from the reviewed three-map role, no game launch."""
import hashlib,json,os,re,sys
from pathlib import Path
import galar_postwick_pilot as ctx
import galar_g02_sonia_native_pages as pages
from galar_g03_first_mine_materialize import flags,dry_visual_actor

BASE="6b1aea56d138cc79dc30d2e4f5e50639ca12bc5fa1f247a45eac01e4c0144e07"
ROLE="fdca4ef667c4db9cec85ea57a815d530b3404a1f44a34eee81f451d7c0f3360c"
A={
 7261:((21,20),"GALAR_R01_POTION_SOUTH","Object ball",":south_potion"),
 7262:((25,12),"GALAR_R01_PARALYZE_HEAL_EAST","Object ball",":east_paralyze_heal"),
 7263:((13,16),"GALAR_R01_WOOLOO_7263","Followers/WOOLOO",None),
 7264:((14,16),"GALAR_R01_WOOLOO_7264","Followers/WOOLOO","wooloo"),
 7265:((15,16),"GALAR_R01_WOOLOO_7265","Followers/WOOLOO",None)}
NEAR=((1,0),(-1,0),(0,1),(0,-1))
HIDDEN=(("SKWOVET",40,2,5),("BLIPBUG",30,2,5),("CATERPIE",15,2,5),
        ("GRUBBIN",10,2,5),("HOOTHOOT",5,2,5))

def sha(data):return hashlib.sha256(data).hexdigest()

def build(role_group,out):
    ctx.check(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and
        out.parent.is_dir() and not out.resolve().is_relative_to(ctx.ROOT),"isolated scratch required")
    body=(role_group/"Data"/"Map7011.rxdata").read_bytes()
    rb=(role_group/"Data"/"Tilesets.rxdata").read_bytes()
    role=ctx.loads(rb)[2]
    ctx.check(sha(body)==BASE and sha(ctx.serialize(role))==ROLE and
        role.attrs["@tileset_name"]==b"QA_Galar_Peer_7011","mismatched native Map7011 role")
    initial=ctx.loads(body).attrs
    ctx.check([initial["@width"],initial["@height"],initial["@tileset_id"]]==[30,26,2] and
        not initial["@events"] and not initial["@encounter_list"],"base is already modified")
    proof=json.loads((role_group/"fixture-input.json").read_bytes())
    known={tuple(p) for p in proof["grass"]}
    game_flags=flags(body,role)
    actual={key for key,values in game_flags.items() if any(tag==10 for _,tag in values)}
    ctx.check(known==actual and len(actual)==42,"stock TallGrass cells differ from approved mask")
    pending=set(actual)
    sizes=[]
    while pending:
        visits=[pending.pop()]
        for x,y in visits:
            for dx,dy in NEAR:
                n=(x+dx,y+dy)
                if n in pending:
                    pending.remove(n);visits.append(n)
        sizes.append(len(visits))
    ctx.check(sorted(sizes)==[8,10,11,13],"unexpected grass polygons")
    ctx.check(dry_visual_actor(body,role,(21,20),(21,19),2) and
        dry_visual_actor(body,role,(25,12),(26,12),4) and
        dry_visual_actor(body,role,(14,16),(14,15),2) and
        dry_visual_actor(body,role,(14,16),(14,17),8) and
        all(all(p!=15 and t!=10 for p,t in game_flags[xy]) for xy,_,_,_ in A.values()),
        "sprite would block an unreviewed surface")
    def make_page(eid,xy,label,graphic="",switch=None,command=None):
        flow=[pages.cmd(355,0,command.encode())] if command else []
        flow.append(pages.cmd(0,0))
        event=pages.action(eid,*xy,label,flow,graphic)
        pg=event.attrs["@pages"][0]
        pg.attrs["@direction_fix"]=True
        pg.attrs["@through"]=not graphic
        if switch:
            pg.attrs["@condition"].attrs["@self_switch_valid"]=True
            pg.attrs["@condition"].attrs["@self_switch_ch"]=switch.encode()
        return event,pg

    events={}
    for eid,(xy,label,gfx,action) in A.items():
        evt,blank=make_page(eid,xy,label)
        command=None
        if action=="wooloo":
            command="BlueGalarRoute01NativePages.wooloo!(self)"
        elif action:
            command=f"BlueGalarRoute01NativePages.pickup!({action}, self)"
        _,shown=make_page(eid,xy,label,gfx,"A",command)
        evt.attrs["@pages"]=[blank,shown]
        if eid in (7261,7262):
            _,gone=make_page(eid,xy,label,"","B")
            evt.attrs["@pages"].append(gone)
        events[eid]=evt
    mounted=pages.mount_only_pages(body,events)
    after=ctx.loads(mounted).attrs
    ctx.check(set(after["@events"])==set(A) and after["@data"]==initial["@data"] and
        len(after["@events"][7261].attrs["@pages"])==3 and len(after["@events"][7264].attrs["@pages"])==2,
        "edited protected geometry or lost the native event gate")
    root=Path(__file__).resolve().parents[2]
    pbs=(root/"qa/mapid_lab/galar_route01_pbs/encounters_galar_route01_hidden.txt").read_bytes()
    data=pbs.decode("utf8")
    rows=tuple((s,int(w),int(lo),int(hi)) for w,s,lo,hi in re.findall(r"^\s*([0-9]+),([A-Z]+),([0-9]+),([0-9]+)$",data,re.M))
    ctx.check("[7011,0]" in data and "Land" in data.splitlines() and rows==HIDDEN,
              "Galar-only Land data no longer agrees with authored series")
    parts={}
    for name in ("GalarRoute1EncounterSource","GalarRoute1EncounterNativeBinding","GalarRoute1VisibleRuntime",
                 "GalarRoute1VisibleBattle","GalarRoute1VisibleActors","GalarRoute1SpriteHost",
                 "GalarRoute1VisiblePopulation","GalarRoute1InstallBoundary","GalarRoute1FieldSheetBinding",
                 "GalarWedgehurstChapter"):
        parts[name]=sha((root/"scripts/regions"/(name+".rb")).read_bytes())
    out.mkdir()
    (out/"Map7011.rxdata").write_bytes(mounted)
    (out/"encounters_galar_route01_hidden.txt").write_bytes(pbs)
    (out/"receipt.json").write_text(json.dumps({"approved_map_base_sha256":BASE,"role_sha256":ROLE,
        "with_story_events_sha256":sha(mounted),"events":sorted(events),"route_1_grass":sorted(actual),
        "grass_component_sizes":sorted(sizes),"land_pbs_sha256":sha(pbs),"source_bundle":parts,
        "native":False,"installer":False,"normal_save":False,"build_has_compiled_encounter_catalog":False},
        sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G01B_ROUTE1_DETACHED_COMPOSITION_OK map=7011 events=5 grass=42 native=false installer=false")

if __name__=="__main__":
    build(*map(Path,sys.argv[1:]))
