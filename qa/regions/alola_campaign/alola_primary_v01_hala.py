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
KUKUI=(18,3)
KUKUI_APPROACH=(17,3)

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
    need({KUKUI,KUKUI_APPROACH}<=floor and path(APPROACH,KUKUI_APPROACH,floor-{HALA,LILLIE,KUKUI})==[(2,17,3)],
         "Kukui not reachable after the report")
    kukui=ev(6,"Alola: Kukui em Iki",KUKUI,
             [command(355,b"BlueAlolaPrimaryIkiPokedex.interact"),command(0)],"AlolaV01IkiKukuiKanto")
    kukui.attrs["@pages"][0].attrs["@graphic"].attrs["@direction"]=4
    add_new(m,{3:hala,4:lillie,6:kukui})
    out=serialize(m,extra_classes=CLASSES)
    parsed=loads(out)
    need(parsed==m and layout(parsed)==initial and all(parsed.attrs["@events"][i]==p for i,p in ports.items()),
         "Hala mount altered art or proven ports")
    return out

FESTIVAL_APPROACH=(17,14)
FESTIVAL_HAU=(18,14)

def wire_festival(blob,sheet):
    m=loads(blob)
    initial=layout(m)
    before=dict(m.attrs["@events"])
    need(initial[:2]==(40,38) and sorted(before)==[1,2,3,4,6],
         "unexpected Iki phase before festival")
    floor=dry(m,sheet)
    actor=ev(5,"Alola: Hau no festival",FESTIVAL_HAU,
             [command(355,b"BlueAlolaPrimaryFestivalBattle.interact"),command(0)],"NPC_USUM_Hau")
    actor.attrs["@pages"][0].attrs["@graphic"].attrs["@direction"]=4
    add_new(m,{5:actor})
    walk=path(APPROACH,FESTIVAL_APPROACH,floor-{HALA,LILLIE,FESTIVAL_HAU,KUKUI})
    reverse={2:8,4:6,6:4,8:2}
    points=[APPROACH]+[(x,y) for _,x,y in walk]
    back=[(reverse[d],*points[i]) for i,(d,_,_) in reversed(list(enumerate(walk)))]
    need(len(walk)==len(back)==12,"festival no longer reachable by the approved path")
    out=serialize(m,extra_classes=CLASSES)
    parsed=loads(out)
    need(parsed==m and layout(parsed)==initial and all(parsed.attrs["@events"][i]==a for i,a in before.items()),
         "festival altered artwork or previous actors")
    return out,walk,back
