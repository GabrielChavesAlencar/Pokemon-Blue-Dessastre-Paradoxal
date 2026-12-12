"""Detached source diagnosis: approved Route 2 V3 and the Wedgehurst Action pair.

A geometry/witness preflight, not Map7012 production data. Flattened approved
scene pixels are never emitted as a game tileset or used as a donor.
"""
from pathlib import Path
from collections import Counter
import io
import json
import sys
from PIL import Image
import numpy as np

import galar_g02_wedgehurst_lab_stage as lab
import galar_postwick_pilot as gon
import galar_postwick_v3_route1_pair as core
import galar_approved_opening_b01 as art
import galar_wedgehurst_v1_opening_trio as town

ROUTE, TOWN, MAGNOLIA = 7012, 7001, 7025
ROUTE_KEY, MAGNOLIA_KEY = "galar:swsh:route_02", "galar:swsh:professor_magnolia_home"
REV = "afba0a498a201e47988aae85801aac0c7731a019"
STEM = "02-rota-02-v3"
JSON_SHA = "79c8edd8db93e18ea0e04cf743644896e2a01b6103626b7138a20ddf30c3fda1"
IMAGE_SHA = "e33426975ed3a0665591a6fdb0bc39789cbdb10739af847abd8746efd0af9cbf"
OLD_BLOB = "68d1dd13347880db5517ac38e9c11e92ae2bd160"
TOWN_ARRIVAL, TOWN_STAND, TOWN_CAP = (16,45), (54,5), (55,5)
ROUTE_STAND, ROUTE_CAP = (8,40), (8,41)
MAG_STAND, MAG_CAP = (42,12), (42,11)
COURTYARD, OLD_COURTYARD = (40,21), (42,21)
BRIDGE_POINTS = ((21,23),(24,23),(27,23))
WATER_ONLY = ((3,5),(12,9))
TREE_COLORS = ((54,119,34),(54,74,14),(113,171,63),(159,203,87),(28,132,68),
               (104,116,79),(100,80,63),(61,48,34),(61,145,87))
need = lab.need
sha = lab.sha


def registry():
    p = gon.ROOT/"qa"/"mapid_lab"
    r = json.loads((p/"extended_registry.json").read_bytes())
    c = json.loads((p/"galar_lab_candidate.json").read_bytes())
    need(r["schema"]=="blue-mapid-lab-extended-v1" and c["owner"]=="galar", "wrong registry")
    for key, mid in ((ROUTE_KEY,ROUTE),(MAGNOLIA_KEY,MAGNOLIA),("galar:swsh:wedgehurst",TOWN)):
        matching = [(k,v) for k,v in r["maps"].items() if v.get("id")==mid or k==key]
        proposed = [m for m in c["maps"] if m["id"]==mid or m["key"]==key]
        need(len(matching)==len(proposed)==1, "nonexclusive map identity")
        k,v = matching[0]
        need((k,v["id"],v["owner"],v["state"])==(key,mid,"galar","reserved"), "registry drift")
        m=proposed[0]
        need((m["key"],m["id"],m["state"])==(key,mid,"reference_only"), "candidate scope drift")


def approved(folder):
    r=(folder/f"{STEM}.json").read_bytes()
    p=(folder/f"{STEM}.png").read_bytes()
    need(sha(r)==JSON_SHA and sha(p)==IMAGE_SHA, "wrong approved Route 2 V3 hashes")
    d=json.loads(r)
    need(d["dimensoes_grade"]==[52,42] and d["sha256_imagem"]==IMAGE_SHA and d["versao_visual"]=="V3"
         and d["apenas_geometria_visual"] and not d["integrado"], "unapproved or already mounted route source")
    g=d["geometria"]
    old=g["draft_normalized"]["existing"]
    need(old["blob"]==OLD_BLOB and old["marks"]=={"wedgehurst_approach":[8,40],"stone_bridge":[24,23],"magnolia_approach":[42,12]}
         and old["sealed"]=={"wedgehurst":[8,41],"magnolia_door":[42,11]}
         and len(g["draft_normalized"]["grass"])==6 and g["whole_trees"]==56, "route anchors changed")
    original=Image.open(io.BytesIO(p)).convert("RGBA")
    need(original.size==(1664,1344), "wrong approved Route 2 dimensions")
    return d, original


def donor_matches(atlas, ref, spec):
    house=atlas.crop((0,5344,160,5472))
    need(spec["new_sprite_logical"]==[640,121,720,185] and
         spec["unchanged_door_logical"]==[680,184] and
         spec["unchanged_south_approach_logical"]==[680,185], "door art moved")
    q=np.asarray(house); a=np.asarray(ref.crop((1280,242,1440,370))); active=q[:,:,3]==255
    same=int(np.count_nonzero(np.all(q[active]==a[active],axis=1)))
    need(same==int(active.sum())==19448, "canonical Magnolia facade not grounded in source art")
    g=atlas.crop((224,0,256,32))
    need(sha(g.tobytes())=="3dd31ea45686468130d84032106e80ec905db5b4067b820706678f8b4733a039",
         "classic Kanto grass donor crop drift")
    return {"rgba_sha256":sha(house.tobytes()),"opaque_pixels_exact":same,
            "source_crop":[0,5344,160,5472],"placed_at":[1280,242]}, np.asarray(g)[:,:,:3]


def match_pines(img):
    # A single archived silhouette is a placement witness, not a sprite
    # payload. Three declared placements are unaccounted under this strict
    # visual matcher and no guessed positions are promoted.
    a=img[::2,::2]
    b=a[569:615,571:601]
    mask=np.zeros(b.shape[:2],bool)
    for c in TREE_COLORS:
        mask|=np.all(b==c,axis=-1)
    need(mask.sum()==1080 and tuple(b[1,14])==TREE_COLORS[3], "isolated pine witness drift")
    ys,xs=np.where(np.all(a==b[1,14],axis=-1))
    ys-=1; xs-=14
    valid=(ys>=0)&(ys+b.shape[0]<=a.shape[0])&(xs>=0)&(xs+b.shape[1]<=a.shape[1])
    ys,xs=ys[valid],xs[valid]
    same=np.zeros(len(ys),dtype=int)
    for y,x in np.argwhere(mask):
        same+=np.all(a[ys+y,xs+x]==b[y,x],axis=-1)
    selected=[]
    for i in sorted(range(len(same)),key=lambda i:-int(same[i])):
        if same[i]<500: break
        x,y=int(xs[i]),int(ys[i])
        if any(abs(x-xx)<6 and abs(y-yy)<6 for xx,yy,_ in selected):continue
        selected.append((x,y,int(same[i])))
    need(len(selected)==53 and all((x,y)!=(0,0) for x,y,_ in selected), "pine placement diagnostic drift")
    return selected


def dry_art_proof(img, grass):
    # An 8x8 witness near the center bounds cases where the legacy
    # 52x42 source tags mislabeled water/decorations as dry terrain.
    # These thresholds classify composed art for QA only, not live collision.
    material={}
    for y in range(1,41):
        for x in range(1,51):
            sample=img[32*y+12:32*y+20,32*x+12:32*x+20]
            r,g,b=sample.transpose(2,0,1).astype(int)
            dirt=((180<=r)&(r<=222)&(145<=g)&(g<=193)&(80<=b)&(b<=136)).sum()
            grass_exact=np.all(sample==grass[12:20,12:20],axis=-1).sum()
            bridge=(20<=x<=28 and 21<=y<=24 and ((136<=r)&(r<=168)&(129<=g)&(g<=164)&(111<=b)&(b<=142)).sum()>=36)
            if dirt>=36:material[x,y]="road"
            elif bridge:material[x,y]="bridge"
            elif grass_exact>=36:material[x,y]="kanto_grass"
    d=lab.distances(ROUTE_STAND,material.keys())
    back=lab.distances(MAG_STAND,material.keys())
    need(len(d)==351 and all(d.get(p)==n for p,n in {MAG_STAND:62,COURTYARD:51,BRIDGE_POINTS[0]:30,
            BRIDGE_POINTS[1]:33,BRIDGE_POINTS[2]:36}.items()) and back.get(ROUTE_STAND)==62,
         "exact approved non-water path failed")
    need(all(p not in d for p in (*WATER_ONLY,ROUTE_CAP,MAG_CAP,OLD_COURTYARD,(15,18),(35,16)))
         and material[WATER_ONLY[0]]=="kanto_grass" and
         all(not any((x+dx,y+dy) in d for _,dx,dy,_ in core.MASK_STEPS) for x,y in WATER_ONLY),
         "early path reached a sealed cap or later-only shore")
    samples = {f"{x},{y}":[int(v) for v in img[32*y+16,32*x+16]] for x,y in ((15,18),(35,16),OLD_COURTYARD)}
    need(samples["15,18"]==[78,149,162] and samples["35,16"]==[46,117,130], "legacy water conflicts drifted")
    return d,material,samples


def town_proof(folder, raw):
    t=art.PINS[TOWN]
    src=(folder/f"{t[0]}.json").read_bytes()
    pic=(folder/f"{t[0]}.png").read_bytes()
    need(lab.blob(src)==t[1] and sha(pic)==t[2], "wrong approved Wedgehurst source")
    layers,mask=town.render(raw)
    need(sha(core.assemble(layers).tobytes())=="b445a248f8e537d020ccc3b08ab690ff58d0c646fffea1a457d1862b9e8d4c46",
         "wedgehurst native recipe roundtrip drift")
    flags, roads=town.topology(json.loads(src)["geometria"],mask)
    d=lab.distances(TOWN_ARRIVAL,set(map(tuple,roads)))
    need(TOWN_STAND in d and TOWN_CAP not in d and flags[5][55]==15 and flags[5][54]&4,"wrong closed east threshold")
    return d[TOWN_STAND]


def action_blueprint():
    # Intentional undefined binder: these pages must not silently activate on
    # a test switch, art-only preflight, or a legacy unrelated map.
    specs=(
        ("to_route02",TOWN,7251,TOWN_CAP,TOWN_STAND,6,ROUTE,ROUTE_STAND,8),
        ("from_route02",ROUTE,7252,ROUTE_CAP,ROUTE_STAND,2,TOWN,TOWN_STAND,4),
    )
    events={}; audit={}
    for k,mid,i,cap,stand,facing,to,land,inward in specs:
        lookup={2:(0,1),4:(-1,0),6:(1,0),8:(0,-1)}
        dx,dy=lookup[facing]
        need(cap==(stand[0]+dx,stand[1]+dy), "Action needs to face its own cap")
        make=lambda code,indent,pars:gon.obj("RPG::EventCommand",code=code,indent=indent,parameters=pars)
        auth=f"defined?(BlueGalarG02Route2Access) && BlueGalarG02Route2Access.depart!(self, :{k})".encode()
        after=f"BlueGalarG02Route2Access.arrived!(self, :{k})".encode()
        params=[0,to,*land,inward,0]
        commands=[make(111,0,[12,auth]),make(201,1,params),make(355,1,[after]),
                  make(0,1,[]),make(412,0,[]),make(0,0,[])]
        cond=gon.obj("RPG::Event::Page::Condition",switch1_valid=False,switch2_valid=False,
            variable_valid=False,self_switch_valid=False,switch1_id=1,switch2_id=1,variable_id=1,
            variable_value=0,self_switch_ch=b"A")
        graph=gon.obj("RPG::Event::Page::Graphic",tile_id=0,character_name=b"",character_hue=0,
            direction=2,pattern=0,opacity=255,blend_type=0)
        move=gon.obj("RPG::MoveRoute",repeat=True,skippable=False,list=[gon.obj("RPG::MoveCommand",code=0,parameters=[])])
        page=gon.obj("RPG::Event::Page",trigger=0,condition=cond,graphic=graph,move_type=0,move_speed=3,
            move_frequency=3,move_route=move,walk_anime=True,step_anime=False,direction_fix=False,
            through=False,always_on_top=False,list=commands)
        events[mid]={i:gon.obj("RPG::Event",id=i,name=f"GALAR_G02_{k.upper()}".encode(),x=cap[0],y=cap[1],pages=[page])}
        audit[k]={"mapid":mid,"event_candidate":i,"cap":cap,"stand":stand,"facing":facing,"transfer":params}
    raw=gon.serialize(events,extra_classes=("RPG::Event","RPG::Event::Page","RPG::Event::Page::Condition",
        "RPG::Event::Page::Graphic","RPG::EventCommand","RPG::MoveCommand","RPG::MoveRoute"))
    need(gon.loads(raw)==events and list(events)==[TOWN,ROUTE],"Action page did not roundtrip")
    values=list(audit.values())
    for i,s in enumerate(values):
        p=events[s["mapid"]][s["event_candidate"]].attrs["@pages"][0]
        o=values[1-i]
        need(p.attrs["@trigger"]==0 and not p.attrs["@through"] and
             s["transfer"][1]==o["mapid"] and tuple(s["transfer"][2:4])==o["stand"] and
             s["transfer"][4]==10-o["facing"], "invalid reciprocal stand/facing")
    return raw,audit


def stage(folder, archive, out):
    registry()
    d,ref=approved(folder)
    raw,*_=core.prior.palette_inputs(archive)
    atlas=Image.open(io.BytesIO(raw)).convert("RGBA")
    arr=np.asarray(ref)[:,:,:3]
    house,grass=donor_matches(atlas,ref,d["geometria"]["visual_slot_audit"])
    paths,materials,conflicts=dry_art_proof(arr,grass)
    trees=match_pines(arr)
    tw_steps=town_proof(folder,raw)
    rx,actions=action_blueprint()
    need(not out.exists() and out.parent.is_dir() and not out.resolve().is_relative_to(gon.ROOT), "need new detached scratch")
    out.mkdir()
    (out/"unmounted-route2-action-pages.rxdata").write_bytes(rx)
    report={"schema":"galar-g02-route2-v3-source-diagnostic", "art_commit":REV, "art_sha256":IMAGE_SHA,
      "geometry_json_sha256":JSON_SHA,"old_shape_blob":OLD_BLOB,"mapids":{"route":ROUTE,"peer":TOWN,"magnolia_reservation":MAGNOLIA},
      "dims":[52,42],"approved_art":True,"normalized_geometry":True,"native_collision_proved":False,
      "layered_map_staged":False,"substitute_art":False,"blocked_layers":["uncomposited artwork / deterministic role recipe not retained",
        "route brush, railing/steps/prop occlusion and all exact tree placements not independently verified"],
      "house":house,"trees":{"declared":56,"visible_geometry_candidates":len(trees),"candidates_logical_with_opaque_match":trees},
      "grass": {"donor_id":391,"visual_components_declared":6,"mount_encounters":False},
      "approved_nonwater_art_diagnostic":{"tile_centers":len(paths),"connected_materials":dict(Counter(materials[p] for p in paths)),
        "bridge_distances":[paths[p] for p in BRIDGE_POINTS],"magnolia_stand_steps":paths[MAG_STAND],
        "revised_courtyard_steps":paths[COURTYARD],"revised_courtyard":COURTYARD,"old_cell_rgb":conflicts,
        "later_water_only_centers":WATER_ONLY,"later_water_entries_enabled":0},
      "town_steps_from_south_stand":tw_steps,"blueprint_pages_sha256":sha(rx),
      "detached_action_pages":actions,"active_exits":0,"cardinal_connections_added":0,"campaign_events":0,
      "encounters":0,"game_exe":False,"installer":False,"main_write":False}
    (out/"receipt.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print(f"MAPID_GALAR_G02_ROUTE2_SOURCE_DIAGNOSTIC_OK map=7012 dry_visual=351 town_steps={tw_steps} action_pages=2 active=0 layered_map=false native=false installer=false")


if __name__=="__main__":
    if len(sys.argv)!=4:raise SystemExit("usage: galar_g02_route2_v3_source_diagnostic.py APPROVED_DIR ORIGINAL_RAR QA_SCRATCH")
    stage(*map(Path,sys.argv[1:]))
