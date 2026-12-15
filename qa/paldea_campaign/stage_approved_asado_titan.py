"""Bind versioned Asado battles to the approved desert and Sour Herba chamber."""
import argparse, json, shutil, struct, subprocess
from pathlib import Path
from PIL import Image, ImageDraw
from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES, event_page
from mount_approved_cabo_poco_path import ROOT
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from mount_approved_sector_group import shade
from paldea_cabo_poco import RubyData, serialize
from stage_approved_artazon_road import samples
from stage_approved_cove_descent import actor
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child, require

MID=8034
DESERT="exteriores/34-deserto-asado/mapa.png"
CHAMBER="cavernas/a08-herba-acida-asado/mapa.png"
ANCHOR=(56,28)
START=(50,30)
START_ACTOR=(50,29)
CHASE=(37,29)
CHASE_ACTOR=(37,28)
MOUTH=(34,27)
MOUTH_STAND=(34,28)
CHAMBER_TRAIL=[(13,y) for y in range(14,21)]+[(14,14)]
RETURN=(13,21)
MEAL=(14,13)
SAND={(212,181,132),(208,174,119),(188,165,118)}
INT=shade(59,109,(0,7),(5,14))


def gate(events,src,label,key,dst,direction):
    action=event_page(warp=(MID,*dst))
    x,y=src[1]
    action.attrs["@list"]=[command(*row) for row in [
        (111,0,[12,f"PaldeaAsadoTitan.guard?(@event_id,get_character(0),:{key},{x},{y})".encode()]),
        (201,1,[0,MID,*dst,direction,0]),(412,0,[]),(0,0,[])]]
    return actor(events,src[0],label.encode(),[action])


def marker_assets(out):
    # A physical flicker/mound indicates the Titan's approach, not a substitute species sprite.
    sheet=Image.new("RGBA",(96,96))
    for row in range(4):
        for wave in range(4):
            tile=Image.new("RGBA",(24,24))
            p=ImageDraw.Draw(tile)
            p.ellipse((1,15,22,21),fill="#806844")
            p.polygon([(2,17),(8,10),(14,12),(19,17)],fill="#b29259",outline="#665636")
            p.arc((6,2+wave,17,13+wave),80,250,fill="#e4cd8b",width=2)
            sheet.paste(tile,(wave*24,row*24))
    f=out/"Graphics/Characters/PaldeaQAAsadoTraces.png"
    require(not f.exists(),"Trace sprite already exists")
    sheet.save(f)


def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Need fresh Asado output")
    last=json.loads(child(base,"asado-titan-chamber-receipt.json").read_bytes())
    sectors=[s for r in last["maps"] if r["mapid"]==MID for s in r["sectors"] if s["file"]==CHAMBER]
    require(len(sectors)==1 and not sectors[0]["portal_open"] and not last["campaign_installed"],
            "Expected the approved sealed Sour Herba chamber")
    audit=json.loads(child(archive,"index.json").read_bytes())["maps"]
    sand,smeta=crop(archive,audit,DESERT)
    cave,cmeta=crop(archive,audit,CHAMBER)
    sand,cave=[m.convert("RGB") for m in (sand,cave)]
    require(cmeta["sha256"]==sectors[0]["sha256"] and tuple(smeta["tiles"])==(82,50)
            and tuple(cmeta["tiles"])==(28,22),"Approved map identity changed")
    # The dark lip is a transfer trigger only; its collision remains unchanged.
    require(sum(px==(107,92,73) for px in samples(sand,MOUTH))>=32,
            "Signed rock boundary of the cave approach changed")
    offset=sectors[0]["offset"]
    def inside(p):return (p[0]+offset[0],p[1]+offset[1])
    path=f"Data/Map{MID}.rxdata"
    m,(w,h),cells=read_cells(child(base,path).read_bytes())
    old,_,before=read_cells(child(base,path).read_bytes())
    events=m.attrs["@events"]
    occupied={(e.attrs["@x"],e.attrs["@y"]) for e in events.values()}
    floor={(i%w,i//w) for i,c in enumerate(cells[:w*h]) if c==385}
    signatures={(x,y) for x in range(33,63) for y in range(26,38)
                if sum(px in SAND for px in samples(sand,(x,y)))>=48}
    footprints={START_ACTOR,CHASE_ACTOR,MOUTH,inside(RETURN),inside(MEAL)}
    require(not footprints&occupied and not m.attrs["@encounter_list"] and ANCHOR in floor,
            "The Asado lane cannot replace prior owners, warp targets or encounter data")
    require(START_ACTOR in signatures and CHASE_ACTOR in signatures,
            f"Titan trace does not occupy signed sand: {START_ACTOR in signatures}/{CHASE_ACTOR in signatures}")
    candidates=connected((floor|signatures)-footprints-occupied,ANCHOR)
    required={START,CHASE,MOUTH_STAND}
    require(required<=candidates,f"Asado stages disconnected: {sorted(required-candidates)}")
    for p in CHAMBER_TRAIL:
        require(sum(px in INT for px in samples(cave,p))>=28,f"Not a chamber floor: {p}")
    trail={inside(p) for p in CHAMBER_TRAIL}
    cave_access=connected((floor|trail)-footprints-occupied,inside(CHAMBER_TRAIL[-2]))
    require(inside(CHAMBER_TRAIL[-1]) in cave_access and tuple(sectors[0]["anchor"]) in cave_access and
            not cave_access&candidates and not floor&{MOUTH,inside(RETURN)},
            "Asado region or chamber was accidentally unguarded")
    extras=(trail|candidates)-floor
    for x,y in extras:
        i=x+y*w
        require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"Collides with native map terrain")
        cells[i]=385
    ids={}
    for key,pos,stand,label,sprite in [
         ("first",START_ACTOR,START,"Quaking Earth Titan at Asado","PaldeaQAAsadoTraces"),
         ("pursuit",CHASE_ACTOR,CHASE,"Quaking Earth Titan with Arven","PaldeaQAAsadoTraces"),
         ("meal",inside(MEAL),inside(CHAMBER_TRAIL[-1]),"Arven shares the Sour Herba Mystica","trainer_PALDEA_QA_ARVEN")]:
        on=event_page(script=f"PaldeaAsadoTitan.action(@event_id,get_character(0),:{key},{stand[0]},{stand[1]})",sprite=sprite)
        on.attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
        off=event_page(script="nil")
        off.attrs["@through"]=True
        off.attrs["@list"]=[command(0,0,[])]
        ids[key]=actor(events,pos,f"Paldea: {label} [QA]".encode(),[off,on])
    land=inside(CHAMBER_TRAIL[-2])
    ids["entry"]=gate(events,(MOUTH,MOUTH_STAND),"Paldea: Sour Herba chamber entrance [QA]","enter",land,8)
    ids["exit"]=gate(events,(inside(RETURN),land),"Paldea: Sour Herba chamber return [QA]","leave",MOUTH_STAND,2)
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))
    payload=serialize(m,EVENT_CLASSES)
    after,_,encoded=read_cells(payload)
    require(after==m and all(events[i]==e for i,e in old.attrs["@events"].items()) and
            {i for i,(x,y) in enumerate(zip(before,encoded)) if x!=y}=={x+y*w for x,y in extras},
            "The stage changed original events or unrelated terrain")
    shutil.copytree(base,out)
    (out/path).write_bytes(payload)
    marker_assets(out)
    rb=child(out,"paldea-opening-starter.rb")
    rules=(ROOT/"qa/paldea_campaign/paldea_asado_titan.rb").read_text(encoding="utf-8")
    lua=f"""
module PaldeaAsadoTitan
  PAGES={{first:{ids['first']},pursuit:{ids['pursuit']},meal:{ids['meal']}}}.freeze
  def self.refresh
    return unless $game_map&.map_id==MAP
    stage_now=stage($PokemonGlobal)
    PAGES.each do |key,id|
      $game_self_switches[[MAP,id,"B"]]=H.briefed?($PokemonGlobal) && stage_now==STEPS.fetch(key)
    end
    $game_map.need_refresh=true
  end
  class << self
    alias action_before_refresh action
    def action(*args)
      result=action_before_refresh(*args)
      refresh
      result
    end
  end
end
if defined?(EventHandlers)
  EventHandlers.add(:on_enter_map,:paldea_asado_titan_refresh,proc {{ |_prior| PaldeaAsadoTitan.refresh }})
end
"""
    rb.write_text(rb.read_text(encoding="utf-8")+"\n"+rules+lua,encoding="utf-8")
    subprocess.run(["ruby","-c",str(rb)],check=True)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if f"Data/{f.name}"!=path),"Asado changed unrelated data")
    (out/"asado-titan-story-receipt.json").write_text(json.dumps({
        "mapid":MID,"actors":ids,"certified_tiles":len(extras),"guards":"two version-specific fights before entrance",
        "partner":"Arven / Scovillain Lv44","clue":"QA dust sprite; not a free roaming Titan",
        "cave_visual":cmeta["sha256"],"outside_visual":smeta["sha256"],"glide_field_implemented":False,
        "native_gameplay_tested":False,"campaign_installed":False,
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_ASADO_TITAN_STATIC_OK",MID,len(ids),len(extras))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    stage(**vars(p.parse_args()))
