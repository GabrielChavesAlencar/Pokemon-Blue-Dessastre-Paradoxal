"""Authored MapID Route 2 terrain; paint active Kanto tiles in detached QA only."""
from collections import deque
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct
import sys

from PIL import Image
from scripts.regions.stage import serialize
from server.ruby_marshal import loads

MID, WIDTH, HEIGHT = 5005, 23, 25
SIZE = WIDTH * HEIGHT
BRIDGE = {(x, y) for y in (20, 21, 22) for x in (11, 12, 13)}
ENDPOINTS = {(12, 0), (12, 1), (12, 23), (12, 24)}
START, FINISH = (12, 23), (12, 1)
GRASS = {(x, y) for y in (5, 6, 11, 12, 17, 18) for x in range(10, 15)}
WOODS, WATER, PATH, TALL, STONE = (808, 809), 1072, 401, 390, 401
ATLAS_SHA = "269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650"
EVENT_CLASSES = ("RPG::Event","RPG::Event::Page","RPG::Event::Page::Condition",
                 "RPG::Event::Page::Graphic","RPG::EventCommand","RPG::MoveRoute","RPG::MoveCommand")
SIDES = ((0,-1),(1,0),(0,1),(-1,0))


def sha(data):
    return sha256(data).hexdigest()


def need(ok, message):
    if not ok:
        raise ValueError(message)


def table(obj):
    dims, a, b, c, count = struct.unpack_from("<5I",obj.data)
    need((dims, count, len(obj.data)) == (dims, a*b*c, 20 + 2*count), "wrong RGSS Table size")
    return (dims, a, b, c), struct.unpack_from(f"<{count}H",obj.data,20)


def encode(obj, dims, data):
    values=tuple(data)
    obj.data=struct.pack("<5I",*dims,len(values))+struct.pack(f"<{len(values)}H",*values)


def travel(dry,start):
    need(start in dry,"start is not walkable")
    queue=deque([start])
    reached={start:0}
    while queue:
        x,y=queue.popleft()
        for dx,dy in SIDES:
            nxt=x+dx,y+dy
            if nxt in dry and nxt not in reached:
                reached[nxt]=reached[(x,y)]+1
                queue.append(nxt)
    return reached


TREE_GROUPS = (
    ((824,825,826),(856,857,858),(864,865,866),(888,889,890)),
    ((824,825,826),(875,876,877),(883,884,885),(891,892,893)),
)
TREE_ORIGINS = ((6,1,0),(19,1,1),(16,4,0),(19,6,1),(16,9,0),
                (19,11,1),(16,15,1),(19,16,0))


def tree_stamps():
    tiles={}
    for x,y,variant in TREE_ORIGINS:
        group=TREE_GROUPS[variant]
        for dy,row in enumerate(group):
            for dx,t in enumerate(row):
                key=(x+dx,y+dy)
                need(1<=key[0]<WIDTH-1 and 1<=key[1]<HEIGHT-1 and key not in tiles,
                     "one complete tree overhangs a map edge or crosses a neighbor")
                tiles[key]=t
    need(len(tiles)==len(TREE_ORIGINS)*12,"one whole tree is missing a tile")
    return tiles


def design():
    """Two obvious approaches, with whole Kanto trees instead of cut canopy."""
    bank=[0,3,4,5,5,6,6,6,6,5,5,5,5,6,6,7,7,8,8,8,21,21,21,0,0]
    spine=[12,12,12,12,11,10,9,9,9,10,10,9,9,9,10,11,11,10,10,12,12,12,12,12,12]
    board={}
    for y in range(HEIGHT):
        for x in range(WIDTH):
            if y in (0,HEIGHT-1) or x in (0,WIDTH-1):
                sign="#"
            elif x<=bank[y]:
                sign="~"
            elif abs(x-spine[y])<=1:
                sign="."
            else:
                sign="g"
            board[x,y]=sign
    for pt in GRASS:
        need(board[pt] not in "#~","grass cannot overlap perimeter or river")
        board[pt]="G"
    for pt in BRIDGE:
        need(board[pt]=="~","bridge must be over the water")
        board[pt]="="
    for pt in ENDPOINTS:
        board[pt]="."
    for y in (0,HEIGHT-1):
        for x in (11,13):
            board[x,y]="S"
    for x,y in ((9,2),(15,2),(10,3),(14,3),(15,14)):
        need(board[x,y] in "g.","a shrub would block water or grass")
        board[x,y]="S"
    for pt in tree_stamps():
        need(board[pt] in "g#","tree covers water or an approach")
        board[pt]="T"
    dry={pt for pt,val in board.items() if val not in "#~TS"}
    stranded=dry-set(travel(dry,START))
    for x,y in stranded:
        board[x,y]="~" if x<6 and y<4 else "S"
    return board


def cells_for(board):
    out=[0]*(SIZE*3)
    trees=tree_stamps()
    def water(pt):
        return board.get(pt) in ("~","=")
    shore={
        (False,False,True,True):1077,(True,False,False,True):1079,
        (False,True,True,False):1093,(True,True,False,False):1095,
        (True,False,True,True):1078,(False,True,True,True):1085,
        (True,True,False,True):1087,(True,True,True,False):1094,
    }
    for (x,y),kind in board.items():
        i=x+y*WIDTH
        if kind=="~":
            around=tuple(water(pt) for pt in ((x-1,y),(x,y-1),(x+1,y),(x,y+1)))
            out[i]=shore.get(around,1086)
        elif kind=="=":
            out[i]=(1928,1930,1932)[x-11]
        else:
            out[i]={"#":1068,".":490,"g":385+(x+2*y)%5,"G":385,"T":385,"S":385}[kind]
        if kind=="G":
            out[i+SIZE]=TALL
        elif kind=="T":
            out[i+SIZE]=trees[x,y]
        elif kind=="S":
            out[i+SIZE]=859
    return out


def read(root,name,files):
    p=root/name
    need(p.is_file() and not p.is_symlink() and p.resolve(strict=True)==p,f"missing owned source {name}")
    data=p.read_bytes()
    need(files[name]["sha256"]==sha(data),f"source receipt disagrees for {name}")
    return data


def apply_approved(root, scope, out, *, standalone=False):
    """Apply the approved terrain to an authenticated isolated stage, never the live game."""
    need(root==root.resolve(strict=True) and out.parent==root.parent and not out.exists(),
         "only an isolated sibling output")
    files=scope["files"]
    rel=("Data/Map5005.rxdata" if standalone else "Data/blue-mapid-ib04k-overlay/Map5005.rxdata")
    cfg=("Data/blue-mapid-klr04-config.dat" if standalone else "Data/blue-mapid-ib04k-overlay/config.dat")
    mapinfo="Data/MapInfos.rxdata"
    palettes="Data/Tilesets.rxdata"
    old=read(root,rel,files)
    original_idx=read(root,mapinfo,files)
    old_pal=read(root,palettes,files)
    pristine=loads(old)
    attrs=pristine.attrs
    idx=loads(original_idx)
    need(len(idx)==(218 if standalone else 991) and MID in idx,
         "unexpected Kalos MapID table")
    label=idx[MID].attrs["@name"].decode("ascii")
    need("R02" in label or "Rota 2" in label,"unexpected identity of Map5005")
    config=read(root,cfg,files)
    ports=loads(config)
    def f(row,key):
        return row[key.encode("ascii")]
    doors=f(ports,"doors")
    need(len(doors)==20 and len(f(ports,"journey"))==21,"wrong Kalos opening receipt")
    outgoing=[row for row in doors if f(row,"source")==MID]
    incoming=[row for row in doors if f(row,"destination")==MID]
    endpoints={f(row,"destination"):tuple(f(row,"threshold")) for row in outgoing}
    arrivals={f(row,"source"):tuple(f(row,"arrival")) for row in incoming}
    need(endpoints=={5004:(12,24),5006:(12,0)} and arrivals=={5004:START,5006:FINISH},
         "refusing to redraw over different door thresholds or arrivals")
    need(set(attrs["@events"])=={f(row,"event") for row in outgoing} and
         len(attrs["@events"])==2 and (attrs["@width"],attrs["@height"])==(WIDTH,HEIGHT),
         "Map5005 is not the reviewed 23x25 opener")
    for row in outgoing:
        event=attrs["@events"][f(row,"event")]
        page,=event.attrs["@pages"]
        ops=[(op.attrs["@code"],op.attrs["@parameters"]) for op in page.attrs["@list"]]
        need((event.attrs["@x"],event.attrs["@y"])==tuple(f(row,"threshold")) and
             page.attrs["@trigger"]==1 and ops==[(201,[0,f(row,"destination"),*f(row,"arrival"),f(row,"direction"),0]),(0,[])],
             "original opening event does not match its real Player Touch command")
    dims,_=table(attrs["@data"])
    need(dims==(3,WIDTH,HEIGHT,3),"wrong source layer structure")

    palette=loads(old_pal)
    orig_id=attrs["@tileset_id"]
    original_sheet=palette[orig_id].attrs
    graphic=original_sheet["@tileset_name"].decode("ascii")
    need(graphic and all(c not in graphic for c in "/\\\\:"),"unsafe tileset name")
    atlas_path=root/"Graphics/Tilesets"/(graphic+".png")
    atlas_raw=atlas_path.read_bytes()
    need(atlas_path.resolve(strict=True)==atlas_path and sha(atlas_raw)==ATLAS_SHA,
         "not the authenticated Kanto Outside artwork")
    atlas=Image.open(BytesIO(atlas_raw)).convert("RGBA")
    need(atlas.size==(256,16064),"Kanto artwork dimensions differ")

    board=design()
    field=cells_for(board)
    original_dims,flags=table(original_sheet["@passages"])
    td,tags=table(original_sheet["@terrain_tags"])
    pri_dims,priorities=table(original_sheet["@priorities"])
    used=set(field)-{0}
    need(all(384<=t<min(len(flags),len(tags),len(priorities),384+atlas.height//4) for t in used),
         "tile outside Kanto atlas")
    water={1077,1078,1079,1085,1086,1087,1093,1094,1095}
    no_walk=water | {1068,859} | set(tree_stamps().values())
    walk=set(range(385,390)) | {490,1928,1930,1932,TALL}
    need(not (no_walk & walk) and used <= no_walk | walk and tags[TALL]==2,
         "unexpected illustrated tile role")
    # Only the approved route uses this clone. No shared tile, map, sprite or
    # RPG event is modified. Role bits come from the exact displayed layout.
    owned=deepcopy(palette[orig_id])
    slot=len(palette)
    owned.attrs["@id"]=slot
    owned.attrs["@name"]=b"Kalos - Rota 2 Avance Trail"
    passability=list(flags)
    terrain=list(tags)
    priority=list(priorities)
    for tile in used:
        passability[tile]=15 if tile in no_walk else 0
        terrain[tile]=2 if tile==TALL else 0
        if tile in walk or tile in water or tile==1068:
            priority[tile]=0
    encode(owned.attrs["@passages"],original_dims,passability)
    encode(owned.attrs["@terrain_tags"],td,terrain)
    encode(owned.attrs["@priorities"],pri_dims,priority)
    for points in (ENDPOINTS,GRASS,BRIDGE):
        need(all(board[pt] in ".G=" for pt in points),"an entrance, crossing or grass patch moved")
    dry={(x,y) for x,y in board if all(passability[field[x+y*WIDTH+z*SIZE]]&15==0
         for z in range(3) if field[x+y*WIDTH+z*SIZE])}
    need(dry=={pt for pt,c in board.items() if c not in "#~TS"},"painted collision differs from viewed plan")
    active=dry-{(12,0),(12,24)}
    there,back=travel(active,START),travel(active,FINISH)
    need(set(there)==active and there[FINISH]==back[START]==22,"dry route or accepted approaches changed")
    need(FINISH not in travel(active-BRIDGE,START) and FINISH in travel(active-GRASS,START),
         "bridge was bypassed, or the grass became mandatory")
    need({(x,y) for x,y in dry if x in (0,WIDTH-1) or y in (0,HEIGHT-1)}==set(endpoints.values()),
         "unexpected walkable map exit")
    changed=deepcopy(pristine)
    changed.attrs["@tileset_id"]=slot
    encode(changed.attrs["@data"],dims,field)
    new_map=serialize(changed,EVENT_CLASSES)
    new_pal=serialize([*palette,owned])
    check=loads(new_map)
    check_pal=loads(new_pal)
    need(check.attrs["@tileset_id"]==slot and table(check.attrs["@data"])[1]==tuple(field) and
         all(check.attrs[k]==v for k,v in attrs.items() if k not in ("@data","@tileset_id")) and
         check_pal[:-1]==palette and check_pal[-1]==owned,"route or palette failed round trip")

    out.mkdir()
    preview=Image.new("RGBA",(WIDTH*32,HEIGHT*32),(58,103,58,255))
    for y in range(HEIGHT):
        for x in range(WIDTH):
            for z in range(3):
                tile=field[x+y*WIDTH+z*SIZE]
                if tile:
                    row,col=divmod(tile-384,8)
                    preview.alpha_composite(atlas.crop((col*32,row*32,(col+1)*32,(row+1)*32)),(x*32,y*32))
    png=BytesIO()
    preview.save(png,format="PNG")
    (out/"route-5005-preview.png").write_bytes(png.getvalue())
    (out/"Map5005.rxdata").write_bytes(new_map)
    (out/"Tilesets.rxdata").write_bytes(new_pal)
    need(read(root,rel,files)==old and read(root,palettes,files)==old_pal,"source changed before applying approved delta")
    # Two replacements in an isolated stage. A failed job never promotes this stage.
    targets={rel:new_map,palettes:new_pal}
    for name,raw in targets.items():
        file=root/name
        pending=file.with_suffix(".approved-r02-tmp")
        with pending.open("xb") as dst:
            dst.write(raw)
        need(pending.read_bytes()==raw,"temporary approved bytes changed")
    for name in targets:
        file=root/name
        file.with_suffix(".approved-r02-tmp").replace(file)
    need(all((root/name).read_bytes()==raw for name,raw in targets.items()) and
         read(root,cfg,files)==config and read(root,mapinfo,files)==original_idx,
         "isolated apply changed a route dependency")
    result={"mapid":MID,"width":WIDTH,"height":HEIGHT,"doors_preserved":2,
            "trees_complete":len(TREE_ORIGINS),"trees_clipped":0,
            "steps_each_way":[there[FINISH],back[START]],"bridge_cells":len(BRIDGE),
            "grass_cells":len(GRASS),"surf_added":False,"source_maps":len(idx),
            "applied_to_disposable_stage":True,
            "approved_preview_sha256":"665c85f55c3b2b20ff6e38ed7dcc4cfb011cbf876f0667fd98bb982e5ab221fe",
            "map_sha256":sha(new_map),"palette_sha256":sha(new_pal),
            "native":False,"installer":False,"release":False}
    print("KALOS_R02_APPROVED_V3_APPLIED_QA_OK "+json.dumps(result,sort_keys=True))
    return result
