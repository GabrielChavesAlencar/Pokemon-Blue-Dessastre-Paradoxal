"""Bind the western field study to the approved Mossui, orchard and plaza raster pages."""
from copy import deepcopy
import heapq
import io
import json
from pathlib import Path
import struct
from zipfile import ZipFile

from PIL import Image

from scripts.mapid_windows.celadon_windows import check, verified, loads, serialize, replace_comp
from scripts.mapid_windows.kitakami_windows import ARTIFACT
from scripts.mapid_windows.poco_kanto_west_stage import EVENT_CLASSES

# QA stage_approved_kitakami_signs.py (22d48a9d), limited to the signed west leg.
# Never add the east bridge before both Reveler's Road and the hall are ready.
TOWN, APPLE, PLAZA, ROAD, HALL=8063,8065,8075,8074,8073
DIRS=((1,0),(-1,0),(0,-1),(0,1))
PATH={(201,184,135),(194,176,122)}
GRASS={(152,180,105),(147,154,98),(152,172,100),(166,180,109),(151,175,114),(174,193,126),(151,173,96)}
TALL={(56,144,48),(160,224,192),(112,200,160),(56,88,16)}
SITES={
    TOWN:("mossui_town","43-mossui-town",(0,26,11,19),(15,18),PATH|GRASS|
          {(178,173,160),(211,208,189),(172,175,176)},20),
    APPLE:("apple_hills","44-apple-hills",(6,45,8,33),(16,22),PATH|GRASS|TALL|
           {(179,161,138),(163,167,160)},28),
    PLAZA:("loyalty_plaza","45-loyalty-plaza",(4,17,6,14),(5,7),PATH|
           {(163,167,160),(179,161,138),(199,190,170),(172,153,124),(179,164,138),(179,183,176),
            (223,211,185),(121,109,92),(96,110,112),(131,144,147),(153,166,169)},23),
}
EVENTS={
    "kieran":(TOWN,(16,17),(16,18),"Kieran at the Mossui Community Center",None),
    "mossui_apple":(TOWN,(1,12),(2,12),"Mossui path toward Apple Hills",(APPLE,44,14,4)),
    "apple_mossui":(APPLE,(45,14),(44,14),"Apple Hills path toward Mossui",(TOWN,2,12,6)),
    "apple_plaza":(APPLE,(22,10),(22,11),"Apple Hills path toward Loyalty Plaza",(PLAZA,14,11,8)),
    "plaza_apple":(PLAZA,(14,12),(14,11),"Loyalty Plaza path toward Apple Hills",(APPLE,22,11,2)),
    "loyalty_sign":(PLAZA,(12,9),(13,9),"First sign: Loyalty Plaza",None),
}
KIERAN_RUNTIME=b"PaldeaMossuiRuntime.on_kieran(@event_id,get_character(0))"


def route(palette,start,finish,preferred):
    check(start in palette and finish in palette,"Unverified path anchor")
    best={start:0}
    trail={start:None}
    queue=[(0,start)]
    while queue:
        cost,here=heapq.heappop(queue)
        if cost!=best[here]:
            continue
        if here==finish:
            cells=[]
            while here is not None:
                cells.append(here)
                here=trail[here]
            return set(cells)
        for dx,dy in DIRS:
            new=(here[0]+dx,here[1]+dy)
            c=cost+(1 if new in preferred else 4)
            if new in palette and c<best.get(new,10**9):
                best[new]=c
                trail[new]=here
                heapq.heappush(queue,(c,new))
    raise RuntimeError(f"No contiguous signed fieldwork trail from {start} to {finish}")


def open_paths(maps, images, sites=SITES, events=EVENTS, alignment=None, counts=None):
    if alignment is None:
        alignment = [(8065,8063,42,2,430,448),(8065,8075,8,0,317,323)]
    if counts is None:
        counts = {APPLE:62,PLAZA:3}
    for i, j, dx, dy, expected, count in alignment:
        major, minor = images[i], images[j]
        points = [(x,y) for x in range(13,minor.width,32) for y in range(19,minor.height,32)
                  if 0<=x+32*dx<major.width and 0<=y+32*dy<major.height]
        hits = sum(major.getpixel((x+32*dx,y+32*dy))==minor.getpixel((x,y)) for x,y in points)
        check((hits,len(points))==(expected,count), "Kitakami panorama alignment")
    free = {}
    for mid, model in maps.items():
        _,_,(l,r,t,b),start,palette,threshold = sites[mid]
        image = images[mid]
        w,h = model.attrs["@width"],model.attrs["@height"]
        data = model.attrs["@data"]
        check(struct.unpack_from("<5I",data.data)==(3,w,h,3,3*w*h),"Kitakami grid")
        cells = list(struct.unpack(f"<{3*w*h}H",data.data[20:]))
        old = {(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
        roots = {v[2] for v in events.values() if v[0]==mid}
        blocked = {v[1] for v in events.values() if v[0]==mid}
        blocked.update((e.attrs["@x"],e.attrs["@y"]) for e in model.attrs["@events"].values())
        allowed, preferred = set(), set()
        for x in range(l,r+1):
            for y in range(t,b+1):
                samples = [image.getpixel((32*x+a,32*y+c)) for a in range(6,27,4) for c in range(6,27,4)]
                if sum(p in palette for p in samples)>=threshold:
                    allowed.add((x,y))
                    if sum(p in PATH for p in samples)>=20:
                        preferred.add((x,y))
        opened = set()
        for dest in sorted(roots):
            opened.update(route((allowed|old)-blocked,start,dest,preferred|old))
        if mid != TOWN:
            check(len(opened-old)==counts[mid],"Unexpected orchard/plaza path length")
        else:
            check(len(opened-old)<=16,"Unexpected Mossui path length")
        for x,y in opened-old:
            i = y*w+x
            check(cells[i]==384 and cells[i+w*h]==cells[i+w*h*2]==0,"Occupied Kitakami layer")
            cells[i] = 385
        data.data = data.data[:20] + struct.pack(f"<{len(cells)}H",*cells)
        free[mid] = (old|opened)-blocked
    return free


def bind_events(maps, free, specs=EVENTS):
    table = []
    template = maps[TOWN].attrs["@events"][1]
    for key,(mid,at,stance,label,landing) in specs.items():
        title = f"Paldea: {label} [QA]"
        events = maps[mid].attrs["@events"]
        check(stance in free[mid] and sum(abs(a-b) for a,b in zip(stance,at))==1, "Unreachable event")
        if key == "kieran":
            event = events[3]
            check(event.attrs["@name"]==title.encode() and (event.attrs["@x"],event.attrs["@y"])==at,
                  "Unexpected Kieran position")
            ask,done = event.attrs["@pages"][0].attrs["@list"]
            check(ask.attrs["@parameters"]==[KIERAN_RUNTIME] and done.attrs["@code"]==0,"Kieran changed")
            ask.attrs["@parameters"] = [b"PaldeaKitakamiSigns.on_kieran(@event_id,get_character(0))"]
        else:
            check(all((e.attrs["@x"],e.attrs["@y"])!=at for e in events.values()),"Occupied field study site")
            event = deepcopy(template)
            eid = max(events,default=0)+1
            event.attrs.update({"@id":eid,"@x":at[0],"@y":at[1],"@name":title.encode()})
            events[eid] = event
            page, = event.attrs["@pages"]
            guard,warp,closing,done = page.attrs["@list"]
            check(page.attrs["@trigger"]==0 and [e.attrs["@code"] for e in (guard,warp,closing,done)]==[111,201,412,0],
                  "Kitakami warp template")
            if landing:
                dest,x,y,face = landing
                check((x,y) in free[dest],"Obstructed landing")
                guard.attrs["@parameters"] = [12,f"PaldeaKitakamiSigns.on_transfer?(@event_id,get_character(0),:{key})".encode()]
                warp.attrs["@parameters"] = [0,dest,x,y,face,0]
            else:
                guard.attrs.update({"@code":355,"@parameters":[f"PaldeaKitakamiSigns.on_sign(@event_id,get_character(0),:{key})".encode()]})
                page.attrs["@list"] = [guard,done]
        table.append(f"{key}:[{mid},[{stance[0]},{stance[1]}].freeze,{json.dumps(title)}.freeze].freeze")
    return ("BLUE_PALDEA_KITAKAMI_SIGNS={"+",\n".join(table)+"}.freeze\n").encode()


def attach(base, files, kitakami):
    verified(kitakami,ARTIFACT)
    index_key,tiles_key = "Data/MapInfos.rxdata","Data/Tilesets.rxdata"
    index,tiles = loads(files[index_key]),loads(files[tiles_key])
    metadata = loads((base/"Data/map_metadata.dat").read_bytes())
    maps,images,rasters = {},{},[]
    def add(key,raw):
        check(key not in files and (not (base/key).exists() or (base/key).read_bytes()==raw),key)
        files[key]=raw

    with ZipFile(kitakami) as z:
        names,roles = loads(z.read(index_key)), loads(z.read(tiles_key))
        raster = z.read("raster.rb").decode("utf8").splitlines()
        for mid in SITES:
            name = f"Data/Map{mid}.rxdata"
            donor = loads(z.read(name))
            if mid==TOWN:
                current = loads(files[name])
                donor.attrs["@tileset_id"] = current.attrs["@tileset_id"]
                check(donor==current,"Mossui preimage")
            else:
                check(mid not in index and mid not in metadata and name not in files and not (base/name).exists(),
                      "Kitakami ID collision")
                role = roles[donor.attrs["@tileset_id"]]
                atlas = f"PaldeaApprovedGeometry{mid}"
                check(role.attrs["@tileset_name"]==atlas.encode() and
                      not any(t and t.attrs["@tileset_name"]==atlas.encode() for t in tiles),atlas)
                tile = f"Graphics/Tilesets/{atlas}.png"
                add(tile,z.read(tile))
                role.attrs["@id"] = donor.attrs["@tileset_id"] = len(tiles)
                tiles.append(role)
                index[mid] = names[mid]
                check(index[mid].attrs["@parent_id"]==0,"Wrong Kitakami parent")
                index[mid].attrs["@order"] = max(v.attrs["@order"] for v in index.values())+1
            maps[mid] = donor
            line, = [v for v in raster if v.startswith(str(mid)+"=>")]
            w,h,boxes = json.loads(line.split("=>",1)[1].rstrip(","))
            check([w,h]==[donor.attrs["@width"],donor.attrs["@height"]],"Raster bounds")
            image = Image.new("RGB",(w*32,h*32))
            if mid!=TOWN:
                rasters.append(line.rstrip(",")+",")
            for j,box in enumerate(boxes):
                key = f"Graphics/Pictures/PaldeaApproved{mid}/{j:03}.png"
                raw = z.read(key)
                if mid!=TOWN:
                    add(key,raw)
                else:
                    check(files[key]==raw,"Mossui background changed")
                with Image.open(io.BytesIO(raw)) as page:
                    image.paste(page.convert("RGB"),box)
            images[mid] = image
        # Use the project's own first facing frame, just like its QA trainer build.
        raw = files["Graphics/Characters/PaldeaQAKieran.png"]
        with Image.open(io.BytesIO(raw)) as image:
            check(image.size==(112,144),"Kieran field sprite")
            stream = io.BytesIO()
            image.crop((0,0,28,36)).resize((112,144),Image.Resampling.NEAREST).save(stream,format="PNG")
            add("Graphics/Trainers/PALDEA_QA_KIERAN.png",stream.getvalue())
    table = bind_events(maps,open_paths(maps,images))
    for mid,model in maps.items():
        raw = serialize(model,EVENT_CLASSES)
        check(loads(raw)==model,"Kitakami map round trip")
        files[f"Data/Map{mid}.rxdata"] = raw
    files[index_key], files[tiles_key] = serialize(index),serialize(tiles)
    check(loads(files[index_key])==index and loads(files[tiles_key])==tiles,"Kitakami world round trip")

    def extend(code):
        marker = "BLUE_PALDEA_RASTER_PLAN={"
        ids = "8031,8063,8064].freeze"
        check(code.count(marker)==1 and code.count(ids)==1,"Missing Kitakami first trip")
        return code.replace(marker,marker+"\n"+"\n".join(rasters)).replace(ids,"8031,8063,8064,8065,8075].freeze")
    plugin = "Plugins/ZZZZ Blue Story and Presentation/RegionStart.rb"
    compiled = "Data/PluginScripts.rxdata"
    files[plugin] = extend(files[plugin].decode("utf8")).encode("utf8")
    files[compiled] = replace_comp(files[compiled],b"RegionStart.rb",extend)
    script = Path(__file__).with_name("dlc_continuation.rb").read_bytes()
    files["Data/MapIDSchoolTrip.rb"] += b"\n"+table+script
