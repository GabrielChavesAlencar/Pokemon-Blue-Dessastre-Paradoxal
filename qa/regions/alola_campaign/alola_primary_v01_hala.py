"""Stage Hala/Lillie after native recovery on approved Iki, for QA only."""
from alola_primary_v01_iki_mahalo import PAIR, event
from alola_primary_v01_opening import add_new, ev, command, dry, layout, need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

APPROACH=(17,2)
HALA=(18,2)
LILLIE=(16,2)

def wire_hala(blob,sheet):
    m=loads(blob)
    initial=layout(m)
    ports={i:event(i,at,other,pad,face,label) for mid,i,at,_,_,other,pad,face,label in PAIR if mid==6000}
    need(initial[:2]==(40,38) and m.attrs["@events"]==ports,"unexpected Iki contents")
    floor=dry(m,sheet)
    need({HALA,LILLIE,APPROACH}<=floor and len(path((17,1),APPROACH,floor-{HALA,LILLIE}))==1,
         "Hala blocks native landing")
    hala=ev(3,"Alola: Hala em Iki",HALA,
            [command(355,b"BlueAlolaPrimaryHalaHandoff.interact"),command(0)],"AlolaV01HalaKanto")
    lillie=ev(4,"Alola: Lillie em Iki",LILLIE,[command(0)],"AlolaV01LillieKanto")
    hala.attrs["@pages"][0].attrs["@graphic"].attrs.update({"@direction":4,"@character_hue":40})
    lillie.attrs["@pages"][0].attrs["@graphic"].attrs["@direction"]=6
    add_new(m,{3:hala,4:lillie})
    out=serialize(m,extra_classes=CLASSES)
    parsed=loads(out)
    need(parsed==m and layout(parsed)==initial and all(parsed.attrs["@events"][i]==p for i,p in ports.items()),
         "Hala mount altered art or proven ports")
    return out
