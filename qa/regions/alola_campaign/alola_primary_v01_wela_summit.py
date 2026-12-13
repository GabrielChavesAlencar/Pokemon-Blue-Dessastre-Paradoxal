"""Bind Wela's three approved elevation sectors with the marked A/B/C trails."""
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

M=6046
R="BlueAlolaV01WelaSummit"
PORTS={
    "a_up":(2,(16,40),(16,41),(36,18),8,"Encosta para patamar A"),
    "a_down":(3,(36,17),(36,18),(16,41),2,"Patamar para encosta A"),
    "b_up":(4,(29,14),(29,15),(51,12),8,"Patamar para arena B"),
    "b_down":(5,(51,13),(51,12),(29,15),2,"Arena para patamar B"),
    "c_east":(6,(7,7),(7,8),(49,24),8,"Patamar para leste C"),
    "c_west":(7,(49,23),(49,24),(7,8),2,"Leste para patamar C"),
}
GUIDE,GUIDE_STAND=(31,17),(32,17)
KIAWE,KIAWE_STAND=(51,9),(51,10)
DANCERS=[(49,7),(51,7),(53,7)]
POTION=(15,42)
ANTIDOTE=(28,15)

def mount(blob,t):
    m=loads(blob)
    old=dict(m.attrs["@events"])
    geo=layout(m)
    need(geo[:2]==(62,62) and m.attrs["@tileset_id"]==t.attrs["@id"] and list(old)==[1],
         "unsupported Wela phase; do not overwrite earlier arena or door")
    floor=dry(m,t)
    blocked={POTION,ANTIDOTE,GUIDE,KIAWE,*DANCERS}|{q[1] for q in PORTS.values()}
    remaining=floor-blocked
    c=[connected(p,remaining) for p in [(32,57),(36,18),(51,12)]]
    need((16,41) in c[0] and (49,24) in c[0] and
         {(29,15),(7,8),GUIDE_STAND,(28,16)}<=c[1] and KIAWE_STAND in c[2] and
         all(not c[i].intersection(c[j]) for i,j in [(0,1),(1,2),(0,2)]) and blocked<=floor,
         "Wela sector connectivity did not match approved contours")
    def pickup(i,item,xy):
        return ev(i,"Alola V01: Wela "+item,xy,[
            command(111,12,f"pbItemBall(:{item})".encode()),command(123,b"A",0,indent=1),command(412),command(0)
        ],"AlolaV01ItemBallKanto",repeats=False)
    changes={i:portal(i,"Alola V01: "+label,at,M,land,face,f"{R}.{k}?")
             for k,(i,at,_,land,face,label) in PORTS.items()}
    changes.update({
      8:ev(8,"Alola V01: Guia de cura de Wela",GUIDE,[command(355,f"{R}.heal".encode()),command(0)],"NPC_USUM_Hiker"),
      9:ev(9,"Alola V01: Kiawe no topo",KIAWE,[command(355,f"{R}.kiawe".encode()),command(0)],"NPC_USUM_Kiawe"),
      13:pickup(13,"HYPERPOTION",POTION),
      14:pickup(14,"ANTIDOTE",ANTIDOTE),
    })
    for i,where in enumerate(DANCERS,10):
        changes[i]=ev(i,"Alola V01: Marowak dançarino "+str(i-9),where,[command(0)],"object_MAROWAK_1")
    add_new(m,changes)
    out=serialize(m,extra_classes=CLASSES)
    need(loads(out)==m and old[1]==m.attrs["@events"][1] and geo==layout(m),"Wela connection changed art or prior exit")
    walks={
      "trail":path((32,57),(16,41),remaining),
      "guide":path((36,18),GUIDE_STAND,remaining),
      "arena":path(GUIDE_STAND,(29,15),remaining),
      "captain":path((51,12),KIAWE_STAND,remaining),
      "return-captain":path(KIAWE_STAND,(51,12),remaining),
      "upper-c":path((29,15),(7,8),remaining),
      "c-upper":path((7,8),(29,15),remaining),
    }
    return out,walks
