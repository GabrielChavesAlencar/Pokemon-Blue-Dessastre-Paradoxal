"""Stage the four ordered USUM school departure events without opening Hau'oli."""
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

L="AlolaV01LillieKanto"
K="AlolaV01KukuiKanto"
T="AlolaV01SchoolTauros"
TAUROS_GIT_BLOB="85cb5473961a02c10338447c23544d7179958179"
TAUROS_SIZE=5056
ROWS={
  6095:{7:("Ilima",(18,25),(18,26),K)},
  6030:{9:("Lillie: saída da escola",(26,25),(26,24),L)},
  6010:{13:("Hala: pedido em Hauoli",(5,54),(5,55),K),14:("Tauros",(3,54),(4,54),T)},
}
CITY=(2,54)
BEND=(3,53)

def exit_events(route_blob, yard_blob, room_blob, outside, inside):
    data={k:loads(v) for k,v in ((6010,route_blob),(6030,yard_blob),(6095,room_blob))}
    pre={k:(layout(m),dict(m.attrs["@events"])) for k,m in data.items()}
    sheet={6010:outside,6030:outside,6095:inside}
    floor={}
    for k,actors in ROWS.items():
        occupied={(e.attrs["@x"],e.attrs["@y"]) for e in pre[k][1].values()}
        new={pos for _,pos,_,_ in actors.values()}
        open_=dry(data[k],sheet[k])
        need(len(new)==len(actors) and not new&occupied and new<=open_ and
             {approach for _,_,approach,_ in actors.values()}<=(open_-occupied-new),"exit actor touches protected geometry")
        floor[k]=open_-occupied-new
        content={}
        for i,(name,pos,_,sprite) in actors.items():
            content[i]=ev(i,"Alola V01: "+name,pos,
                          [command(355,b"BlueAlolaV01SchoolExit.interact"),command(0)],
                          sprite,repeats=i!=14)
        add_new(data[k],content)
    need(CITY not in floor[6010] and BEND in floor[6010] and
         not any(e.attrs["@x"]==CITY[0] and e.attrs["@y"]==CITY[1] for e in data[6010].attrs["@events"].values()),
         "Hau'oli threshold must remain closed for this round")
    legs={
        "emily-ilima":(6095,path((13,24),(18,26),floor[6095])),
        "ilima-stairs":(6095,path((18,26),(26,23),floor[6095])),
        "school-front":(6095,path((28,6),(29,13),floor[6095])),
        "front-lillie":(6030,path((26,14),(26,24),floor[6030])),
        "lillie-exit":(6030,path((26,24),(26,27),floor[6030])),
        "route-tauros-first":(6010,path((14,45),(4,54),floor[6010])),
        "tauros-hala":(6010,path((4,54),(5,55),floor[6010])),
        "hala-tauros":(6010,path((5,55),(4,54),floor[6010])),
    }
    blobs={k:serialize(m,extra_classes=CLASSES) for k,m in data.items()}
    for k,blob in blobs.items():
        n=loads(blob)
        need(n==data[k] and layout(n)==pre[k][0] and
          all(n.attrs["@events"][i]==v for i,v in pre[k][1].items()),"exit staging overwrote approved geometry or events")
    return blobs,legs
