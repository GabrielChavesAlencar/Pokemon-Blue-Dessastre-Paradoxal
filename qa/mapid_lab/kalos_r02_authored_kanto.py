"""Authored MapID Route 2 terrain; paint active Kanto tiles in detached QA only."""
from collections import deque
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct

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
    need(dims in (1,2,3) and count==a*b*c and len(obj.data)==20+2*count,"wrong RGSS Table size")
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


def design():
    """Paint a wooded north approach and three clearings above a southern bridge."""
    bank=[5,5,5,5,5,6,6,6,6,5,5,5,5,6,6,7,7,8,8,10,21,21,21,0,0]
    east=[19,19,18,17,17,18,19,19,18,18,17,17,17,18,19,20,19,18,17,17,22,22,22,20,22]
    spine=[12,12,12,11,10,9,9,9,9,10,10,9,9,9,10,11,11,10,10,12,12,12,12,12,12]
    board={}
    for y in range(HEIGHT):
        for x in range(WIDTH):
            if y in (0,HEIGHT-1) or x in (0,WIDTH-1):
                sign="#"
            elif x<=bank[y]:
                sign="~"
            elif x>=east[y] or (x==east[y]-1 and (2*x+y)%5==0):
                sign="#"
            elif abs(x-spine[y])<=1:
                sign="."
            else:
                sign="g"
            board[x,y]=sign
    for pt in GRASS:
        need(board[pt] not in "#~","grass cannot overlap forest or river")
        board[pt]="G"
    for pt in BRIDGE:
        need(board[pt]=="~","bridge must be over the water")
        board[pt]="="
    for pt in ENDPOINTS:
        board[pt]="."
    return board


def cells_for(board):
    out=[0]*(SIZE*3)
    for (x,y),kind in board.items():
        i=x+y*WIDTH
        out[i]={"#":WOODS[(x+y)%2],"~":WATER,".":PATH,"g":385+(x+2*y)%5,"G":385,"=":STONE}[kind]
        if kind=="G":
            out[i+SIZE]=TALL
    return out


def read(root,name,files):
    p=root/name
    need(p.is_file() and not p.is_symlink() and p.resolve(strict=True)==p,f"missing owned source {name}")
    data=p.read_bytes()
    need(files[name]["sha256"]==sha(data),f"source receipt disagrees for {name}")
    return data


def main(root,scope,out):
    need(root==root.resolve(strict=True) and out.parent==root.parent and not out.exists(),"only an isolated sibling output")
    files=scope["files"]
    overlay="Data/blue-mapid-ib04k-overlay/"
    rel=overlay+"Map5005.rxdata"
    old=read(root,rel,files)
    pristine=loads(old)
    attrs=pristine.attrs
    idx=loads(read(root,"Data/MapInfos.rxdata",files))
    need(len(idx)==991 and MID in idx,"unexpected Kalos MapID table")
    label=idx[MID].attrs["@name"].decode("ascii")
    need("R02" in label or "Rota 2" in label,"unexpected identity of Map5005")
    config=loads(read(root,overlay+"config.dat",files))
    def f(row,key):
        return row[key.encode("ascii")]
    doors=f(config,"doors")
    endpoints={f(row,"destination"):tuple(f(row,"threshold")) for row in doors if f(row,"source")==MID}
    arrivals={f(row,"source"):tuple(f(row,"arrival")) for row in doors if f(row,"destination")==MID}
    need(endpoints=={5004:(12,24),5006:(12,0)} and arrivals=={5004:START,5006:FINISH},
         "refusing to redraw over changed door thresholds or arrivals")
    need(len(attrs["@events"])==2 and (attrs["@width"],attrs["@height"])==(WIDTH,HEIGHT),
         "Map5005 is not the reviewed 23x25 opener")
    dims,_=table(attrs["@data"])
    need(dims==(3,WIDTH,HEIGHT,3),"wrong source layer structure")
    pal_raw=read(root,"Data/Tilesets.rxdata",files)
    palette=loads(pal_raw)
    orig_id=attrs["@tileset_id"]
    original_sheet=palette[orig_id].attrs
    name=original_sheet["@tileset_name"].decode("ascii")
    need(name and all(c not in name for c in "/\\:"),"unsafe tileset name")
    atlas_path=root/"Graphics/Tilesets"/(name+".png")
    art=atlas_path.read_bytes()
    need(atlas_path.resolve(strict=True)==atlas_path and sha(art)==ATLAS_SHA,"not the authenticated Kanto Outside artwork")
    atlas=Image.open(BytesIO(art)).convert("RGBA")
    need(atlas.size==(256,16064),"Kanto artwork dimensions differ")
    _,flags=table(original_sheet["@passages"])
    td,tags=table(original_sheet["@terrain_tags"])
    need(tags[WATER]==6 and tags[TALL]==2 and all(flags[t]&15==15 for t in (*WOODS,WATER)),"wrong Kanto forest/water or grass role")
    need(all(flags[t]&15==0 and tags[t]==0 for t in range(385,390)) and
         flags[STONE]&15==0 and tags[STONE]==0 and flags[TALL]&15==0,"wrong dry Kanto tiles")
    board=design()
    field=cells_for(board)
    need(all(384<=t<min(len(flags),len(tags),384+atlas.height//4) for t in set(field)-{0}),"tile outside Kanto atlas")
    dry={(x,y) for x,y in board if all(flags[field[x+y*WIDTH+z*SIZE]]&15==0
         for z in range(3) if field[x+y*WIDTH+z*SIZE])}
    need(dry=={pt for pt,c in board.items() if c not in "#~"},"terrain collision differs after painting")
    on_route=dry-{(12,0),(12,24)}
    forward,backward=travel(on_route,START),travel(on_route,FINISH)
    need(FINISH in forward and START in backward and len(forward)==len(on_route),"dry route fragmented")
    need(FINISH not in travel(on_route-BRIDGE,START),"the bridge can be bypassed across water")
    need(FINISH in travel(on_route-GRASS,START),"mandatory tall grass unexpectedly blocks the main trail")

    # Water decor stays impassable and does not introduce a Surf tile in this route.
    # Reserve no global ID; append a clone to this isolated candidate palette only.
    owned=deepcopy(palette[orig_id])
    owner_slot=len(palette)
    owned.attrs["@id"]=owner_slot
    owned.attrs["@name"]=b"QA Kalos - Rota 2 Avance Trail"
    tag_copy=list(tags)
    tag_copy[WATER]=0
    encode(owned.attrs["@terrain_tags"],td,tag_copy)
    changed=deepcopy(pristine)
    changed.attrs["@tileset_id"]=owner_slot
    encode(changed.attrs["@data"],dims,field)
    new_map=serialize(changed,EVENT_CLASSES)
    new_pal=serialize([*palette,owned])
    check=loads(new_map)
    check_pal=loads(new_pal)
    need(check.attrs["@tileset_id"]==owner_slot and table(check.attrs["@data"])[1]==tuple(field),
         "route table failed native-format round trip")
    need(all(check.attrs[k]==v for k,v in attrs.items() if k not in ("@data","@tileset_id")) and check_pal[:-1]==palette,
         "unrelated map data, events or shared palette changed")
    need(check_pal[-1].attrs["@passages"]==original_sheet["@passages"] and
         check_pal[-1].attrs["@priorities"]==original_sheet["@priorities"],"clone altered collision or draw priority")
    result_tags=table(check_pal[-1].attrs["@terrain_tags"])[1]
    need(result_tags[WATER]==0 and result_tags[TALL]==2 and
         {i for i,(a,b) in enumerate(zip(tags,result_tags,strict=True)) if a!=b}=={WATER},"wrong local terrain tag edit")
    canvas=Image.new("RGBA",(WIDTH*32,HEIGHT*32))
    for y in range(HEIGHT):
        for x in range(WIDTH):
            for z in range(3):
                tile=field[x+y*WIDTH+z*SIZE]
                if tile:
                    row,col=divmod(tile-384,8)
                    cell=atlas.crop((col*32,row*32,(col+1)*32,(row+1)*32))
                    canvas.alpha_composite(cell,(x*32,y*32))
    buffer=BytesIO()
    canvas.save(buffer,format="PNG")
    out.mkdir()
    payload={"Map5005.rxdata":new_map,"Tilesets.rxdata":new_pal,"route-5005-preview.png":buffer.getvalue(),
             "layout.txt":("\n".join("".join(board[x,y] for x in range(WIDTH)) for y in range(HEIGHT))+"\n").encode("ascii")}
    for name,data in payload.items():
        target=out/name
        with target.open("xb") as file:
            file.write(data)
        need(target.read_bytes()==data,"detached candidate writeback differs")
    need(read(root,rel,files)==old and read(root,"Data/Tilesets.rxdata",files)==pal_raw,"source was modified")
    print("KALOS_R02_AUTHORED_KANTO_TILEMAP_OK "+json.dumps({
        "map_id":MID,"width":WIDTH,"height":HEIGHT,"preserved_doors":2,"source_maps":991,
        "bridge_cells":len(BRIDGE),"grass_cells":len(GRASS),"water_cells":sum(c=="~" for c in board.values()),
        "steps_each_way":[forward[FINISH],backward[START]],"dry_component":len(on_route),"surf_added":False,
        "atlas_sha256":ATLAS_SHA,"candidate_sha256":{k:sha(v) for k,v in payload.items()},
        "installed":False,"preview_uploaded":False,"native":False,
    },sort_keys=True))
