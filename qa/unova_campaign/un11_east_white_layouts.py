"""Source-only Kanto layouts for the White BW1 eastern circuit. Not an installed connection."""
import json
from pathlib import Path
import sys

from source_inventory import ROOT, loads, require
from author_sinnoh_playable_j10 import build_rxdata
from un02_route2_passability import native_walkable, tile_path
from un03_kanto_corridor_draft import source_cases
from un03_striaton_dreamyard_passability import borders

IDS={"opelucid_city":4041,"route_11":4056,"village_bridge":4075,"route_12":4057,
     "lacunosa_town":4027,"route_13":4058,"undella_town":4071,"undella_bay":4070,
     "route_14":4059,"white_forest":4077,"route_15":4060,"marvelous_bridge":4030,
     "route_16":4061,"nimbasa_city":4038}
SHAPES={"route_11":(46,30),"village_bridge":(49,25),"route_12":(40,26),"lacunosa_town":(40,34),
        "route_13":(39,36),"undella_town":(42,32),"white_forest":(43,34),
        "route_15":(44,30),"marvelous_bridge":(52,21),"route_16":(39,28),"undella_bay":(43,34)}
LOOP=("opelucid_city","route_11","village_bridge","route_12","lacunosa_town","route_13",
      "undella_town","route_14","white_forest","route_15","marvelous_bridge","route_16","nimbasa_city")
SIDES={"route_11":"we","village_bridge":"we","route_12":"we","lacunosa_town":"we",
       "route_13":"wn","undella_town":"nse","white_forest":"ne","route_15":"we",
       "marvelous_bridge":"ew","route_16":"ew","undella_bay":"w"}

def shape(name, art, palette):
    w,h=SHAPES[name]
    cx,cy=w//2,h//2
    grass=art["grass"]["tile"]
    trail=art["path"]["tile"]
    sea=art["water_barrier"]["tile"]
    tree=art["tree_barrier"]["tile"]
    stone=art["rock_barrier"]["tile"]
    blossom=art["flower_passable"]["tile"]
    barrier=art["fence_barrier"]["tile"]
    base=[grass]*(w*h)
    lead=[0]*(w*h)
    top=[0]*(w*h)
    def draw(layer,t,x0,x1,y0,y1):
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                layer[y*w+x]=t
    if name in ("village_bridge","marvelous_bridge"):
        draw(base,sea,cx-6,cx+6,1,h-2)
        draw(lead,barrier,2,w-3,cy-2,cy-2)
        draw(lead,barrier,2,w-3,cy+2,cy+2)
    elif name in ("route_11","route_13","undella_town"):
        draw(base,sea,w-10,w-2,h-11,h-2)
        draw(lead,stone,w-16,w-12,4,6)
        draw(lead,tree,5,10,3,5)
    elif name=="undella_bay":
        draw(base,sea,cx-5,w-2,1,h-2)
        draw(base,trail,3,cx-6,cy-1,cy+1)
        draw(lead,blossom,5,10,5,7)
    else:
        for a,b in ((4,8),(w-11,w-7)):
            draw(lead,tree,a,b,4,8)
            draw(lead,stone,a,b,h-9,h-6)
        draw(lead,blossom,cx-6,cx+5,6,7)
    local={}
    for side in SIDES[name]:
        if side=="w":
            local[side]=(1,cy)
            draw(base,trail,1,cx if name!="undella_bay" else cx-6,cy-1,cy+1)
        if side=="e":
            local[side]=(w-2,cy)
            draw(base,trail,cx,w-2,cy-1,cy+1)
        if side=="n":
            local[side]=(cx,1)
            draw(base,trail,cx-1,cx+1,1,cy)
        if side=="s":
            local[side]=(cx,h-2)
            draw(base,trail,cx-1,cx+1,cy,h-2)
    if name=="lacunosa_town":
        draw(base,trail,cx-5,cx+5,cy-5,cy+5)
    if name=="white_forest":
        draw(base,trail,cx-3,cx+3,cy-3,cy+3)
    if name=="undella_bay":
        draw(lead,stone,w-10,w-8,5,7)
    draw(lead,barrier,0,w-1,0,0); draw(lead,barrier,0,w-1,h-1,h-1)
    draw(lead,barrier,0,0,0,h-1); draw(lead,barrier,w-1,w-1,0,h-1)
    raw=build_rxdata({"width":w,"height":h,"tileset_id":1,"layers":[base,lead,top]},b"")
    m=loads(raw)
    tiles=[None,palette]
    require(not borders(m,tiles) and not m.attrs["@events"],"neutral paths must not open an actual route")
    anchors=list(local.values())
    checks=[tile_path(m,tiles,a,b) for a in anchors for b in anchors if a!=b]
    require(all(n and n>0 for n in checks),"missing dry connection: "+name)
    nondry=(31,16) if name=="undella_bay" else None
    if nondry:
        require(not native_walkable(m,tiles,nondry) and tile_path(m,tiles,anchors[0],nondry) is None,
                "proposed deep-water witness is reachable on foot")
        require(tile_path(m,tiles,anchors[0],(cx-6,cy)),"shoreline cannot be reached")
    return raw,{"id":IDS[name],"size":[w,h],"unmounted_landings":local,"paths":checks,
               "deep_water_witness":nondry}

def probe(archive,*,detached=None):
    registry=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for slug,mid in IDS.items():
        row=registry["unova:bw:"+slug]
        require((row["id"],row["owner"],row["state"])==(mid,"unova","reserved"),"reference drift: "+slug)
    src,palette=source_cases(archive)
    results={}
    for name in SHAPES:
        raw,result=shape(name,src["tiles"],palette)
        results[name]=result
        if detached is not None:
            detached[name]=raw
    return {"white_bw1_source_graph":list(zip(LOOP,LOOP[1:]))+[("undella_town","undella_bay")],
            "source_layouts":results,"native_tested":False,"new_door_events":0,"abyssal_id_allocated":False,
            "installed":False,"published":False}

if __name__=="__main__":
    print("UNOVA_UN11_EASTERN_WHITE_POSTGAME_CORRIDORS_LAYOUT_SOURCE_ONLY",json.dumps(
        probe(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True))
