"""Plan authored base-game content on the already-proven Rota 1B map."""
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_primary_v01_zones import CERT, native_cells
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

# Actors share the region's already authenticated provisional Kanto sprites.
ROWS={
    8:("Kevin",(48,42),(47,42),6,"AlolaV01KukuiKanto",50),
    9:("Madison",(57,48),(57,47),2,"AlolaV01LillieKanto",115),
    10:("Natasha",(62,55),(61,55),6,"AlolaV01LillieKanto",190),
}
ITEM_TILE=(56,43)
ITEM_APPROACH=(55,43)
HOME=(42,37)
LANDMARKS={(14,45),(30,44),(53,55),(42,38),(8,4)}
TALK=b"BlueAlolaV01Outskirts.interact"
READY=b"BlueAlolaV01Outskirts.item_ready?"

def wire_outskirts(blob,sheet):
    m=loads(blob)
    before=dict(m.attrs["@events"])
    geometry=layout(m)
    need(geometry[:2]==(68,65) and sorted(before)==[1,2,3,4,5,6,7,101,102],
         "wrong approved Route 1B base")
    floor=dry(m,sheet)-{(e.attrs["@x"],e.attrs["@y"]) for e in before.values()}
    with CERT.open(encoding="ascii",newline="") as src:
        wild=native_cells(src)
    footprint={data[1] for data in ROWS.values()}|{ITEM_TILE}
    approaches={data[2] for data in ROWS.values()}|{ITEM_APPROACH}
    baseline=connected(HOME,floor)
    room=connected(HOME,floor-footprint)
    need(footprint<=baseline and baseline-room==footprint and not (footprint|approaches)&wild and
         approaches|LANDMARKS<=room,"placement removes a route or covered terrain")
    dirs={6:(1,0),2:(0,1)}
    updates={}
    for i,(name,actor,approach,face,sprite,hue) in ROWS.items():
        dx,dy=dirs[face]
        need((approach[0]+dx,approach[1]+dy)==actor,"trainer interaction not adjacent")
        updates[i]=ev(i,"Alola V01: "+name,actor,[command(355,TALK),command(0)],sprite)
        sprite_data=updates[i].attrs["@pages"][0].attrs["@graphic"].attrs
        sprite_data.update({"@direction":10-face,"@character_hue":hue})
    updates[103]=ev(103,"Alola V01: Awakening",ITEM_TILE,
        [command(111,12,READY),command(111,12,b"pbItemBall(:AWAKENING)",indent=1),
         command(123,b"A",0,indent=2),command(412,indent=1),command(412),command(0)],
        "AlolaV01ItemBallKanto",repeats=False)
    add_new(m,updates)
    compiled=serialize(m,extra_classes=CLASSES)
    after=loads(compiled)
    need(after==m and layout(after)==geometry and all(after.attrs["@events"][i]==e for i,e in before.items()),
         "outskirts candidates altered prior map content")
    stops={"home":HOME,"kevin":ROWS[8][2],"madison":ROWS[9][2],"natasha":ROWS[10][2],
           "item":ITEM_APPROACH,"lab":(53,55)}
    journeys={}
    for a,b in (("lab","kevin"),("kevin","item"),("item","madison"),("madison","natasha"),("natasha","item")):
        journeys[f"{a}-{b}"]=path(stops[a],stops[b],room)
    return compiled,journeys
