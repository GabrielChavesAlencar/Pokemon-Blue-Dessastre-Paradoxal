"""Reveler's Road and Kitakami Hall after the western fieldwork in Mossui."""
from copy import deepcopy
import io
import json
import struct
from zipfile import ZipFile

from PIL import Image, ImageDraw

from scripts.mapid_windows.celadon_windows import check, verified, loads, serialize, replace_comp
from scripts.mapid_windows.dlc_continuation import (
    ARTIFACT, EVENT_CLASSES, TOWN, ROAD, HALL, PATH, GRASS, SITES, open_paths, bind_events,
)

# docs/mapas-aprovados/paldea/exteriores/47-kitakami-hall/mapa.png @ e0634cac
HALL_SHA = "cb7bcf8d4ce3bf96dc638df2532ba7dc319684f014561b9653b0d03c0a1e542e"
SITES_EAST = {
    TOWN:SITES[TOWN],
    ROAD:("revelers_road","46-revelers-road",(9,37,15,45),(30,17),PATH|GRASS|{(172,175,176)},23),
    HALL:("kitakami_hall","47-kitakami-hall",(4,18,6,24),(11,22),PATH|GRASS|
          {(199,190,170),(177,163,148),(223,211,185),(121,109,92)},24),
}
EVENTS_EAST = {
    "mossui_reveler":(TOWN,(26,16),(25,16),"Mossui bridge toward Reveler's Road",(ROAD,10,44,6)),
    "reveler_mossui":(ROAD,(9,44),(10,44),"Reveler's Road bridge toward Mossui",(TOWN,25,16,4)),
    "reveler_hall":(ROAD,(31,17),(31,18),"Reveler's Road path toward Kitakami Hall",(HALL,13,23,8)),
    "hall_reveler":(HALL,(13,24),(13,23),"Kitakami Hall path toward Reveler's Road",(ROAD,31,18,2)),
    "hall_sign":(HALL,(7,8),(7,9),"Second sign: Kitakami Hall",None),
}


def png(image):
    buffer = io.BytesIO()
    image.save(buffer,format="PNG")
    return buffer.getvalue()


def board():
    # The same field sign as stage_approved_kitakami_signs.
    image = Image.new("RGBA",(128,128))
    draw = ImageDraw.Draw(image)
    for y in range(0,128,32):
        for x in range(0,128,32):
            draw.rectangle((x+13,y+15,x+18,y+29),fill="#6f5d4f")
            draw.rectangle((x+5,y+8,x+26,y+17),fill="#405760",outline="#aab8b8")
            draw.line((x+9,y+12,x+22,y+12),fill="#b2c4c2",width=2)
    return png(image)


def hall_map(template, image):
    check(image.size==(832,832),"Hall dimensions changed")
    model = deepcopy(template)
    check(not model.attrs["@events"] and not model.attrs["@encounter_list"],"Occupied template")
    palette = {(201,184,135),(194,176,122),(199,190,170),(152,172,100),(152,180,105)}
    allowed = {(x,y) for x in range(11,17) for y in range(20,25) if
               sum(image.getpixel((x*32+i,y*32+j)) in palette
                   for i in range(6,27,4) for j in range(6,27,4))>=28}
    queue = [(11,22)]
    check(queue[0] in allowed,"Hall entrance")
    for x,y in queue:
        for xy in [(x+1,y),(x-1,y),(x,y+1),(x,y-1)]:
            if xy in allowed and xy not in queue:
                queue.append(xy)
    check(len(queue)==14 and (16,20) in queue,"Unverified entrance geometry")
    cells = [385 if (x,y) in queue else 384 for y in range(26) for x in range(26)] + [0]*1352
    model.attrs["@width"] = model.attrs["@height"] = 26
    model.attrs["@data"].data = struct.pack("<5I2028H",3,26,26,3,2028,*cells)
    return model


def attach(base,files,kitakami,hall):
    verified(kitakami,ARTIFACT)
    art = Image.open(io.BytesIO(verified(hall,HALL_SHA))).convert("RGBA")
    index_key,tiles_key = "Data/MapInfos.rxdata","Data/Tilesets.rxdata"
    index,tiles = loads(files[index_key]),loads(files[tiles_key])
    metadata = loads((base/"Data/map_metadata.dat").read_bytes())
    maps = {TOWN:loads(files["Data/Map8063.rxdata"])}
    images = {HALL:art.convert("RGB")}
    rasters = []

    def add(key,raw):
        check(key not in files and (not (base/key).exists() or (base/key).read_bytes()==raw),key)
        files[key] = raw

    with ZipFile(kitakami) as z:
        raster = z.read("raster.rb").decode("utf8").splitlines()
        maps[ROAD] = loads(z.read("Data/Map8074.rxdata"))
        maps[HALL] = hall_map(maps[ROAD],images[HALL])
        row = loads(z.read(tiles_key))[maps[ROAD].attrs["@tileset_id"]]
        info = loads(z.read(index_key))[ROAD]
        check(row.attrs["@tileset_name"]==b"PaldeaApprovedGeometry8074","Road geometry")
        for mid in [TOWN,ROAD]:
            line, = [s for s in raster if s.startswith(f"{mid}=>")]
            line = line.removesuffix("}.freeze")
            w,h,boxes = json.loads(line.split("=>",1)[1].rstrip(","))
            im = Image.new("RGB",(32*w,32*h))
            for j,box in enumerate(boxes):
                key = f"Graphics/Pictures/PaldeaApproved{mid}/{j:03}.png"
                raw = z.read(key)
                if mid==ROAD:
                    add(key,raw)
                else:
                    check(files[key]==raw,"Mossui background")
                with Image.open(io.BytesIO(raw)) as page:
                    im.paste(page.convert("RGB"),box)
            # Exclude the attached community centre interior from seam comparison.
            images[mid] = im.crop((0,0,960,1024)) if mid==TOWN else im
            if mid==ROAD:
                rasters.append(line.rstrip(",")+",")
        for mid in [ROAD,HALL]:
            key = f"Data/Map{mid}.rxdata"
            check(mid not in index and mid not in metadata and key not in files and not (base/key).exists(),
                  "Eastern Kitakami ID occupied")
            atlas = f"PaldeaApprovedGeometry{mid}".encode()
            check(not any(t and t.attrs["@tileset_name"]==atlas for t in tiles),"Used tileset")
            role = deepcopy(row)
            role.attrs.update({"@id":len(tiles),"@name":atlas,"@tileset_name":atlas})
            maps[mid].attrs["@tileset_id"] = len(tiles)
            tiles.append(role)
            name = deepcopy(info)
            name.attrs["@order"] = max(v.attrs["@order"] for v in index.values())+1
            if mid==HALL:
                name.attrs["@name"] = b"Kitakami Hall [QA]"
            index[mid] = name
            add(f"Graphics/Tilesets/{atlas.decode()}.png",z.read("Graphics/Tilesets/PaldeaApprovedGeometry8074.png"))
    boxes = []
    for y in (0,512):
        for x in (0,512):
            box = (x,y,min(x+512,832),min(y+512,832))
            add(f"Graphics/Pictures/PaldeaApproved8073/{len(boxes):03}.png",png(art.crop(box)))
            boxes.append(box)
    rasters.append("8073=>"+json.dumps([26,26,boxes])+",")
    add("Graphics/Characters/PaldeaQAKitakamiSign.png",board())
    free = open_paths(maps,images,SITES_EAST,EVENTS_EAST,
                      [(ROAD,TOWN,-15,28,458,480),(ROAD,HALL,18,-5,531,546)],{ROAD:51,HALL:24})
    table = bind_events(maps,free,EVENTS_EAST)
    maps[HALL].attrs["@events"][2].attrs["@pages"][0].attrs["@graphic"].attrs["@character_name"] = b"PaldeaQAKitakamiSign"
    for mid,model in maps.items():
        raw = serialize(model,EVENT_CLASSES)
        check(loads(raw)==model,"Eastern Kitakami map round trip")
        files[f"Data/Map{mid}.rxdata"] = raw
    files[index_key],files[tiles_key] = serialize(index),serialize(tiles)
    check(loads(files[index_key])==index and loads(files[tiles_key])==tiles,"Kitakami world round trip")
    def extend(code):
        marker = "BLUE_PALDEA_RASTER_PLAN={"
        ids = "8063,8064,8065,8075].freeze"
        check(code.count(marker)==1 and code.count(ids)==1,"Missing western field study")
        return code.replace(marker,marker+"\n"+"\n".join(rasters)).replace(ids,"8063,8064,8065,8073,8074,8075].freeze")
    plugin = "Plugins/ZZZZ Blue Story and Presentation/RegionStart.rb"
    compiled = "Data/PluginScripts.rxdata"
    files[plugin] = extend(files[plugin].decode("utf8")).encode("utf8")
    files[compiled] = replace_comp(files[compiled],b"RegionStart.rb",extend)
    key = "Data/MapIDSchoolTrip.rb"
    marker = b"BLUE_PALDEA_KITAKAMI_SIGNS={"
    check(files[key].count(marker)==1 and table.startswith(marker),"Fieldwork table")
    files[key] = files[key].replace(marker,table.removesuffix(b"}.freeze\n")+b",\n")
