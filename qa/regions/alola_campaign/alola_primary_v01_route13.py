"""Approved Route 13 oasis on the authentic lower Route 12 seam."""
import json
from hashlib import sha256
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

R,P=6022,6021
MOD="BlueAlolaV01Route13"
PIN="650897250a844f3c2af1ea9af53577fa1fd0b6b57a9bf90525a64f788e7ca318"
PORTS={
    "into_thirteen":(P,3,(10,48),(10,47),R,(44,10),4,"Rota 12 para Rota 13"),
    "out_thirteen":(R,1,(45,10),(44,10),P,(10,47),8,"Rota 13 para Rota 12"),
}
ACTORS={
    "hau":(2,(42,9),(42,10),8,"Hau no oásis","NPC_USUM_Hau"),
    "gladion":(3,(41,10),(41,11),8,"Gladion alerta sobre Cosmog","AlolaV01SkullGrunt"),
    "desert":(4,(16,1),(16,2),8,"Guia da entrada do deserto","NPC 01"),
}
ITEMS={
    5:("RARECANDY",(35,11),(35,12),8,True),
    6:("MOONSTONE",(25,12),(25,11),2,False),
    7:("GUARDSPEC",(26,21),(25,21),6,False),
}

def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n")
    rows=reg["maps"];k="alola:usum:route_13"
    need([name for name,x in rows.items() if x["id"]==R]==[k] and rows[k]["owner"]=="alola" and
         rows[k]["state"]=="reserved" and sha256(b).hexdigest()==PIN,"Route 13 art owner mismatch")
    j=json.loads(b)
    need(j["map_id"]==R and j["size"]==[46,33] and not j["functional_transfers"] and
         [a["tile"] for a in j["visual_anchors"][:3]]==[[0,17],[45,10],[16,0]],
         "Route 13 approved story entrances changed")
    return j

def mount(raw,twelve,reg,sheet,index,files):
    need(R not in index and "map6022.rxdata" not in {p.casefold() for p in files},"Route 13 ID occupied")
    a=loads(twelve);b=compile_map(source(raw,reg),sheet)
    old=dict(a.attrs["@events"]);g12=layout(a);g13=layout(b)
    need(g12[:2]==(43,53) and set(old)=={1,2},"oasis must follow actual Route 12 and Hapu")
    maps={P:a,R:b}
    for key,(mid,i,xy,_,target,land,dir,label) in PORTS.items():
        add_new(maps[mid],{i:portal(i,"Alola V01: "+label,xy,target,land,dir,f"{MOD}.{key}?")})
    for key,(i,xy,_,_,name,sprite) in ACTORS.items():
        add_new(b,{i:ev(i,"Alola V01: "+name,xy,[command(355,f"{MOD}.{key}".encode()),command(0)],sprite,
                        repeats=(key!="gladion"))})
    for i,(item,xy,_,_,hidden) in ITEMS.items():
        add_new(b,{i:ev(i,"Alola V01: Rota 13 "+item,xy,[
            command(111,12,f"pbItemBall(:{item})".encode()),command(123,b"A",0,indent=1),command(412),command(0)
        ],"" if hidden else "AlolaV01ItemBallKanto",through=hidden,repeats=False)})
    floor=dry(b,sheet)-{xy for _,xy,*_ in ACTORS.values()}-{xy for _,xy,*_ in ITEMS.values()}
    start=(44,10)
    watched={(x,y) for (x,y) in floor if x>=42 and 8<=y<=12}
    need({(43,10),(44,9),(44,11)}<=watched and
         not ({(44,9),(43,10),(44,11)}-floor),"unwatched escape from Route 13 entrance")
    near=connected(start,floor)
    need({(1,17),(16,2)}|{meta[2] for meta in ACTORS.values()}|{meta[2] for meta in ITEMS.values()}<=near and
         (1,17) not in connected(start,(floor-watched)|{start}),"Route 13 story or canonical trace can be bypassed")
    walks={}
    series=[
      ("oasis-first",start,(43,10)),
      ("oasis-hau",(43,10),(42,10)),
      ("oasis-pickup",(42,10),(25,11)),
      ("oasis-desert",(25,11),(16,2)),
      ("oasis-west",(16,2),(1,17)),
      ("oasis-return",(1,17),start),
    ]
    for tag,p,q in series:
        walks[tag]=path(p,q,floor)
    out={i:serialize(m,extra_classes=CLASSES) for i,m in maps.items()}
    need(all(loads(v)==maps[i] for i,v in out.items()) and g12==layout(a) and g13==layout(b) and
         all(a.attrs["@events"][i]==e for i,e in old.items()),"Route 13 changed Hapu or approved tiles")
    return out,walks
