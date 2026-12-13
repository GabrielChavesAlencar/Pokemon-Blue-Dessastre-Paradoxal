"""Heahea's arrival events: shore, docks, hotel approach, and advice for Route 4."""
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_primary_v01_mantine_crossing import AKALA_STAND,SOUTH_STAND,CITY_STAND,CITY_EDGE,HEAHEA,CITY
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

BEACH={
  3:((10,21),(10,22),"Hau na Praia de Heahea","NPC_USUM_Hau","beach_hau",False),
  4:((5,20),(6,20),"Garrafa na Praia de Heahea","AlolaV01ItemBallKanto","bottle",True),
}
DIALOGUES={
  2:((13,27),(13,26),"Kukui no porto de Heahea","AlolaV01KukuiKanto","docks",False),
  5:((14,23),(14,24),"Lillie a caminho do hotel","AlolaV01LillieKanto","appointment",True),
  6:((22,16),(22,17),"Treinador de Kalos em Heahea","AlolaV01KukuiKanto","kalos_guest",False),
  8:((25,15),(25,16),"Lillie indica a Rota 4","AlolaV01LillieKanto","guide",False),
}

def story_events(m,rows):
    for i,(at,_,label,sprite,action,vanish) in rows.items():
        name=f"Alola V01: {label}"
        add_new(m,{i:ev(i,name,at,[command(355,("BlueAlolaV01HeaheaStory."+action).encode("ascii")),
                                command(0)],sprite,repeats=not vanish)})

def mount(beach_blob,city_blob,s):
    h,c=loads(beach_blob),loads(city_blob)
    hb,cb=dict(h.attrs["@events"]),dict(c.attrs["@events"])
    gh,gc=layout(h),layout(c)
    need(gh[:2]==(42,35) and gc[:2]==(88,40) and set(hb)=={1,2} and set(cb)=={1} and
         h.attrs["@tileset_id"]==c.attrs["@tileset_id"]==s.attrs["@id"],"Heahea story recipient differs")
    fh=dry(h,s)
    fc=dry(c,s)-{CITY_EDGE}
    extra={3:((14,27),"Olivia no porto","AlolaV01LillieKanto"),
           4:((12,27),"Mallow no porto","AlolaV01LillieKanto"),
           7:((21,16),"Acompanhante de Kalos","AlolaV01LillieKanto")}
    o_h={a[0] for a in BEACH.values()}|{(36,8),(40,25)}
    o_c={a[0] for a in DIALOGUES.values()}|{a[0] for a in extra.values()}
    need(o_h<=fh and o_c<=fc,"Heahea contains an actor off the approved dry land")
    need(connected(CITY_STAND,fc-o_c)==connected(CITY_STAND,fc)-o_c,"Heahea story blocks a city junction")
    fh-=o_h
    fc-=o_c
    story_events(h,BEACH)
    story_events(c,DIALOGUES)
    add_new(h,{5:ev(5,"Alola V01: Soda Pop de Heahea",(36,8),[
        command(111,12,b"pbItemBall(:SODAPOP)"),command(123,b"A",0,indent=1),command(412),command(0)
    ],"AlolaV01ItemBallKanto",repeats=False)})
    for i,(at,title,sprite) in extra.items():
        add_new(c,{i:ev(i,"Alola V01: "+title,at,[command(0)],sprite)})
    paths={}
    for name,a,z,f in (
        ("beach-back-start",SOUTH_STAND,AKALA_STAND,fh),
        ("hau",AKALA_STAND,BEACH[3][1],fh),("bottle",BEACH[3][1],BEACH[4][1],fh),
        ("soda",BEACH[4][1],(36,9),fh),("south",(36,9),SOUTH_STAND,fh),
        ("docks",CITY_STAND,DIALOGUES[2][1],fc),("appointment",DIALOGUES[2][1],DIALOGUES[5][1],fc),
        ("duel",DIALOGUES[5][1],DIALOGUES[6][1],fc),("guide",DIALOGUES[6][1],DIALOGUES[8][1],fc),
    ):
        paths[name]=path(a,z,f)
    blob={HEAHEA:serialize(h,extra_classes=CLASSES),CITY:serialize(c,extra_classes=CLASSES)}
    need(loads(blob[HEAHEA])==h and loads(blob[CITY])==c and layout(h)==gh and layout(c)==gc and
         all(h.attrs["@events"][i]==v for i,v in hb.items()) and all(c.attrs["@events"][i]==v for i,v in cb.items()),
         "arrival story modified previous events or the approved geometry")
    return blob,paths
