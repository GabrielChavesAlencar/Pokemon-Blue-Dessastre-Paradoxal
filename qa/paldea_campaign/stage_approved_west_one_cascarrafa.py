"""Connect the signed West1 northern trail to Cascarrafa's southeastern paved approach."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess

from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES, event_page
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData, serialize
from stage_approved_artazon_road import samples
from stage_approved_cortondo_west_one import WEST1, WEST_ART, WEST_GATE, ROAD, wholly_dry
from stage_approved_cove_descent import actor
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child, require
from stage_approved_provincial_approaches import shortest
from stage_approved_west_one_bridge import NORTH_TRAIL, WET_GAP

CITY=8006
CITY_ART="exteriores/07-cascarrafa/mapa.png"
PLAZA=(33,42)
WEST_EDGE=(46,5)
CITY_EDGE=(63,67)
CITY_STANCE=(62,67)
ROAD_OUT=(1,39)
PAVING={(199,214,209),(225,232,230),(178,204,208),(110,156,171)}

RUBY = """
module PaldeaWestOneCascarrafa
  H=PaldeaTreasureHunt
  LINKS={
    8018=>[46,6,8,46,5,"Paldea: West Province One trail to Cascarrafa [QA]"].freeze,
    8006=>[62,67,6,63,67,"Paldea: Cascarrafa southeast road to West Province One [QA]"].freeze,
  }.freeze
  def self.guard?(id,event)
    map=$game_map
    player=$game_player
    row=LINKS[map&.map_id]
    row && event && player && [player.x,player.y,player.direction]==row.first(3) &&
      [event.x,event.y]==row[3,2] && H::F.owner?(map,event,id,row.last) && H.briefed?($PokemonGlobal)
  end
end
"""


def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Need fresh West1-Cascarrafa output")
    bridge=json.loads(child(base,"paldea-west-one-visible-bridge-receipt.json").read_bytes())
    kofu=json.loads(child(base,"kofu-road-links-receipt.json").read_bytes())
    require(bridge["mapid"]==WEST1 and tuple(bridge["dry_route_end"])==NORTH_TRAIL and
            not bridge["added_regional_gate"] and not bridge["campaign_installed"] and
            set(kofu["transfers"])=={"city_to_asado","asado_to_city","asado_to_port","port_to_asado"}
            and not kofu["campaign_installed"],"The signed bridge and Kofu's existing roads must be in this build")
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    specs=[
      (WEST1,WEST_ART,(109,81),NORTH_TRAIL,WEST_EDGE,8,CITY,CITY_STANCE,4,"West Province One trail to Cascarrafa"),
      (CITY,CITY_ART,(64,74),CITY_STANCE,CITY_EDGE,6,WEST1,NORTH_TRAIL,2,"Cascarrafa southeast road to West Province One"),
    ]
    changed,proof={},{}
    for mid,key,grid,stance,edge,face,dest,land,arrival,text in specs:
        img,meta=crop(archive,idx,key)
        img=img.convert("RGB")
        file=f"Data/Map{mid}.rxdata"
        raw=child(base,file).read_bytes()
        m,(w,h),tiles=read_cells(raw)
        old,_,before=read_cells(raw)
        require(tuple(meta["tiles"])==grid and w>=grid[0] and h>=grid[1],"Source road art changed")
        events=m.attrs["@events"]
        occupied={(e.attrs["@x"],e.attrs["@y"]) for e in events.values()}
        floor={(i%w,i//w) for i,t in enumerate(tiles[:w*h]) if t==385}
        require(edge not in occupied|floor and stance not in occupied and
                abs(edge[0]-stance[0])+abs(edge[1]-stance[1])==1,"Road terminus has unrelated content")
        if mid==WEST1:
            x,y=edge
            require(wholly_dry(img,edge) and sum(c in ROAD for c in samples(img,edge))>=43 and
                    img.getpixel((32*x+16,32*y+16))==(198,171,114),
                    "Expected the signed end of the northbound dirt path")
            walk=connected(floor-occupied,WEST_GATE[0])
            require(stance in walk and WET_GAP in walk and
                    stance not in connected(walk-{WET_GAP},WEST_GATE[0]),"West1 outflow does not use the physical bridge")
            extra=set()
            witness=shortest(walk,WEST_GATE[0],stance)
        else:
            x,y=edge
            require(sum(c in PAVING for c in samples(img,edge))==64 and
                    img.getpixel((32*x+16,32*y+16)) in PAVING,"Expected the signed paved southeast city exit")
            option={(x,y) for x in range(27,63) for y in range(41,68)
                    if img.getpixel((32*x+16,32*y+16)) in PAVING and
                    sum(c in PAVING for c in samples(img,(x,y)))>=60}
            require(PLAZA in connected(floor-occupied,ROAD_OUT),"Existing gym/Asado transit is disconnected")
            witness=shortest(option-occupied,PLAZA,stance)
            require(len(witness)==55,"The signed paved ramp path shifted")
            extra=set(witness)-floor
            current=connected((floor|extra)-occupied,PLAZA)
            require(stance in current and ROAD_OUT in current and
                    all(0<=x<64 and 0<=y<74 for x,y in current),
                    "City exit would bypass an isolated gym or a different sector")
        for x,y in extra:
            i=y*w+x
            require(tiles[i]==384 and tiles[i+w*h]==tiles[i+2*w*h]==0,"Road writes over an owned layer")
            tiles[i]=385
        page=event_page(warp=(dest,*land))
        page.attrs["@list"]=[command(*row) for row in [
          (111,0,[12,b"PaldeaWestOneCascarrafa.guard?(@event_id,get_character(0))"]),
          (201,1,[0,dest,*land,arrival,0]),(412,0,[]),(0,0,[])]]
        require(page.attrs["@trigger"]==0,"Travel must require an action")
        eid=actor(events,edge,("Paldea: "+text+" [QA]").encode(),[page])
        m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(tiles))+
                                  struct.pack(f"<{len(tiles)}H",*tiles))
        packed=serialize(m,EVENT_CLASSES)
        reread,_,after=read_cells(packed)
        require(reread==m and m.attrs["@encounter_list"]==old.attrs["@encounter_list"] and
                all(events[i]==e for i,e in old.attrs["@events"].items()) and
                {i for i,(a,b) in enumerate(zip(before,after)) if a!=b}=={x+y*w for x,y in extra},
                "A map owner, encounter or unrelated tile was modified")
        changed[file]=packed
        proof[mid]={"event":eid,"stance":stance,"gate":edge,"to":dest,"landing":land,
                    "path_steps":len(witness)-1,"new_cells":len(extra),"art_sha256":meta["sha256"],
                    "before":hashlib.sha256(raw).hexdigest(),"after":hashlib.sha256(packed).hexdigest()}
    require(all(r["landing"]==proof[r["to"]]["stance"] for r in proof.values()),"Return link mismatch")
    shutil.copytree(base,out)
    for file,data in changed.items():(out/file).write_bytes(data)
    require(all(p.read_bytes()==(out/"Data"/p.name).read_bytes() for p in (base/"Data").iterdir()
                if f"Data/{p.name}" not in changed),"Unrelated regional map/data changed")
    boot=child(out,"paldea-opening-starter.rb")
    boot.write_text(boot.read_text(encoding="utf-8")+"\n"+RUBY,encoding="utf-8")
    subprocess.run(["ruby","-c",str(boot)],check=True)
    (out/"paldea-west-one-cascarrafa-receipt.json").write_text(json.dumps({
        "reciprocal":proof,"kofu_routes_preserved":True,"western_bridge_required":True,
        "native_gameplay_tested":False,"campaign_installed":False,
        "reference":"https://www.youtube.com/watch?v=rkPoOZ5oYZU",
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_WEST_ONE_CASCARRAFA_STATIC_OK",len(proof),sum(r["new_cells"] for r in proof.values()))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","archive","out"):p.add_argument("--"+n,type=Path,required=True)
    stage(**vars(p.parse_args()))
