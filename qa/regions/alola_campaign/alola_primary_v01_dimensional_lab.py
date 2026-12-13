"""Bind Heahea's eastern corridor and the approved Dimensional Lab floors."""
from hashlib import sha256
import json
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, masks, need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

R5,R6,CITY,LAB=6014,6015,6002,6099
KEY="alola:usum:heahea_dimensional_research_lab"
ART="0e9363cca864259576c01f2bcf7491341280e5180d4653a4afd8a4ddae6b6242"
ATLAS="4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440"
MOD="BlueAlolaV01DimensionalLab"
SHAPE=(27,34)

def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n")
    rows=reg["maps"]
    need([k for k,v in rows.items() if v["id"]==LAB]==[KEY] and rows[KEY]["owner"]=="alola" and
         rows[KEY]["state"]=="reserved" and str(LAB) not in reg["quarantine"] and sha256(b).hexdigest()==ART,
         "Dimensional Lab owner or approved source changed")
    j=json.loads(b)
    s=j["sectors"]
    need(j["number"]==10 and j["map_id"] is None and not j["functional_transfers"] and
         [x["size"] for x in s]==[[19,14],[27,17]] and all(x["atlas_sha256"]==ATLAS for x in s),
         "wrong approved Dimensional Lab sectors")
    return s

def composite(sectors,t):
    w,h=SHAPE
    need(masks(t,"@passages",425)&15==15,"lab divider is not solid")
    layers=[[425]*(w*h),[0]*(w*h),[0]*(w*h)]
    for (dx,dy),s in zip([(4,0),(0,17)],sectors):
        sw,sh=s["size"]
        for z in range(3):
            for y in range(sh):
                start=(dy+y)*w+dx
                layers[z][start:start+sw]=s["layers"][z][y*sw:(y+1)*sw]
    return compile_map({"size":list(SHAPE),"layers":layers},t)

def mount(b5,b6,bc,raw,reg,outside,inside,index,files):
    need(LAB not in index and f"map{LAB}.rxdata" not in {p.casefold() for p in files},
         "Dimensional Lab slot occupied by engine fixture")
    r5,r6,c=(loads(b) for b in (b5,b6,bc))
    d=composite(source(raw,reg),inside)
    prev={R6:dict(r6.attrs["@events"]),CITY:dict(c.attrs["@events"])}
    base={R6:layout(r6),CITY:layout(c),LAB:layout(d)}
    need(base[CITY][:2]==(88,40) and base[CITY][2][1][24*88+67]==2254 and
         base[R6][:2]==(32,40) and set(prev[R6])==set(range(1,6)) and 9 in prev[CITY] and
         all(i not in prev[CITY] for i in (10,11)),"Heahea façade or previous sites differ")
    le=layout(r5)
    need(le[:2]==(44,40) and le[2][1][20*44+28]==1212 and
         masks(outside,"@passages",1212)&15==7 and masks(outside,"@terrain_tags",1212)==1,
         "The approved one-way ledge would not behave as an FRLG downhill ledge")
    def gate(i,name,at,m,stand,face,key):
        return portal(i,"Alola V01: "+name,at,m,stand,face,f"{MOD}.{key}?")
    def actor(i,name,at,method,sprite):
        return ev(i,"Alola V01: "+name,at,[command(355,f"{MOD}.{method}".encode()),command(0)],sprite)
    add_new(r6,{6:gate(6,"Rota 6 para Heahea leste",(21,39),CITY,(81,16),2,"into_city")})
    add_new(c,{
      10:gate(10,"Heahea leste para Rota 6",(81,15),R6,(21,38),8,"into_six"),
      11:gate(11,"Entrada do Laboratório Dimensional",(67,24),LAB,(13,12),8,"into_lab"),
    })
    add_new(d,{
      1:gate(1,"Saída do Laboratório Dimensional",(13,13),CITY,(67,25),2,"out_lab"),
      2:gate(2,"Elevador para pesquisa dimensional",(13,4),LAB,(13,32),8,"upper"),
      3:gate(3,"Elevador para recepção dimensional",(13,33),LAB,(13,5),2,"lower"),
      4:actor(4,"Burnet na sala de pesquisa",(13,26),"burnet","NPC 28"),
      5:actor(5,"Lillie no Laboratório Dimensional",(11,26),"lillie","AlolaV01LillieKanto"),
      6:actor(6,"Hau no Laboratório Dimensional",(15,26),"hau","NPC_USUM_Hau"),
      7:actor(7,"Kukui no Laboratório Dimensional",(12,25),"kukui","AlolaV01KukuiKanto"),
    })
    f5=dry(r5,outside)-{(14,6),(15,26),(14,26)}
    f6=dry(r6,outside)-{(23,18),(24,18),(27,20),(26,19)}
    fc=dry(c,outside)-{(81,15),(67,24)}-{(e.attrs["@x"],e.attrs["@y"]) for e in prev[CITY].values()}
    fd=dry(d,inside)-{(13,4),(13,26),(11,26),(15,26),(12,25)}
    need(not connected((13,12),fd).intersection(connected((13,32),fd)) and
         (28,21) not in connected((28,1),f5),"Lab or ledge gained an unapproved walking shortcut")
    paths={
      "north-ledge":path((28,1),(28,19),f5),
      "ledge-ranch":path((28,21),(28,38),f5),
      "r6-city":path((17,1),(21,38),f6),
      "heahea-lab":path((81,16),(67,25),fc),
      "reception":path((13,12),(13,5),fd),
      "upper-research":path((13,32),(13,27),fd),
      "research-return":path((13,27),(13,32),fd),
      "lobby-return":path((13,5),(13,12),fd),
    }
    maps={R6:r6,CITY:c,LAB:d}
    out={k:serialize(v,extra_classes=CLASSES) for k,v in maps.items()}
    need(all(loads(b)==maps[i] and layout(maps[i])==base[i] for i,b in out.items()) and
         all(maps[i].attrs["@events"][k]==v for i,prior in prev.items() for k,v in prior.items()),
         "Lab mount changed prior city, Route 6, or approved tiles")
    return out,paths
