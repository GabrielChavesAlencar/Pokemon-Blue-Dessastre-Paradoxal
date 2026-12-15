"""Connect Cortondo's signed western street to the dry southeast leg of West Province 1."""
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
from stage_approved_cove_descent import actor
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child, require
from stage_approved_provincial_approaches import shortest

CORTONDO, WEST1 = 8003, 8018
CORTONDO_ART = "exteriores/04-cortondo/mapa.png"
WEST_ART = "exteriores/22-paldea-west-area-1/mapa.png"
TOWN_PAVING={(196,175,135),(141,124,93),(226,214,178),(208,188,139),(218,204,180)}
ROAD={(198,171,114),(145,125,88),(181,155,104)}
CORTONDO_GATE=((1,23),(0,23),4,"Cortondo road to West Province One")
WEST_GATE=((100,62),(101,62),6,"West Province One road to Cortondo")
BANK=(66,41)
WET_GAP=(66,40)
STOCK_WEST_ANCHOR=(47,57)

RUBY = """
module PaldeaWestOneFromCortondo
  H=PaldeaTreasureHunt
  LINKS={
    8003=>[1,23,4,0,23,"Paldea: Cortondo road to West Province One [QA]"].freeze,
    8018=>[100,62,6,101,62,"Paldea: West Province One road to Cortondo [QA]"].freeze,
  }.freeze
  def self.allowed?(state,map,event,id,player)
    row=LINKS[map&.map_id]
    row && event && player && [player.x,player.y,player.direction]==row.first(3) &&
      [event.x,event.y]==row[3,2] && H::F.owner?(map,event,id,row.last) && H.briefed?(state)
  end
  def self.guard?(id,event)
    allowed?($PokemonGlobal,$game_map,event,id,$game_player)
  end
end
"""


def wet(c):
    r,g,b=c
    return (g-r>=45 and b-r>=25) or c==(204,216,158)


def wholly_dry(im,point):
    x,y=point
    return not any(wet(im.getpixel((32*x+i,32*y+j))) for i in range(32) for j in range(32))


def path_options(im, bounds, palette, minimum):
    x0,x1,y0,y1=bounds
    return {(x,y) for x in range(x0,x1+1) for y in range(y0,y1+1)
            if im.getpixel((32*x+16,32*y+16)) in palette
            and sum(c in palette for c in samples(im,(x,y)))>=minimum and wholly_dry(im,(x,y))}


def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Need fresh west road output")
    q=json.loads(child(base,"cortondo-approach-receipt.json").read_bytes())
    require(set(q["roads"])=={"cortondo","cortondo_return"} and not q["campaign_installed"],
            "The existing eastern Cortondo road must precede this source overlay")
    prior=json.loads(child(base,"south-west-provinces-terrain-receipt.json").read_bytes())
    require(not prior["campaign_installed"] and any(m["mapid"]==WEST1 for m in prior["maps"]),
            "West Province One terrain not mounted")
    packed=json.loads(child(base,"provincial-caves-and-eatery-receipt.json").read_bytes())
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    specs=[
        (CORTONDO,CORTONDO_ART,(69,50),(1,31,22,34),TOWN_PAVING,42,(31,34),CORTONDO_GATE,WEST1,WEST_GATE[0]),
        (WEST1,WEST_ART,(109,81),(65,100,41,62),ROAD,25,BANK,WEST_GATE,CORTONDO,CORTONDO_GATE[0]),
    ]
    writes,records={},{}
    for mid,key,grid,box,palette,minimum,origin,gate,dest,land in specs:
        im,meta=crop(archive,idx,key)
        im=im.convert("RGB")
        stand,edge,face,label=gate
        rel=f"Data/Map{mid}.rxdata"
        raw=child(base,rel).read_bytes()
        m,(w,h),cells=read_cells(raw)
        old,_,prior_cells=read_cells(raw)
        require(tuple(meta["tiles"])==grid and w>=grid[0] and h>=grid[1],"Approved road crop mismatch")
        if mid==WEST1:
            west=next(x for x in prior["maps"] if x["mapid"]==WEST1)
            atlas=next(x for x in packed["maps"] if x["mapid"]==WEST1)
            require(west["sha256"]==meta["sha256"] and tuple(west["grid"])==grid and
                    tuple(atlas["grid"])==(w,h) and
                    all(sector["offset"][0]>=grid[0]+6 for sector in atlas["sectors"]),
                    "West road source no longer matches the packed raster or sealed sectors")
        events=m.attrs["@events"]
        occupied={(e.attrs["@x"],e.attrs["@y"]) for e in events.values()}
        existing={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
        require(edge not in existing|occupied and stand not in occupied and origin not in occupied
                and sum(c in palette for c in samples(im,edge))==64 and wholly_dry(im,edge),
                "An exact public road edge or action stance was lost")
        options=path_options(im,box,palette,minimum)-occupied
        witness=shortest(options,origin,stand)
        require(30<=len(witness)<=64,"Dry route shifted from the reviewed corridor")
        additions=set(witness)-existing
        if mid==CORTONDO:
            require(origin in existing and tuple(q["roads"]["cortondo_return"]["approach"]) in connected(existing-occupied,origin),
                    "The new street is not connected to the existing Cortondo entry")
        else:
            require(STOCK_WEST_ANCHOR in existing and not wholly_dry(im,WET_GAP) and
                    WET_GAP not in existing|additions and STOCK_WEST_ANCHOR not in connected((existing|additions)-occupied,stand)
                    and all(x<grid[0] and y<grid[1] for x,y in connected((existing|additions)-occupied,stand)),
                    "An unproven water crossing or separate West1 road was opened")
        for x,y in additions:
            i=x+y*w
            require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"Road collides with another layer")
            cells[i]=385
        page=event_page(warp=(dest,*land))
        page.attrs["@list"]=[command(*row) for row in [
          (111,0,[12,b"PaldeaWestOneFromCortondo.guard?(@event_id,get_character(0))"]),
          (201,1,[0,dest,*land,face,0]),(412,0,[]),(0,0,[])]]
        require(page.attrs["@trigger"]==0,"New connection must be an action, never automatic")
        eid=actor(events,edge,("Paldea: "+label+" [QA]").encode(),[page])
        m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
                                 struct.pack(f"<{len(cells)}H",*cells))
        result=serialize(m,EVENT_CLASSES)
        reread,_,after=read_cells(result)
        require(reread==m and old.attrs["@encounter_list"]==m.attrs["@encounter_list"] and
                all(events[i]==e for i,e in old.attrs["@events"].items()) and
                {i for i,(a,b) in enumerate(zip(prior_cells,after)) if a!=b}=={x+y*w for x,y in additions},
                "Recompiled legacy event, encounter or unrelated terrain")
        writes[rel]=result
        records[mid]={"event":eid,"stance":stand,"gate":edge,"facing":face,"destination":dest,"landing":land,
                      "path_steps":len(witness)-1,"dry_tiles_added":len(additions),"witness":witness,
                      "approved_art_sha256":meta["sha256"],"before":hashlib.sha256(raw).hexdigest(),
                      "after":hashlib.sha256(result).hexdigest()}
    require(all(tuple(row["landing"])==tuple(records[row["destination"]]["stance"]) for row in records.values()),
            "Both reciprocal landings must be physically reachable")
    shutil.copytree(base,out)
    for rel,raw in writes.items():(out/rel).write_bytes(raw)
    require(all(p.read_bytes()==(out/"Data"/p.name).read_bytes() for p in (base/"Data").iterdir()
                if f"Data/{p.name}" not in writes),"An unrelated map or shared table changed")
    boot=child(out,"paldea-opening-starter.rb")
    boot.write_text(boot.read_text(encoding="utf-8")+"\n"+RUBY,encoding="utf-8")
    subprocess.run(["ruby","-c",str(boot)],check=True)
    (out/"paldea-cortondo-west-one-receipt.json").write_text(json.dumps({
       "edges":records,"signed_halt":BANK,"closed_wet_gap":WET_GAP,"crosses_river":False,
       "cascarrafa_or_titan_connected":False,"engine_tested":False,"campaign_installed":False,
       "reference":"https://www.youtube.com/watch?v=rkPoOZ5oYZU&t=17102s",
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_CORTONDO_WEST_ONE_STATIC_OK",len(records),sum(r["dry_tiles_added"] for r in records.values()))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("base","archive","out"):
        parser.add_argument("--"+name,type=Path,required=True)
    stage(**vars(parser.parse_args()))
