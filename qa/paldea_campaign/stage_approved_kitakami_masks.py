"""Bind the returned mask, clue keepers, and three physical Loyal Pokémon hunt sites."""
import argparse
from copy import deepcopy
from hashlib import sha1,sha256
import json
from itertools import product
from pathlib import Path
import shutil
import struct
import subprocess
from PIL import Image

from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES,event_page
from mount_approved_cabo_poco_path import ROOT,RubyData
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import serialize
from stage_approved_cove_descent import actor,samples
from stage_approved_kitakami_signs import PATH,GRASS,TALL,route
from stage_approved_kitakami_den import EARTH as ONI_EARTH,CAVERN
from stage_approved_kitakami_final_sign import EARTH as WEST_EARTH
from stage_approved_opening_art import child,require

TOWN,FIELDS,BARRENS,ONI,DEN=8063,8066,8069,8076,8078
SPRITES={
 "OKIDOGI":"d39786523fe091d133ebd09d3f242f57cb674654",
 "MUNKIDORI":"a75c7043640b04bfd34194176b28fe9a9f98e0c5",
 "FEZANDIPITI":"7b7d5eb590b6f6e4d549233b593e8c7238d2339d",
 "OGERPON":"124cbdda5f58e1a2740f5551e31f2e6b2a3f472d",
}
MAPS={
 TOWN:("exteriores/43-mossui-town/mapa.png",(3,22,12,20),(15,18),PATH|GRASS|{(178,173,160),(211,208,189),(172,175,176)},25),
 FIELDS:("exteriores/48-wistful-fields/mapa.png",(12,65,70,108),(15,72),PATH|GRASS|TALL|WEST_EARTH,116),
 BARRENS:("exteriores/51-paradise-barrens/mapa.png",(9,51,10,41),(28,28),PATH|GRASS|WEST_EARTH,60),
 ONI:("exteriores/55-oni-mountain/mapa.png",(93,115,47,76),(105,73),ONI_EARTH,95),
 DEN:("cavernas/c002-dreaded-den/mapa.png",(8,12,7,14),(10,13),CAVERN,5),
}
ACTORS={
 "raid":(ONI,(96,51),(96,50),"Munkidori outside the Dreaded Den","PaldeaQALoyalMUNKIDORI"),
 "ogerpon":(DEN,(11,8),(11,9),"Ogerpon at home in the Dreaded Den","PaldeaQALoyalOGERPON"),
 "clue_water":(TOWN,(9,16),(10,16),"Mossui witness near the west lane","PaldeaQAMossuiCaretaker"),
 "clue_west":(TOWN,(11,17),(12,17),"Mossui witness near the Community Center","PaldeaQAMaskMaker"),
 "clue_peak":(TOWN,(21,18),(20,18),"Mossui witness by the east bridge","PaldeaQAKieran"),
 "okidogi":(BARRENS,(18,17),(18,18),"Okidogi in Paradise Barrens","PaldeaQALoyalOKIDOGI"),
 "munkidori":(FIELDS,(19,101),(18,101),"Munkidori by Wisteria Pond","PaldeaQALoyalMUNKIDORI"),
 "flee":(ONI,(106,66),(107,66),"Fezandipiti takes wing in Oni Mountain","PaldeaQALoyalFEZANDIPITI"),
 "fezandipiti":(ONI,(112,61),(113,61),"Fezandipiti on the eastern Oni Mountain trail","PaldeaQALoyalFEZANDIPITI"),
}

# These are alternate signed frontages for the same three Mossui witnesses.
# Their old interaction stances remain fixed; only the blocking actor tile may move.
TOWN_WITNESSES={
 "clue_water":((9,16),(10,15),(11,16),(10,17)),
 "clue_west":((11,17),(12,18),(12,16),(13,17)),
 "clue_peak":((21,18),(20,19),(20,17),(19,18)),
}
TOWN_EXISTING={(15,16),(16,18),(2,12),(25,16),(4,8),(3,10)}


def town_witnesses(old,safe,blocked,start,stances,cap):
    baseline=connected(old-blocked,start)
    require(TOWN_EXISTING<=baseline,"Mossui approach was broken before the mask witnesses")
    options=[]
    for rank,pair in enumerate(product(*TOWN_WITNESSES.values())):
        sites=set(pair)
        if len(sites)!=len(pair) or sites&(blocked|stances|TOWN_EXISTING|{start}) or not sites<=safe:
            continue
        permitted=(old|safe)-blocked-sites
        floor=set()
        try:
            for xy in sorted(stances|TOWN_EXISTING):
                if xy not in connected((old|floor)-blocked-sites,start):
                    floor|=route(permitted,start,xy,old|floor)
        except RuntimeError:
            continue
        active=connected((old|floor)-blocked-sites,start)
        if active>=(baseline-sites)|stances and len(floor-old)<=cap:
            options.append((len(floor-old),len(sites&old),rank,pair,floor))
    require(bool(options),"No signed witness placements preserve Mossui's previous routes")
    _,_,_,pair,floor=min(options)
    return dict(zip(TOWN_WITNESSES,pair)),floor


def stage(base,archive,artifacts,out):
    base,archive,artifacts=(p.resolve(strict=True) for p in (base,archive,artifacts))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Fresh QA destination required")
    lead=json.loads(child(base,"kitakami-revival-source.json").read_bytes())
    require(lead["memorial_awakens"] and not lead["campaign_installed"],"Loyal Three revival prerequisite missing")
    west=json.loads(child(base,"kitakami-final-sign-source.json").read_bytes())
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    data,maps,bind={}, {}, {}
    actors=dict(ACTORS)
    for mid,(file,(l,r,t,b),start,palette,cap) in MAPS.items():
        img,meta=crop(archive,idx,file)
        img=img.convert("RGB")
        m,(w,h),cells=read_cells(child(base,f"Data/Map{mid}.rxdata").read_bytes())
        require((w,h)==tuple(meta["tiles"]) or (mid==TOWN and (w,h)==(60,32) and tuple(meta["tiles"])==(30,32)),
                "Approved mask-hunt map shape changed")
        was=deepcopy(m.attrs["@events"])
        old={(x,y) for y in range(h) for x in range(w) if cells[y*w+x]==385}
        blocked={(ev.attrs["@x"],ev.attrs["@y"]) for ev in was.values()}
        sites={loc for mp,loc,*_ in ACTORS.values() if mp==mid}
        new_stances={loc for mp,_,loc,*_ in ACTORS.values() if mp==mid}
        require(not sites&blocked,"Loyal Three or a witness overlaps a prior scene")
        safe={(x,y) for x in range(l,r+1) for y in range(t,b+1)
             if sum(c in palette for c in samples(img,(x,y)))>=27}
        if mid==TOWN:
            positions,floor=town_witnesses(old,safe,blocked,start,new_stances,cap)
            for key,point in positions.items():
                owner,_,*rest=actors[key]
                actors[key]=(owner,point,*rest)
            sites=set(positions.values())
        else:
            floor=set()
            for xy in sorted(new_stances):
                floor|=route((old|safe)-blocked-sites,start,xy,old|floor)
        active=connected((old|floor)-blocked-sites,start)
        require(new_stances<=active and len(floor-old)<=cap,"No bounded signed ground for mask hunt")
        if mid==ONI:
            require({(105,73),(95,49),(97,49),(62,51)}<=active,"Raid blocks Den/summit routes")
        if mid==DEN:
            require({(10,13),(10,9)}<=active,"Ogerpon blocks the original Den")
        if mid in (FIELDS,BARRENS):
            expected={(58,95),(22,5)} if mid==FIELDS else {(15,58),(32,31),(33,31)}
            require(expected<=active,"Boss prevents access to prior signed path")
        for x,y in floor-old:
            i=y*w+x
            require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"An existing map plane would change")
            cells[i]=385
        m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))
        maps[mid]=(m,(w,h),cells,was)
        picks=[]
        if str(mid) in west["maps"]:
            picks=list(map(tuple,west["maps"][str(mid)]["dry_habitat_candidate_cells"]))
        exclusions=blocked|sites|new_stances
        if str(mid) in west["maps"]:
            exclusions|=set(map(tuple,west["maps"][str(mid)]["exclude"]))
        filtered=sorted(xy for xy in set(picks)|(floor-old)
                        if xy in active and all(abs(xy[0]-gx)+abs(xy[1]-gy)>=2 for gx,gy in exclusions))
        groups={"dry_road":[],"dry_grass":[],"tall_grass":[],"dry_rock":[],"mixed_dry":[]}
        palettes={"dry_road":PATH,"dry_grass":GRASS|{(131,166,94),(115,157,101),(139,175,102)},
                  "tall_grass":TALL,"dry_rock":WEST_EARTH-{(131,166,94),(115,157,101),(139,175,102)}}
        for pt in filtered:
            colors=samples(img,pt)
            row=next((k for k,allowed in palettes.items() if sum(c in allowed for c in colors)>=27),"mixed_dry")
            groups[row].append(pt)
        data[mid]={"added":len(floor-old),"exclude":sorted(exclusions),
                   "classifications":groups,"dry_habitat_candidate_cells":filtered}
    for kind,(mid,xy,stance,label,sprite) in actors.items():
        title="Paldea: "+label+" [QA]"
        require(abs(xy[0]-stance[0])+abs(xy[1]-stance[1])==1,"Unusable event stance")
        p=event_page(sprite=sprite,script=f"PaldeaKitakamiMasks.on_act(@event_id,get_character(0),:{kind})")
        require(p.attrs["@trigger"]==0 and not p.attrs["@through"],"Expected an action-only scene")
        eid=actor(maps[mid][0].attrs["@events"],xy,title.encode("ascii"),[p])
        bind[kind]={"mapid":mid,"id":eid,"pos":xy,"stance":stance,"label":title}
    shutil.copytree(base,out)
    for name,oid in SPRITES.items():
        raw=child(artifacts,name+".png").read_bytes()
        require(sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==oid,"Unauthenticated donor sprite")
        with Image.open(artifacts/(name+".png")) as opened:
            require(opened.width%4==0 and opened.height%4==0 and opened.width<=384 and opened.height<=384,
                    "Unexpected donor character frames")
        p=out/"Graphics/Characters"/("PaldeaQALoyal"+name+".png")
        require(not p.exists(),"An earlier creature sprite would change")
        p.write_bytes(raw)
    for mid,(m,shape,cells,was) in maps.items():
        raw=serialize(m,EVENT_CLASSES)
        past,dims,grid=read_cells(raw)
        require(past==m and dims==shape and grid==cells and all(past.attrs["@events"][k]==ev for k,ev in was.items()),
                "A signed earlier actor changed")
        (out/f"Data/Map{mid}.rxdata").write_bytes(raw)
        data[mid]["map_sha256"]=sha256(raw).hexdigest()
    before=child(base,"paldea-opening-starter.rb").read_text(encoding="utf-8")
    require("module PaldeaKitakamiRevival\n" in before and "module PaldeaKitakamiMasks\n" not in before,
            "Loyal Three runtime prerequisites absent")
    stable="BLUE_PALDEA_KITAKAMI_MASKS={\n"+",\n".join(f'  {kind}:[{r["mapid"]},{json.dumps(r["stance"])}.freeze,'
          f'{json.dumps(r["label"])}.freeze].freeze' for kind,r in bind.items())+"\n}.freeze\n"
    script=out/"paldea-opening-starter.rb"
    script.write_text(before+"\n"+stable+
                     (ROOT/"qa/paldea_campaign/paldea_kitakami_masks.rb").read_text(encoding="utf-8"),encoding="utf-8")
    subprocess.run(["ruby","-c",str(script)],check=True)
    require(all(p.read_bytes()==(out/"Data"/p.name).read_bytes() for p in (base/"Data").iterdir()
                if p.name not in {f"Map{mid}.rxdata" for mid in maps}),"Unrelated data changed")
    (out/"kitakami-mask-hunt-source.json").write_text(json.dumps({"bindings":bind,"maps":data,"original_sprite_blobs":SPRITES,
        "native_boss_wins":True,"separate_optional_loyal_three_catches":False,"ogerpon_final_battle":False,
        "campaign_installed":False,"engine_tested":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_KITAKAMI_MASK_HUNTS_STATIC_OK",len(bind),[(mid,r["added"]) for mid,r in data.items()])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","archive","artifacts","out"): p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.artifacts,a.out)
