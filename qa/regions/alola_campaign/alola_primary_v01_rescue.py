"""Detached candidate for the v01 Mahalo rescue choreography."""
from alola_primary_v01_lillie import LILLIE_ID, SITE, ACTOR
from alola_primary_v01_opening import add_new, ev, command, dry, layout, need, obj
from alola_route01_primary_home import CLASSES
from server.ruby_marshal import loads
from stage import serialize

CAST={
    5:("ponte",(41,20),""),
    6:("protecao",(41,21),""),
    7:("Nebby",(42,21),"AlolaV01Nebby"),
    8:("Tapu Koko",(42,19),"AlolaV01TapuKoko"),
}
MOVES=((-1,3,b"shield"),(7,1,b"fall"),(8,1,b"arrive"),(-1,2,b"finish"))
NS=b"BlueAlolaPrimaryRescue."

def commands():
    out=[command(111,12,NS+b"begin_from_event")]
    for power in (2,3,4):
        out.extend([command(225,power,5,12,indent=1),
                    command(355,NS+b"pulse("+str(power).encode()+b")",indent=1),
                    command(106,12,indent=1)])
    for target,motion,callback in MOVES:
        route=obj("MoveRoute",repeat=False,skippable=False,list=[
            obj("MoveCommand",code=motion,parameters=[]),obj("MoveCommand",code=0,parameters=[])])
        out.extend([command(209,target,route,indent=1),command(210,indent=1),
                    command(355,NS+callback,indent=1)])
    return out+[command(412)]

def wire_rescue(blob,sheet):
    m=loads(blob)
    initial=layout(m)
    before=dict(m.attrs["@events"])
    need(initial[:2]==(55,39) and sorted(before)==[1,2,3,4],"wrong Mahalo phase")
    page=before[LILLIE_ID].attrs["@pages"][0].attrs
    need((before[LILLIE_ID].attrs["@x"],before[LILLIE_ID].attrs["@y"])==ACTOR and
         [c.attrs["@code"] for c in page["@list"]]==[355,0] and
         page["@list"][0].attrs["@parameters"]==[b"BlueAlolaPrimaryNebbyEntry.interact"],
         "Lillie owner different or rescue already mounted")
    floor=dry(m,sheet)
    occupied={xy for _,xy,_ in CAST.values()}
    need(occupied | {SITE,ACTOR,(42,23),(42,22),(42,20)} <= floor,"invalid rescue positions")
    page["@list"][-1:-1]=commands()
    add_new(m,{i:ev(i,"Alola QA: resgate - "+n,at,[command(0)],sprite,through=True)
               for i,(n,at,sprite) in CAST.items()})
    raw=serialize(m,extra_classes=CLASSES)
    o=loads(raw)
    need(o==m and layout(o)==initial and all(o.attrs["@events"][i]==before[i] for i in (1,2,3)),
         "rescue would alter approved tiles or tested ports")
    return raw
