"""Open the approved Apple/Wistful/Paradise path and seal the third photo behind a real win."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess

from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES,event_page
from mount_approved_cabo_poco_path import ROOT,RubyData
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import serialize
from stage_approved_cove_descent import actor,samples
from stage_approved_farewell_gate import command
from stage_approved_kitakami_signs import PATH,GRASS,TALL,route
from stage_approved_opening_art import child,require

APPLE,FIELDS,PARADISE=8065,8066,8069
EARTH={(131,166,94),(115,157,101),(139,175,102),(168,156,137),(229,218,192),(197,183,162),
       (165,154,132),(184,172,149),(189,176,156),(179,161,138),(163,167,160)}
SITES={
 APPLE:("apple_hills","44-apple-hills",(1,44,8,27),(16,22),25,[(22,11),(44,14)]),
 FIELDS:("wistful_fields","48-wistful-fields",(11,65,4,98),(58,95),208,[(15,72)]),
 PARADISE:("paradise_barrens","51-paradise-barrens",(11,49,28,61),(15,58),70,[(28,28)]),
}
BIND={
 "to_fields":(APPLE,(1,22),(2,22),"Apple Hills toward Wistful Fields",(FIELDS,58,95,4)),
 "from_fields":(FIELDS,(59,95),(58,95),"Wistful Fields toward Apple Hills",(APPLE,2,22,6)),
 "to_paradise":(FIELDS,(22,4),(22,5),"Wistful Fields toward Paradise Barrens",(PARADISE,15,58,8)),
 "from_paradise":(PARADISE,(15,59),(15,58),"Paradise Barrens toward Wistful Fields",(FIELDS,22,5,2)),
 "kieran":(PARADISE,(32,30),(32,31),"Kieran at the final Kitakami sign",None),
 "photo":(PARADISE,(34,31),(33,31),"Third sign: Paradise Barrens",None),
}

def stage(base,archive,out):
    base,archive=(n.resolve(strict=True) for n in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Fresh path output required")
    lead=json.loads(child(base,"kitakami-festival-source.json").read_bytes())
    require(len(lead["events"])==8 and not lead["campaign_installed"],"Physical festival prerequisite required")
    entries=json.loads(child(archive,"index.json").read_bytes())["maps"]
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    art,maps,report,proof={}, {}, {}, []
    for mid,(owner,slug,*_) in SITES.items():
        require([k for k,v in owners.items() if v["id"]==mid]==["paldea:sv:"+owner],"Wrong central owner")
        img,meta=crop(archive,entries,f"exteriores/{slug}/mapa.png")
        m,shape,tiles=read_cells(child(base,f"Data/Map{mid}.rxdata").read_bytes())
        require(shape==tuple(meta["tiles"]),"Signed art dimensions do not match")
        art[mid]=img.convert("RGB")
        maps[mid]=(m,deepcopy(m.attrs["@events"]),shape,tiles)
    for large,small,dx,dy,count,need in [(FIELDS,APPLE,57,73,697,667),(FIELDS,PARADISE,7,-54,670,649)]:
        anchor,inset=art[large],art[small]
        pts=[(x,y) for x in range(13,inset.width,32) for y in range(19,inset.height,32)
             if 0<=x+32*dx<anchor.width and 0<=y+32*dy<anchor.height]
        n=sum(inset.getpixel((x,y))==anchor.getpixel((x+32*dx,y+32*dy)) for x,y in pts)
        require((n,len(pts))==(need,count),"Signed west-route seam drifted")
        proof.append([large,small,[dx,dy],n,len(pts)])
    for mid,(m,old_events,(w,h),cells) in maps.items():
        _,__,(l,r,t,b),start,max_add,existing_goals=SITES[mid]
        spots={(x,y) for owner,(x,y),*_ in BIND.values() if owner==mid}
        used={(ev.attrs["@x"],ev.attrs["@y"]) for ev in old_events.values()}
        targets={where for owner,_,where,*_ in BIND.values() if owner==mid}|set(existing_goals)
        require(not used&spots,"Third board overlaps earlier characters or gates")
        old={(x,y) for y in range(h) for x in range(w) if cells[y*w+x]==385}
        palette=EARTH|PATH|GRASS|TALL
        dry={(x,y) for x in range(l,r+1) for y in range(t,b+1)
             if sum(c in palette for c in samples(art[mid],(x,y)))>=27}
        preferred={loc for loc in dry if sum(c in PATH for c in samples(art[mid],loc))>=21}
        allowed=(old|dry)-spots-used
        floor=set()
        for loc in sorted(targets):
            floor|=route(allowed,start,loc,old|floor|preferred)
        reachable=connected((old|floor)-spots-used,start)
        require(targets<=reachable and len(floor-old)<=max_add,"Missing through route or too broad collision change")
        for x,y in floor-old:
            i=y*w+x
            require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"Drawn path changes a prior plane")
            cells[i]=385
        m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))

        excluded=spots|targets|used
        habitat=sorted(loc for loc in floor-old if min(abs(loc[0]-gx)+abs(loc[1]-gy)
                    for gx,gy in excluded)>=2)
        palettes={"tall_grass":TALL,"dry_road":PATH,"dry_grass":GRASS|{(131,166,94),(115,157,101),(139,175,102)},
                  "dry_rock":EARTH-{(131,166,94),(115,157,101),(139,175,102)}}
        classified={k:[] for k in list(palettes)+["mixed_dry"]}
        for loc in habitat:
            obs=samples(art[mid],loc)
            name=next((key for key,group in palettes.items() if sum(c in group for c in obs)>=27),"mixed_dry")
            classified[name].append(loc)
        require(sum(map(len,classified.values()))==len(habitat),"Habitat classification count changed")
        report[mid]={"added":len(floor-old),"free":reachable,"dry_habitat_candidate_cells":habitat,
                     "classifications":classified,"exclude":sorted(excluded),
                     "visual_art_id":{"8065":"44","8066":"48","8069":"51"}[str(mid)]}
    rows={}
    for kind,(mid,xy,stance,label,dest) in BIND.items():
        title=f"Paldea: {label} [QA]"
        require(abs(xy[0]-stance[0])+abs(xy[1]-stance[1])==1,"Story stance invalid")
        if dest:
            to,x,y,face=dest
            require((x,y) in report[to]["free"],"Unsafe destination")
            p=event_page(warp=(to,x,y))
            guard=f"PaldeaKitakamiFinalSign.pass?(@event_id,get_character(0),:{kind})"
            p.attrs["@list"]=[command(*line) for line in [
                (111,0,[12,guard.encode("ascii")]),(201,1,[0,to,x,y,face,0]),(412,0,[]),(0,0,[])]]
        else:
            call="battle_here(@event_id,get_character(0))" if kind=="kieran" else "story(@event_id,get_character(0),:photo)"
            sprite="PaldeaQAKieran" if kind=="kieran" else "PaldeaQAKitakamiSign"
            p=event_page(sprite=sprite,script="PaldeaKitakamiFinalSign."+call)
        require(p.attrs["@trigger"]==0 and not p.attrs["@through"],"Not an action event")
        eid=actor(maps[mid][0].attrs["@events"],xy,title.encode("ascii"),[p])
        rows[kind]={"mapid":mid,"id":eid,"stance":stance,"title":title,"at":xy,"destination":dest}
    shutil.copytree(base,out)
    for mid,(m,prior,shape,cells) in maps.items():
        raw=serialize(m,EVENT_CLASSES)
        native,shape2,after=read_cells(raw)
        require(native==m and shape2==shape and after==cells and all(native.attrs["@events"][k]==v
                for k,v in prior.items()),"An existing event was replaced")
        (out/f"Data/Map{mid}.rxdata").write_bytes(raw)
        report[mid].pop("free")
        report[mid]["map_sha256"]=sha256(raw).hexdigest()
    before=child(base,"paldea-opening-starter.rb").read_text(encoding="utf-8")
    require("module PaldeaKitakamiFestival\n" in before and "module PaldeaKitakamiFinalSign\n" not in before,
            "Missing festival story dependency")
    table="BLUE_PALDEA_KITAKAMI_FINAL_SIGN={\n"+",\n".join(f'  {key}:[{r["mapid"]},{json.dumps(r["stance"])}.freeze,'
           f'{json.dumps(r["title"])}.freeze].freeze' for key,r in rows.items())+"\n}.freeze\n"
    story=out/"paldea-opening-starter.rb"
    story.write_text(before+"\n"+table+(ROOT/"qa/paldea_campaign/paldea_kitakami_final_sign.rb").read_text(encoding="utf-8"),
                     encoding="utf-8")
    subprocess.run(["ruby","-c",str(story)],check=True)
    require(all(p.read_bytes()==(out/"Data"/p.name).read_bytes() for p in (base/"Data").iterdir()
                if p.name not in {f"Map{mid}.rxdata" for mid in maps}),"Unrelated data changed")
    (out/"kitakami-final-sign-source.json").write_text(json.dumps({"portal_alignment":proof,"bindings":rows,"maps":report,
        "requires_mask_handed_in":True,"crystal_pool_open":False,"campaign_installed":False,
        "engine_tested":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_KITAKAMI_FINAL_SIGN_STATIC_OK",len(rows),[(k,v["added"]) for k,v in report.items()])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","archive","out"): p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
