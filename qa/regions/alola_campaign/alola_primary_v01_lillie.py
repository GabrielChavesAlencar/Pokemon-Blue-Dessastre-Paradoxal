"""Mount the exact Lillie Action event in QA without changing the proven ports."""
from alola_primary_v01_iki_mahalo import PAIR, event
from alola_primary_v01_opening import add_new, ev, command, dry, layout, need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

SITE=(41,23)
ACTOR=(41,22)
LILLIE_ID=4
CALL=b"BlueAlolaPrimaryNebbyEntry.interact"
SPRITE="AlolaV01LillieKanto"

def wire_lillie(mahalo_blob,sheet):
    m=loads(mahalo_blob)
    initial=layout(m)
    ports={idx:event(idx,at,target,landing,face,label)
           for mid,idx,at,_,_,target,landing,face,label in PAIR if mid==6028}
    need(initial[:2]==(55,39) and m.attrs["@events"]==ports,"unexpected Mahalo owner")
    floor=dry(m,sheet)
    steps=path((41,37),SITE,floor-{ACTOR})
    need(ACTOR in floor and len(steps)==14 and len(path((41,37),(41,1),floor-{ACTOR}))==38,
         "actor or alternate walking lane changed")
    add_new(m,{LILLIE_ID:ev(LILLIE_ID,"Alola: Lillie em Mahalo",ACTOR,
                          [command(355,CALL),command(0)],SPRITE)})
    result=serialize(m,extra_classes=CLASSES)
    parsed=loads(result)
    need(parsed==m and layout(parsed)==initial and all(parsed.attrs["@events"][i]==p for i,p in ports.items()),
         "Lillie mount altered the approved map or transfers")
    return result,steps
