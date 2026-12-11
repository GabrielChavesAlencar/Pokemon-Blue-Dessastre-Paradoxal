"""Apply the approved home terrain and the first USUM events to QA map bytes.

Only call this for compiled copies of owned maps 6027/6010. This module
does not install, register global switches, modify saves, or launch the game.
"""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack_from
from server.ruby_marshal import RubyData, loads, text
from stage import serialize
from alola_route01_primary_home import CLASSES, HOME, ROUTE, obj, transfer_event

HERE = Path(__file__).resolve().parent
MATRIX = HERE/'primary_v01/map6027_usum_v01.json'
ART = "611e8943a36fef79977fef53d0cd5814c6ed2271853c59917c351890ec0d6a93"
HOME_SHEET = "4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440"
OUTSIDE_SHEET = "269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650"
SPRITES = {
    "NPC 28": "9ebe8327298629e8d32bde59f5956db29cc77c4b0ea3444e5898ab45fe85135d",
    "POKEMON_Meowth": "97060cda1dd0dda55c72cde6480562bf0fcb8a3eeaf5f1641fbce7a14f6b8528",
    "Object ball": "749ce201df023237c76a5a1621ff21aa474ae04f6f6cb50aa051e43afe10fc7d",
}
SPRITE_ALIASES={"NPC 28":"AlolaV01MomKanto","POKEMON_Meowth":"AlolaV01MeowthKanto","Object ball":"AlolaV01ItemBallKanto"}
HOME_DOOR, HOME_ARRIVAL, ROUTE_DOOR, ROUTE_ARRIVAL = (11,14),(11,13),(42,36),(42,37)
HOME_SPAWN=(17,4)
DIRECTIONS={(1,0),(-1,0),(0,1),(0,-1)}
# Approved Map6010 coordinates, not copied from a 3DS coordinate system.
ITEMS = {101: ("POTION", (14,8)),102: ("PARALYZEHEAL",(9,5))}

def need(cond, msg):
    if not cond:
        raise ValueError(msg)

def digest(raw):return sha256(raw).hexdigest()

def get_matrix(path=MATRIX):
    raw=path.read_bytes().replace(b'\r\n',b'\n')
    need(digest(raw)==ART,'the approved Map6027 art changed')
    a=json.loads(raw)
    need(a['map_id']==HOME and a['size']==[22,16] and a['tile_px']==32 and
         a['tileset_sha256']==HOME_SHEET and a['functional_transfers'] is False,
         'wrong approved home owner or art metadata')
    flat=[t for layer in a['layers'] for t in layer]
    need(len(a['layers'])==3 and all(len(l)==22*16 for l in a['layers']) and
         all(type(t) is int and (t==0 or 384<=t<2392) for t in flat),'invalid tile layout')
    return a,flat

def command(code,*params,indent=0):
    return obj("EventCommand",code=code,indent=indent,parameters=list(params))

def ev(eid,name,where,commands,sprite="",*,through=False,repeats=True):
    def page(sprite,commands,active,through):
        cond=obj("Event::Page::Condition",switch1_valid=False,switch2_valid=False,
                 variable_valid=False,self_switch_valid=active,switch1_id=1,switch2_id=1,
                 variable_id=1,variable_value=0,self_switch_ch=b"A")
        graphic=obj("Event::Page::Graphic",tile_id=0,character_name=sprite.encode('ascii'),
                    character_hue=0,direction=2,pattern=0,opacity=255,blend_type=0)
        route=obj("MoveRoute",repeat=True,skippable=False,list=[obj("MoveCommand",code=0,parameters=[])])
        return obj("Event::Page",condition=cond,graphic=graphic,move_type=0,move_speed=3,
                   move_frequency=3,move_route=route,walk_anime=False,step_anime=False,
                   direction_fix=True,through=through,always_on_top=False,trigger=0,list=commands)
    pages=[page(sprite,commands,False,through)]
    if not repeats:
        pages.append(page("",[command(0)],True,True))
    return obj("Event",id=eid,name=name.encode("utf-8"),x=where[0],y=where[1],pages=pages)

def msg(x):return command(355,("pbMessage("+json.dumps(x,ensure_ascii=False)+")").encode("utf-8"))

def home_events():
    return {
        101:ev(101,'Alola: Mãe',(7,10),[msg('Mãe: Antes de explorar Alola, pegue sua bolsa e seu chapéu no quarto.'),command(0)],'NPC 28'),
        102:ev(102,'Alola: Meowth',(17,12),[msg('Meowth: Miau!'),command(0)],'POKEMON_Meowth'),
        103:ev(103,'Alola: Regras da aventura',(15,3),[msg('As regras da aventura estão abertas sobre a mesa.'),command(0)],through=True),
        104:ev(104,'Alola: Bolsa e chapéu',(20,6),[msg('Você pegou sua bolsa e seu chapéu.'),command(123,b"A",0),command(0)],through=True,repeats=False),
    }

def ball_event(eid,item,xy):
    need(item in {"POTION","PARALYZEHEAL"},"not an approved opening pickup")
    # The last page becomes active only if the native bag accepted the item.
    # A full bag leaves the same ball pending at the same coordinate.
    return ev(eid,f"Alola: item {item}",xy,[
        command(111,12,f"pbItemBall(:{item})".encode("ascii")),
        command(123,b"A",0,indent=1),command(412),command(0)
    ],'Object ball',repeats=False)

def masks(sheet,key,n):
    buf=sheet.attrs[key].data
    need(0<=20+2*n<=len(buf)-2,"tile has no audited table entry")
    return unpack_from("<H",buf,20+2*n)[0]

def layout(raw):
    a=raw.attrs;w,h=a['@width'],a['@height'];buf=a['@data'].data
    need(unpack_from('<5I',buf)==(3,w,h,3,3*w*h),'invalid native tile table')
    cells=unpack_from(f'<{3*w*h}H',buf,20)
    return w,h,[cells[z*w*h:(z+1)*w*h] for z in range(3)]

def dry(raw,sheet):
    w,h,layers=layout(raw)
    ok=set()
    for y in range(1,h-1):
        for x in range(1,w-1):
            ts=[l[x+y*w] for l in layers if l[x+y*w]]
            if ts and all(masks(sheet,'@passages',t)&15==0 and
                          masks(sheet,'@priorities',t)<3 and
                          masks(sheet,'@terrain_tags',t) not in (5,6,7,8,9)
                          for t in ts):
                ok.add((x,y))
    return ok

def connected(start,floor):
    need(start in floor,f"blocked start: {start}")
    todo=deque([start]);seen={start}
    while todo:
        x,y=todo.popleft()
        for a,b in DIRECTIONS:
            p=x+a,y+b
            if p in floor-seen:seen.add(p);todo.append(p)
    return seen

def add_new(data,new):
    old=data.attrs['@events']
    need(not set(old)&set(new),"an event id is occupied")
    pos=lambda e:(e.attrs['@x'],e.attrs['@y'])
    used={pos(e) for e in old.values()}
    provided={pos(e) for e in new.values()}
    need(len(provided)==len(new) and not used&provided,"an event position is occupied")
    old.update(new)

def promote(home_blob,route_blob,*,home_sheet,route_sheet,home_atlas,route_atlas,
            source_sprites,mounted_names):
    need(digest(home_atlas)==HOME_SHEET and digest(route_atlas)==OUTSIDE_SHEET,
         "unexpected Kanto tileset graphics")
    need(text(home_sheet.attrs['@tileset_name']).endswith('Interior general') and
         text(route_sheet.attrs['@tileset_name']).endswith('Outside'),"wrong tileset roles")
    for spr, pin in SPRITES.items():
        need(spr in source_sprites and digest(source_sprites[spr])==pin, f"unauthenticated sprite {spr}")
        need(mounted_names.get(spr) in (spr,SPRITE_ALIASES[spr]), f"{spr}: install/remap contract not verified")
    home,route=loads(home_blob),loads(route_blob)
    for raw,shape,where,target,sheet in (
        (home,(22,16),HOME_DOOR,(ROUTE,*ROUTE_ARRIVAL,2),home_sheet),
        (route,(68,65),ROUTE_DOOR,(HOME,*HOME_ARRIVAL,8),route_sheet)):
        a=raw.attrs
        need((a['@width'],a['@height'])==shape and a['@tileset_id']==sheet.attrs['@id'],
             'native shape or source slot differs')
        need(a['@events'].get(1)==transfer_event(where,target[:3],target[3]),
             'existing route-to-home contract was changed')
    # The old script fixture stays untouched; only this opt-in overlay has the new terrain.
    data,flat=get_matrix()
    h=home.attrs
    h['@data']=RubyData("Table",pack("<5I",3,22,16,3,len(flat))+pack(f"<{len(flat)}H",*flat))
    need(h['@encounter_list']==[],"no wild encounters in the starter home")
    act=home_events()
    home_floor=dry(home,home_sheet)
    for xy in (HOME_SPAWN,HOME_ARRIVAL,HOME_DOOR):
        need(xy in home_floor, f"critical house tile blocked: {xy}")
    mob={(e.attrs['@x'],e.attrs['@y']) for i,e in act.items() if i in (101,102)}
    hf=home_floor-mob
    seen=connected(HOME_SPAWN,hf)
    need({HOME_ARRIVAL,HOME_DOOR}<=seen, "spawn disconnected from Route 1B")
    for e in act.values():
        x,y=e.attrs['@x'],e.attrs['@y']
        need(any((x+dx,y+dy) in seen for dx,dy in DIRECTIONS),"unreachable house interaction")
    def remap_sprites(events):
        for event in events.values():
            for page in event.attrs['@pages']:
                g=page.attrs['@graphic'].attrs
                name=text(g['@character_name'])
                if name:
                    g['@character_name']=mounted_names[name].encode('ascii')
        return events
    add_new(home,remap_sprites(act))
    route_floor=dry(route,route_sheet)
    base=connected(ROUTE_ARRIVAL,route_floor)
    item_cells={xy for _,xy in ITEMS.values()}
    need(item_cells<=base,"road pickup outside reachable dry portion")
    guarded={(14,11),(14,9),(9,10),(42,38)}&base
    remained=connected(ROUTE_ARRIVAL,route_floor-item_cells)
    need(guarded<=remained and all(any((x+dx,y+dy) in remained for dx,dy in DIRECTIONS)
        for x,y in item_cells),"an item blocks travel or cannot be reached")
    add_new(route,remap_sprites({i:ball_event(i,item,xy) for i,(item,xy) in ITEMS.items()}))
    return {HOME:serialize(home,extra_classes=CLASSES),ROUTE:serialize(route,extra_classes=CLASSES)}
