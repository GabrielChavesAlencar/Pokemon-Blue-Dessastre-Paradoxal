"""Apply Gabriel's exact Rota 3 V3 to the disposable Kalos opening."""
from base64 import b64decode
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path

from PIL import Image
from qa.mapid_lab.kalos_r02_authored_kanto import (
    ATLAS_SHA, EVENT_CLASSES, encode, need, sha, table, travel,
)
from scripts.regions.stage import serialize
from server.ruby_marshal import loads

MID, W, H = 5007, 30, 32
PORTS = {5006: ((21,31),(21,30)), 5008: ((7,0),(7,1))}
OLD = {5006: ((12,19),(12,18)), 5008: ((12,0),(12,1))}
FAR = {5006: ((12,0),(12,1)), 5008: ((15,23),(15,22))}
CFG = "Data/blue-mapid-klr04-config.dat"
APPROVED = "0b146d611930c2e8a078ad82ed1402deb1a9036b7e49cf70fbc38d103f898e85"
RGB = "b296429470b2665c0a1ae6c799a79c40fe74bc7f37867440301a34796bb6ff52"
DATA = "fbd6701601b377f6c4bc7fbc84828e25f105afe514e20341eb170e3566e5a48a"
OPEN = {"grass","tall","road","stairs"}
BLOCKED = {"edge","ridge","rock","water","shrub","tree"}


def maprel(mid):
    return f"Data/Map{mid}.rxdata"


def assemble_atlas(src, plan):
    old = Image.open(BytesIO(src)).convert("RGBA")
    kit_raw = b64decode(plan["kit"],validate=True)
    need(sha(kit_raw)=="31225a9730cc01fa2e8d5fd6b965edfe3087bd5438d341f106e59a0aff0ba7b4","custom tile artwork differs")
    kit = Image.open(BytesIO(kit_raw)).convert("RGBA")
    ids = plan["ids"]
    need(old.size==(256,16064) and kit.size==(256,96) and len(ids)==12 and ids==sorted(set(ids)),
         "invalid V3 tile atlas contract")
    end = 384 + old.height//4
    remap = {k:end+i for i,k in enumerate(ids)}
    empty_blocker = end + len(ids)
    atlas = Image.new("RGBA",(256,old.height+64))
    atlas.paste(old)
    for j in range(len(ids)):
        x,y=(j%8)*32,(j//8)*32
        atlas.paste(kit.crop((x,y,x+32,y+32)),(x,old.height+y))
    need(atlas.crop((0,0,*old.size)).tobytes()==old.tobytes(),"source atlas pixel changed")
    return atlas,remap,empty_blocker


def resize_table(sheet,name,size,usage):
    dims, old=table(sheet.attrs[name])
    need(dims==(1,len(old),1,1) and len(old)<=size, "invalid tile table length")
    vals=list(old)+[0]*(size-len(old))
    for tile,value in usage.items():
        vals[tile]=value
    encode(sheet.attrs[name],(1,size,1,1),vals)
    return vals


def texture(route,palette,src,plan):
    context=palette[route.attrs["@tileset_id"]]
    atlas,alias,barrier=assemble_atlas(src,plan)
    tags={}
    base_pass={}
    grid={}
    field=[0]*(W*H*3)
    image=Image.new("RGBA",(W*32,H*32))
    need((plan["width"],plan["height"],len(plan["cells"]))==(W,H,W*H),"invalid approved stage dimensions")
    for i,(role,*art) in enumerate(plan["cells"]):
        y,x=divmod(i,W)
        need(role in OPEN|BLOCKED and 1<=len(art)<=2,"invalid tile role")
        grid[x,y]=role
        for z,tile in enumerate(art):
            t=alias.get(tile,tile)
            need(384<=t<barrier and (tile<5000 or tile in alias),"out-of-atlas tile")
            field[i+z*W*H]=t
            base_pass[t]=0
            tags[t]=2 if t==390 else 0
        if role in BLOCKED:
            field[i+2*W*H]=barrier
        for z in range(3):
            if t:=field[i+z*W*H]:
                qr,qc=divmod(t-384,8)
                image.alpha_composite(atlas.crop((qc*32,qr*32,qc*32+32,qr*32+32)),(x*32,y*32))
    need(sha(image.convert("RGB").tobytes())==RGB,"mounted artwork differs from approved RGB pixels")
    base_pass[barrier]=15
    tags[barrier]=0
    owned=deepcopy(context)
    slot=len(palette)
    graphic="QA_Kalos_Win_R03_Approved_V3"
    owned.attrs.update({"@id":slot,"@name":b"Kalos - Rota 3 V3","@tileset_name":graphic.encode()})
    size=384+atlas.height//4
    passes=resize_table(owned,"@passages",size,base_pass)
    terr=resize_table(owned,"@terrain_tags",size,tags)
    resize_table(owned,"@priorities",size,dict.fromkeys(base_pass,0))
    dry={(x,y) for x,y in grid if all(not passes[t]&15 for z in range(3) if (t:=field[x+y*W+z*W*H]))}
    need(dry=={p for p in grid if grid[p] in OPEN},"foreground collision changed")
    edges={p for p in dry if p[0] in (0,W-1) or p[1] in (0,H-1)}
    need(edges=={p[0] for p in PORTS.values()},"unexpected walkable edge")
    road={p for p in dry if grid[p] in ("road","stairs")}-edges
    south,north=PORTS[5006][1],PORTS[5008][1]
    need(travel(road,south).get(north)==travel(road,north).get(south)==43,"approved road not 43 steps each way")
    need(north not in travel({p for p in road if grid[p]!="stairs"},south),"painted road bypasses the stair")
    need(north in travel({p for p in dry-edges if grid[p]!="tall"},south),"grass became mandatory")
    need(terr[390]==2,"original encounter tile role changed")
    before=route.attrs
    need(table(before["@data"])[0]==(3,25,20,3) and not before["@encounter_list"],"different reviewed source map")
    before.update({"@width":W,"@height":H,"@tileset_id":slot})
    encode(before["@data"],(3,W,H,3),field)
    img=BytesIO()
    atlas.save(img,format="PNG")
    return [*palette,owned], f"Graphics/Tilesets/{graphic}.png",img.getvalue()


def get(row,key):
    return row[key.encode()]


def audit_event(row,obj):
    event=obj.attrs["@events"][get(row,"event")]
    page,=event.attrs["@pages"]
    threshold=tuple(get(row,"threshold"))
    arr=get(row,"arrival")
    target=get(row,"destination")
    c,e=page.attrs["@list"]
    true_cmd=[0,target,*arr,get(row,"direction"),0]
    need((event.attrs["@x"],event.attrs["@y"])==threshold and
         page.attrs["@trigger"]==1 and c.attrs["@code"]==201 and
         c.attrs["@parameters"]==true_cmd and e.attrs["@code"]==0,
         "door is not the attested Player Touch transfer")
    return event,c


def apply(root,fingerprints):
    need(root==root.resolve(strict=True) and root.name=="real-kalos-opening" and
         root.parent.name.startswith("mapid-kalos-r03-approved-"),"requires disposable Kalos stage")
    def read(rel):
        p=root/rel
        need(p.resolve(strict=True)==p and sha(p.read_bytes())==fingerprints[rel],"source drift: "+rel)
        return p.read_bytes()
    maps={mid:loads(read(maprel(mid))) for mid in (5006,MID,5008)}
    originals=deepcopy(maps)
    config=loads(read(CFG))
    cfg_before=deepcopy(config)
    need(get(config,"ids")==list(range(5000,5011)) and len(get(config,"journey"))==21 and
         len(get(config,"doors"))==20 and len(loads(read("Data/MapInfos.rxdata")))==218,
         "opening fixture inventory changed")
    rows={(get(r,"source"),get(r,"destination")):r for r in get(config,"doors")}
    paired={(MID,n) for n in PORTS}|{(n,MID) for n in PORTS}
    need(set(p for p in rows if MID in p)==paired,"unexpected local door graph")
    route=maps[MID]
    need(set(route.attrs["@events"])=={get(rows[MID,n],"event") for n in PORTS},"route has non-opening events")
    for n,(threshold,arrival) in PORTS.items():
        outgoing,incoming=rows[MID,n],rows[n,MID]
        need(tuple(get(outgoing,"threshold"))==OLD[n][0] and tuple(get(incoming,"arrival"))==OLD[n][1] and
             tuple(get(incoming,"threshold"))==FAR[n][0] and tuple(get(outgoing,"arrival"))==FAR[n][1],
             "opening pair is not the reviewed reciprocal connection")
        e,_=audit_event(outgoing,route)
        _,c=audit_event(incoming,maps[n])
        e.attrs["@x"],e.attrs["@y"]=threshold
        c.attrs["@parameters"][2:4]=list(arrival)
        outgoing[b"threshold"]=list(threshold)
        incoming[b"arrival"]=list(arrival)
    oldpal=loads(read("Data/Tilesets.rxdata"))
    name=oldpal[route.attrs["@tileset_id"]].attrs["@tileset_name"].decode("ascii")
    need(name.startswith("QA_Kalos_Win_") and all(c not in name for c in "/\\:"),"unexpected source art path")
    art=read(f"Graphics/Tilesets/{name}.png")
    need(sha(art)==ATLAS_SHA,"original Kanto source art is not authenticated")
    payload=Path(__file__).with_name("kalos_r03_v3_tiles.json").read_bytes()
    need(sha(payload)==DATA,"layout differs from approved V3")
    pal,graphic,png=texture(route,oldpal,art,json.loads(payload))
    targets={maprel(mid):serialize(obj,EVENT_CLASSES) for mid,obj in maps.items()}
    targets.update({CFG:serialize(config),"Data/Tilesets.rxdata":serialize(pal),graphic:png})
    checks={mid:loads(targets[maprel(mid)]) for mid in maps}
    config_check=loads(targets[CFG])
    rows_check={(get(r,"source"),get(r,"destination")):r for r in get(config_check,"doors")}
    need(config_check==config and loads(targets["Data/Tilesets.rxdata"])==pal and pal[:-1]==oldpal,
         "serialized receipt or tileset scope changed")
    for mid,obj in checks.items():
        need(obj==maps[mid],"serialized map differs: "+str(mid))
        for k,v in originals[mid].attrs.items():
            if k!="@events" and (mid!=MID or k not in {"@data","@width","@height","@tileset_id"}):
                need(obj.attrs[k]==v,"base map field drift")
    for a,b in paired:
        audit_event(rows_check[a,b],checks[a])
    for (a,b),row in rows_check.items():
        if (a,b) not in paired:
            need(row in get(cfg_before,"doors"),"unrelated door changed")
    need(not (root/graphic).exists(),"route atlas name collides")
    for rel,val in targets.items():
        p=root/rel
        tmp=p.with_suffix(".approved-r03-pending")
        with tmp.open("xb") as f:
            f.write(val)
    for rel,val in targets.items():
        p=root/rel
        p.with_suffix(".approved-r03-pending").replace(p)
        need(p.read_bytes()==val,"stage write mismatch")
    for rel,v in fingerprints.items():
        if rel not in targets:
            need(sha((root/rel).read_bytes())==v,"unrelated stage file changed: "+rel)
    print("KALOS_R03_APPROVED_V3_APPLIED_QA_OK "+json.dumps({
        "maps":218,"map":MID,"pristine_maps_preserved":215,"reciprocal_passages":4,
        "steps_per_direction":43,"approved_preview_sha256":APPROVED,"mounted_rgb_sha256":RGB,
        "native":False,"release":False,
    },sort_keys=True))
