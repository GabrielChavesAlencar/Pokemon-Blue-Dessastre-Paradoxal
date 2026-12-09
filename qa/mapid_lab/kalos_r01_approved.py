"""Apply approved Rota 1 V1 to the isolated, authenticated Kalos opening."""
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path

from PIL import Image
from qa.mapid_lab.kalos_r02_authored_kanto import ATLAS_SHA,EVENT_CLASSES,encode,need,sha,table,travel
from qa.mapid_lab.kalos_r03_approved import audit_event, get, maprel, CFG, resize_table
from scripts.regions.stage import serialize
from server.ruby_marshal import loads

MID,W,H=5003,11,27
OLD={5002:((7,12),(7,11)), 5004:((12,0),(12,1))}
PORTS={5002:((5,26),(5,25)), 5004:((5,0),(5,1))}
PREVIEW="8ece4ad9b7f4c9a874c9dd003733999b0b5c63a129e8f7fda7abd84a4498f31f"
RGB="d9c3928b27d57b837ff97f9adb95c6d4090e52dd233d6f006ab693dff2b5261f"
TILES="a1b938cdb3dc657b2bbcd45422e501a8d25be6ee7db6b9f8f8d646062b51d93c"


def shape(route,palette,raw,layout):
    atlas=Image.open(BytesIO(raw)).convert("RGBA")
    need(atlas.size==(256,16064) and len(layout)==W*H,"approved atlas or layout dimensions changed")
    end=384+atlas.height//4
    art=Image.new("RGBA",(256,atlas.height+32))
    art.paste(atlas)
    field=[0]*(W*H*3)
    image=Image.new("RGBA",(32*W,32*H))
    used={end}
    path=set()
    for i,cell in enumerate(layout):
        enabled,base,upper=cell
        need(enabled in (0,1) and 384<=base<end and (upper==0 or 384<=upper<end),"bad tile record")
        y,x=divmod(i,W)
        if enabled:path.add((x,y))
        for z,tile in enumerate((base,upper,0 if enabled else end)):
            field[i+z*W*H]=tile
            if tile:
                used.add(tile)
                qr,qc=divmod(tile-384,8)
                image.alpha_composite(art.crop((qc*32,qr*32,qc*32+32,qr*32+32)),(x*32,y*32))
    need(sha(image.convert("RGB").tobytes())==RGB,"staged Rota 1 pixels differ from approved V1")
    owned=deepcopy(palette[route.attrs["@tileset_id"]])
    slot=len(palette)
    name="QA_Kalos_Win_R01_Approved_V1"
    owned.attrs.update({"@id":slot,"@name":b"Kalos - Rota 1 V1","@tileset_name":name.encode("ascii")})
    flags={k:15 if k==end else 0 for k in used}
    size=384+art.height//4
    passes=resize_table(owned,"@passages",size,flags)
    resize_table(owned,"@priorities",size,dict.fromkeys(used,0))
    resize_table(owned,"@terrain_tags",size,dict.fromkeys(used,0))
    dry={(x,y) for y in range(H) for x in range(W) if all(not passes[t]&15 for z in range(3)
             if (t:=field[x+y*W+z*W*H]))}
    need(path==dry,"staged collision differs from V1")
    edges={p for p in dry if p[0] in (0,W-1) or p[1] in (0,H-1)}
    need(edges=={p[0] for p in PORTS.values()},"unexpected accessible boundary")
    south,north=PORTS[5002][1],PORTS[5004][1]
    need(travel(dry-edges,south).get(north)==travel(dry-edges,north).get(south)==24,"dry route size or connectivity changed")
    a=route.attrs
    need(table(a["@data"])[0]==(3,19,13,3) and (a["@width"],a["@height"])==(19,13)
         and not a["@encounter_list"],"different source geometry or encounters")
    a.update({"@width":W,"@height":H,"@tileset_id":slot})
    encode(a["@data"],(3,W,H,3),field)
    buffer=BytesIO()
    art.save(buffer,format="PNG")
    return [*palette,owned],"Graphics/Tilesets/"+name+".png",buffer.getvalue()


def apply(root,fingerprints):
    need(root==root.resolve(strict=True) and root.name=="real-kalos-opening" and
         root.parent.name.startswith("mapid-kalos-r01-approved-"),"requires disposable Kalos source stage")
    def read(rel):
        file=root/rel
        need(file.resolve(strict=True)==file,"unsafe scope path")
        data=file.read_bytes()
        need(sha(data)==fingerprints[rel],"scope drift: "+rel)
        return data
    index=loads(read("Data/MapInfos.rxdata"))
    need(len(index)==218 and {5002,MID,5004}<=index.keys() and
         all(label in index[mid].attrs["@name"] for mid,label in
             ((5002,b"Vaniville"),(MID,b"Rota 1"),(5004,b"Aquacorde"))),"unexpected opening stage IDs")
    maps={mid:loads(read(maprel(mid))) for mid in (5002,MID,5004)}
    pristine=deepcopy(maps)
    config=loads(read(CFG))
    need(get(config,"ids")==list(range(5000,5011)) and len(get(config,"journey"))==21 and
         len(get(config,"doors"))==20,"invalid authentic opening receipt")
    routes=get(config,"doors")
    pairs={(get(r,"source"),get(r,"destination")):r for r in routes}
    changes={(MID,n) for n in PORTS}|{(n,MID) for n in PORTS}
    need(set(x for x in pairs if MID in x)==changes,"unexpected Rota 1 connection")
    route=maps[MID]
    need(set(route.attrs["@events"])=={get(pairs[MID,n],"event") for n in PORTS},"route has unreviewed events")
    before=deepcopy(config)
    for n,(threshold,arrival) in PORTS.items():
        outgoing,incoming=pairs[MID,n],pairs[n,MID]
        need(tuple(get(outgoing,"threshold"))==OLD[n][0] and tuple(get(incoming,"arrival"))==OLD[n][1],
             "original Rota 1 anchors changed")
        event,_=audit_event(outgoing,route)
        _,op=audit_event(incoming,maps[n])
        event.attrs["@x"],event.attrs["@y"]=threshold
        op.attrs["@parameters"][2:4]=list(arrival)
        outgoing[b"threshold"]=list(threshold)
        incoming[b"arrival"]=list(arrival)
    original_palette=loads(read("Data/Tilesets.rxdata"))
    name=original_palette[route.attrs["@tileset_id"]].attrs["@tileset_name"].decode("ascii")
    need(name.startswith("QA_Kalos_Win_") and all(c not in name for c in "/\\:"),"unsafe original atlas path")
    raw=read("Graphics/Tilesets/"+name+".png")
    need(sha(raw)==ATLAS_SHA,"unrecognized Kanto atlas")
    payload=Path(__file__).with_name("kalos_r01_v1_tiles.json").read_bytes()
    need(sha(payload)==TILES,"unrecognized approved V1 tile data")
    palette,artpath,png=shape(route,original_palette,raw,json.loads(payload))
    need(not (root/artpath).exists(),"route-owned atlas exists")
    dests={maprel(mid):serialize(obj,EVENT_CLASSES) for mid,obj in maps.items()}
    dests.update({"Data/Tilesets.rxdata":serialize(palette),CFG:serialize(config),artpath:png})
    readback={mid:loads(dests[maprel(mid)]) for mid in maps}
    config_check=loads(dests[CFG])
    need(config_check==config and loads(dests["Data/Tilesets.rxdata"])==palette and palette[:-1]==original_palette,
         "serialized palette or receipt differs")
    for mid,obj in readback.items():
        need(obj==maps[mid] and not obj.attrs["@encounter_list"],"compiled terrain or encounters changed")
        old=pristine[mid]
        expected={"@events"}|({"@width","@height","@data","@tileset_id"} if mid==MID else set())
        need(all(obj.attrs[k]==value for k,value in old.attrs.items() if k not in expected),"unrelated RPG map data changed")
        events={get(row,"event") for row in routes if get(row,"source")==mid and (mid,get(row,"destination")) in changes}
        need(all(obj.attrs["@events"][k]==e for k,e in old.attrs["@events"].items() if k not in events),"unrelated event changed")
    for row in get(config_check,"doors"):
        a,b=get(row,"source"),get(row,"destination")
        if (a,b) in changes:audit_event(row,readback[a])
        else:need(row in get(before,"doors"),"unrelated route link changed")
    for rel,data in dests.items():
        p=root/rel
        with p.with_suffix(".approved-r01-pending").open("xb") as stream:
            stream.write(data)
    for rel,data in dests.items():
        p=root/rel
        p.with_suffix(".approved-r01-pending").replace(p)
        need(p.read_bytes()==data,"isolated write did not round-trip")
    for rel,expect in fingerprints.items():
        if rel not in dests:
            need(sha((root/rel).read_bytes())==expect,"unrelated file changed")
    print("KALOS_R01_APPROVED_V1_APPLIED_QA_OK "+json.dumps({
        "map":MID,"world_maps":218,"reciprocal_passages":4,"steps_each_way":24,
        "wild_encounters_added":False,"whole_trees":10,"approved_preview_sha256":PREVIEW,
        "mounted_rgb_sha256":RGB,"native":False,"release":False,
    },sort_keys=True))
