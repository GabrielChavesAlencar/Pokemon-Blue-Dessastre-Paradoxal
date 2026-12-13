"""Approved Hokulani Observatory sectors and the three outdoor Charjabug."""
import json
from hashlib import sha256
from copy import deepcopy
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, masks, need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MOUNT,OBS=6059,6060
MOD="BlueAlolaV01HokulaniObservatory"
ART="44d076d8633c3ed8bd81f591672e0389af7b5446fa3e21bb69aa5fce83482d05"
ATLAS="4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440"
SHAPE=(30,72)
SECTORS=((3,0),(1,18),(2,32),(0,52))
CHAR="Followers/CHARJABUG"
DOOR,STAND=(21,9),(21,10)
PORTS={
    "into_obs":(MOUNT,5,DOOR,OBS,(14,13),8,"Monte Hokulani para Observatório"),
    "out_obs":(OBS,1,(14,14),MOUNT,STAND,2,"Observatório para Monte Hokulani"),
    "into_hall":(OBS,2,(14,5),OBS,(14,27),8,"Saguão Hokulani para corredor"),
    "out_hall":(OBS,3,(14,28),OBS,(14,6),2,"Corredor Hokulani para saguão"),
    "into_tech":(OBS,4,(14,22),OBS,(14,47),8,"Corredor para sala de Sophocles"),
    "out_tech":(OBS,5,(14,48),OBS,(14,23),2,"Sala de Sophocles para corredor"),
    "into_room":(OBS,6,(23,22),OBS,(15,70),8,"Corredor para sala Charjabug"),
    "out_room":(OBS,7,(15,71),OBS,(23,23),2,"Sala Charjabug para corredor"),
}
ACTORS={
    "sophocles":(OBS,8,(14,39),"Sophocles no Observatório","AlolaV01KukuiKanto",True),
    "panel":(OBS,9,(15,65),"Painel da prova de Charjabug","",True),
    "bug_one":(MOUNT,6,(21,24),"Charjabug perto da terra oeste",CHAR,False),
    "bug_two":(MOUNT,7,(23,25),"Charjabug perto da terra leste",CHAR,False),
    "bug_bus":(MOUNT,8,(12,15),"Charjabug perto do ônibus",CHAR,False),
}
def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n")
    r=reg["maps"]
    k="alola:usum:hokulani_observatory"
    need([a for a,v in r.items() if v["id"]==OBS]==[k] and r[k]["owner"]=="alola" and
         r[k]["state"]=="reserved" and sha256(b).hexdigest()==ART,"Hokulani observatory source/ID mismatch")
    j=json.loads(b);s=j["sectors"]
    need(j["map_id"]==OBS and j["number"]==15 and not j["functional_transfers"] and
         [x["size"] for x in s]==[[23,15],[28,11],[25,17],[30,20]] and
         all(x["atlas_sha256"]==ATLAS for x in s),"wrong approved Hokulani interior")
    return s

def build(sectors,t):
    w,h=SHAPE
    need(masks(t,"@passages",425)&15==15,"Observatory wall must stay solid")
    layers=[[425]*(w*h),[0]*(w*h),[0]*(w*h)]
    for (dx,dy),s in zip(SECTORS,sectors):
        sw,sh=s["size"]
        for z in range(3):
            for y in range(sh):
                i=(dy+y)*w+dx
                layers[z][i:i+sw]=s["layers"][z][y*sw:(y+1)*sw]
    return compile_map({"size":list(SHAPE),"layers":layers},t)

def mount(blob,raw,reg,outside,inside,index,files):
    need(OBS not in index and f"map{OBS}.rxdata" not in {p.casefold() for p in files},"Observatory ID occupied")
    summit=loads(blob)
    prior=dict(summit.attrs["@events"])
    g=layout(summit)
    need(g[:2]==(66,95) and set(prior)=={1,2,3,4} and g[2][1][9*66+21]==2242,
         "Observatory expected approved Hokulani façade")
    obs=build(source(raw,reg),inside)
    defs={MOUNT:summit,OBS:obs}
    for key,(m,i,at,dest,land,dir,label) in PORTS.items():
        add_new(defs[m],{i:portal(i,"Alola V01: "+label,at,dest,land,dir,f"{MOD}.{key}?")})
    for key,(m,i,p,name,sprite,repeat) in ACTORS.items():
        item=ev(i,"Alola V01: "+name,p,[command(355,f"{MOD}.{key}".encode()),command(0)],sprite,repeats=repeat)
        if key.startswith("bug"):
            # The actors load hidden in the field. The quest shows them only
            # at their own stage, without loading a different copy of the map.
            pages=item.attrs["@pages"]
            hidden=deepcopy(pages[-1])
            hidden.attrs["@condition"].attrs["@self_switch_valid"]=False
            active=pages[0].attrs["@condition"].attrs
            active["@self_switch_valid"]=True
            active["@self_switch_ch"]=b"B"
            pages.insert(0,hidden)
        add_new(defs[m],{i:item})
    f=dry(summit,outside)-{(20,11),(16,14),DOOR,(21,24),(23,25),(12,15)}
    fi=dry(obs,inside)-{at for m,_,at,*_ in PORTS.values() if m==OBS}-{(14,39),(15,65)}
    points=[(14,13),(14,27),(14,47),(15,70)]
    areas=[connected(at,fi) for at in points]
    need(all(not c.intersection(d) for n,c in enumerate(areas) for d in areas[n+1:]) and
         all(p in connected((20,12),f) for p in [(21,25),(23,26),(13,15),STAND]),
         "Observatory sectors merged or Charjabug not reachable")
    legs={}
    for name,floor,a,b in [
      ("summit-observatory",f,(20,12),STAND),("lobby-hall",fi,(14,13),(14,6)),
      ("hall-tech",fi,(14,27),(14,23)),("tech-sophocles",fi,(14,47),(14,40)),
      ("tech-return",fi,(14,40),(14,47)),("hall-return",fi,(14,23),(14,27)),
      ("lobby-return",fi,(14,6),(14,13)),("yard-one",f,STAND,(21,25)),
      ("yard-two",f,(21,25),(23,26)),("yard-bus",f,(23,26),(13,15)),
      ("yard-return",f,(13,15),STAND),("hall-color",fi,(14,23),(23,23)),
      ("room-panel",fi,(15,70),(15,66)),("room-return",fi,(15,66),(15,70)),
    ]:
        legs[name]=path(a,b,floor)
    out={k:serialize(m,extra_classes=CLASSES) for k,m in defs.items()}
    need(all(loads(b)==defs[i] for i,b in out.items()) and layout(summit)==g and
         all(summit.attrs["@events"][k]==v for k,v in prior.items()),"Observatory changed summit props or matrix")
    return out,legs
