"""Read-only Ecruteak's exact retained outdoor authored map; no image output.

Canonical façade context: the HGSS theater is immediately north of the same-
axis Pokémon Center, west of the Poké Mart, and east of the Gym/town's west
side. Exterior gameplay frame:
https://blog-imgs-24-origin.fc2.com/p/o/k/pokemonemperorenvoy/20090913_54mik0002.jpg

The public archive README notes static door tiles were intentionally unused
(https://eeveeexpo.com/resources/828/). A dark aperture or an ordinary
walkable tile has no semantic authority. This audit emits no coordinates of
an unverified façade and does not consider HGSS absolute positions as input
to the RMXP geometry test.
"""
from collections import Counter, deque
from hashlib import sha1,sha256
from io import BytesIO
import json
from pathlib import Path
import shutil
import struct
import sys

from PIL import Image, ImageDraw

from qa.unified_campaign import johto_author_geometry as geom
from qa.unified_campaign import johto_author_source as source
from server.ruby_marshal import loads,text

ROOT=Path(__file__).resolve().parents[2]
PINS={"075_T27.json":"8f6fae4c4491b5611057f866564c010d09cd04b2",
      "083_T27R0501.json":"0b2030a8cad9289157b09513a21ad86289984f47"}
SELECT=("Data/MapInfos.rxdata","Data/Tilesets.rxdata","Data/Map084.rxdata","Graphics/Tilesets/JohtoCompactExterior.png")
TOWN_SHA="ba4afcd66478dc0548b323950bdb50aad340fe42db64cecc73fdf8d9b4310346"
D=((1,0),(-1,0),(0,1),(0,-1))


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def original_roles(folder):
    decoded={}
    for k,pin in PINS.items():
        raw=(folder/k).read_bytes()
        need(sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==pin,"original Ecruteak zone events changed")
        decoded[k]=json.loads(raw)
    w=decoded["075_T27.json"]["warps"]
    back=decoded["083_T27R0501.json"]["warps"]
    t,c,m,g=(next(a for a in w if a["header"]==f"MAP_ECRUTEAK_{k}")
             for k in ("DANCE_THEATER","POKECENTER_1F","POKEMART","GYM"))
    need(t["x"]==c["x"] and t["z"]<c["z"] and t["x"]<m["x"] and t["z"]==m["z"] and
         g["x"]<c["x"] and g["z"]==c["z"] and len(back)==1 and t["anchor"]==0 and
         back[0]["header"]=="MAP_ECRUTEAK" and w[back[0]["anchor"]]==t,
         "canonical relative orientation or reciprocal exterior differs")
    return ["theater_north_on_center_axis","theater_west_on_mart_row","gym_west_on_center_row","single_reciprocal_theater"]

    
def unpack(tab,dim):
    shape,x,y,z,n=struct.unpack_from("<5I",tab.data)
    need(shape==dim and 0<x<=65536 and 0<y<=2048 and 0<z<=3 and n==x*y*z and
         (dim!=1 or (y,z)==(1,1)) and len(tab.data)==20+n*2,"unexpected RPG Maker Table")
    return (x,y,z),struct.unpack_from(f"<{n}H",tab.data,20)


def same_component(dry):
    left=set(dry)
    sizes={}
    while left:
        p=left.pop()
        points=[p]
        work=deque([p])
        while work:
            x,y=work.popleft()
            for dx,dy in D:
                q=x+dx,y+dy
                if q in left:
                    left.remove(q)
                    points.append(q)
                    work.append(q)
        sizes.update(dict.fromkeys(points,len(points)))
    return sizes


def static_dry(base,stack,sig):
    # Disallow nonzero effective directions, priorities or terrain tags, even
    # when one could be traversable using the native engine's special handling.
    return bool(base and stack and all(sig[k]==(0,0,0) for k in stack))


def dark_entrance_like(icon):
    center=list(icon.crop((10,9,22,28)).getdata())
    deep=sum(a>=240 and max(r,g,b)<=46 for r,g,b,a in center)/len(center)
    def lit(x):
        side=list(icon.crop((x,6,x+8,28)).getdata())
        return sum(a>=240 and max(r,g,b)>=65 for r,g,b,a in side)/len(side)
    return deep>=0.55 and min(lit(0),lit(24))>=0.20


def controls():
    p=Image.new("RGBA",(32,32),(110,100,95,255))
    ImageDraw.Draw(p).rectangle((10,9,21,28),fill=(10,10,10,255))
    need(dark_entrance_like(p),"opaque fake aperture should be considered a clue")
    ImageDraw.Draw(p).rectangle((10,9,21,28),fill=(10,10,10,120))
    need(not dark_entrance_like(p) and not dark_entrance_like(Image.new("RGBA",(32,32),(4,4,4,255))),
         "shadow or blank fill cannot be labeled aperture")
    sig=((0,0,0),(1,0,0),(0,1,0),(0,0,1))
    need(static_dry(1,[0],sig) and all(not static_dry(1,[0,i],sig) for i in (1,2,3)) and
         not static_dry(0,[0],sig),"dry landing criteria may not ignore layers or tags")


def audit(parts):
    need(sha256(parts[SELECT[2]]).hexdigest()==TOWN_SHA,"Ecruteak author Map084 drift")
    cat=json.loads((ROOT/"qa/mapid_lab/johto_lab_candidate.json").read_text())["maps"]
    comparable=[r for r in cat if r["source_id"]==84]
    plan=json.loads((ROOT/"qa/mapid_lab/johto_jv27_dance_theater_id_nomination.json").read_text())
    need(len(comparable)==1 and (comparable[0]["id"],comparable[0]["title"],comparable[0]["sha256"])==
         (1006,"Ecruteak City",TOWN_SHA) and plan["map_id"] is None and
         plan["entrance"]["exterior_facade_coordinate"] is None and
         plan["entrance"]["exterior_return_coordinate"] is None,"Ecruteak MapID/source or prior symbolic nomination drift")
    meta,tiles=(loads(parts[k]) for k in SELECT[:2])
    m=loads(parts[SELECT[2]]).attrs
    need(text(meta[84].attrs["@name"])=="Ecruteak City" and m["@tileset_id"]==23 and m["@events"]=={},
         "source no longer event-free Ecruteak; review exact new event/label")
    a=tiles[23].attrs
    need(a["@id"]==23 and text(a["@tileset_name"])=="JohtoCompactExterior",
         "wrong authored tile palette")
    sig=tuple(zip(*(unpack(a[k],1)[1] for k in ("@passages","@priorities","@terrain_tags")),strict=True))
    (w,h,z),v=unpack(m["@data"],3)
    n=w*h
    need((w,h,z)==(m["@width"],m["@height"],3) and max(v)<len(sig),"source dimensions or tile IDs changed")
    stacks={(i%w,i//w):tuple(v[i+q*n] for q in range(3) if v[i+q*n]) for i in range(n)}
    top={p:t[-1] for p,t in stacks.items() if t}
    dry={p for p,t in stacks.items() if static_dry(v[p[0]+w*p[1]],t,sig)}
    sizes=same_component(dry)
    with Image.open(BytesIO(parts[SELECT[3]])) as graphic:
        need(graphic.size==(256,9600),"unexpected exact atlas dimensions")
        atlas=graphic.convert("RGBA")
        used_graphics=set(top.values())-set(range(384))
        cues=set()
        for k in used_graphics:
            x,y=((k-384)%8)*32,((k-384)//8)*32
            need(y+32<=atlas.height,"source graphic tile outside atlas")
            if dark_entrance_like(atlas.crop((x,y,x+32,y+32))):
                cues.add(k)
    # A common connected landing + one extra dry step away from the façade
    # is necessary for a future outward arrival, but not sufficient for the
    # identity of the opening. Audit all south-facing regular façade edges,
    # not coordinates guessed from the donor cartridge.
    south=Counter()
    clues=Counter()
    for (x,y),t in top.items():
        land,away=(x,y+1),(x,y+2)
        if not (1<=x<w-1 and 1<=y<h-2 and t in used_graphics and
                (x,y) not in dry and land in sizes and away in sizes):
            continue
        south[t]+=1
        if t in cues:
            clues[t]+=1
    provable_named_anchors=0 # The authentic map has no authored door events or destination metadata.
    return {"source_id":84,"mapid_lab_reference":1006,"source_sha256":TOWN_SHA,"map_dimensions":[w,h],
            "pins_verified":len(SELECT),"plain_dry_cells":len(dry),
            "largest_plain_dry_cluster":max(sizes.values(),default=0),
            "regular_south_front_edges_with_two_plain_dry_tiles":sum(south.values()),
            "regular_south_front_graphic_families":len(south),
            "aperture_like_south_edges_with_two_plain_dry_tiles":sum(clues.values()),
            "aperture_like_family_multiplicities":sorted(clues.values(),reverse=True),
            "source_event_count":len(m["@events"]),"confirmed_named_theater_facades":provable_named_anchors,
            "verified_exterior_door_coordinate":None,"verified_exterior_return_landing":None,
            "tested_cardinal_edge":"approach_north_return_south_relative_only",
            "raw_hgss_coordinates_used_for_map_geometry":False,
            "active_transfers":0,"mapids_allocated":0,"source_files_changed":0,"map_files_written":0}


def main(cache):
    controls()
    orientation=original_roles(cache)
    a=source.acquire(cache)
    review=geom.reviewed()
    exe=Path(shutil.which("7z")).resolve(strict=True)
    chunks=geom.sevenzip_reader(exe,a,[geom.ROOT+"/"+k for k in SELECT])
    records=geom.checked_stream(chunks,{k:review[k] for k in SELECT})
    before={k:sha256(v).hexdigest() for k,v in records.items()}
    out=audit(records)
    need(before=={k:sha256(v).hexdigest() for k,v in records.items()} and a==source.cached(a),
         "archive or exact map bytes changed")
    print(json.dumps({"marker":"JOHTO_JV28_ECRUTEAK_THEATER_FACADE_UNBOUND","original_relative_roles":orientation,
          **out},sort_keys=True),flush=True)


if __name__=="__main__":
    main(Path(sys.argv[1]))
