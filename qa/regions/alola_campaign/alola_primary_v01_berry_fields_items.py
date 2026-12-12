"""Mount the approved Fields surface pickups without changing terrain or the house."""
from alola_primary_v01_opening import add_new, command, dry, ev, layout, need
from alola_primary_v01_berry_fields import B_STAND, O_TILE, MAP
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

# Coordinates follow the corresponding original landmark as closely as possible
# on the authored five-bed adaptation, not original game's pixel coords.
ROWS={
  4:("SILVERPOWDER",(28,5),(28,4),2,True),
  5:("BIGMUSHROOM",(3,25),(3,24),2,True),
  6:("PARALYZEHEAL",(2,26),(1,26),6,False),
  7:("REPEL",(23,24),(22,24),6,False),
}
STICKER=(8,(28,9),(28,10),8)
DIFF={2:(0,1),4:(-1,0),6:(1,0),8:(0,-1)}
SPRITE="AlolaV01ItemBallKanto"
ADHESIVE="Alola V01: Adesivo dos Campos"

def mount(blob,sheet):
    m=loads(blob)
    geometry=layout(m)
    before=dict(m.attrs["@events"])
    need(geometry[:2]==(36,31) and set(before)=={1,2,3},"unexpected Berry Fields predecessor")
    fl=dry(m,sheet)
    evs={}
    for i,(item,tile,stand,d,visible) in ROWS.items():
        delta=DIFF[d]
        need(tuple(x+y for x,y in zip(stand,delta))==tile and stand in fl and
             (tile in fl)==visible,"berry pickup is not at expected physical landmark")
        node=ev(i,f"Alola V01: Campos item {item}",tile,
                [command(111,12,f"pbItemBall(:{item})".encode("ascii")),
                 command(123,b"A",0,indent=1),command(412),command(0)],
                SPRITE,repeats=False)
        if not visible:
            node.attrs["@pages"][0].attrs["@graphic"].attrs["@opacity"]=0
        evs[i]=node
    sid,tile,stand,d=STICKER
    need(stand in fl and tile not in fl and tuple(x+y for x,y in zip(stand,DIFF[d]))==tile,"sticker wall moved")
    evs[sid]=ev(sid,ADHESIVE,tile,[command(355,b"BlueAlolaV01BerryFieldsItems.sticker"),command(0)],
                SPRITE,repeats=False)
    # Until the region's native sticker icon exists, do not show a Poké Ball
    # for a sticker attached to a wall.
    evs[sid].attrs["@pages"][0].attrs["@graphic"].attrs["@opacity"]=0
    add_new(m,evs)
    safe=fl-{O_TILE,*[t for _,t,_,_,_ in ROWS.values()]}
    stops={str(i):row[2] for i,row in ROWS.items()}
    stops["8"]=stand
    legs={}
    at=B_STAND
    for key,p in stops.items():
        legs[key]=path(at,p,safe)
        at=p
    legs["return"]=path(at,B_STAND,safe)
    out=serialize(m,extra_classes=CLASSES)
    native=loads(out)
    need(native==m and layout(native)==geometry and all(native.attrs["@events"][i]==v for i,v in before.items())
         and set(native.attrs["@events"])==set(range(1,9)), "Berry surface content altered earlier events or geometry")
    return out,legs
