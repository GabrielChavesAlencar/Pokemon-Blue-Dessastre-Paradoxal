"""Compile the approved Aether House rooms using their original Interior general atlas."""
import json
from copy import deepcopy
from hashlib import sha256
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, masks, need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

H,I=6067,6103
MOD="BlueAlolaV01AetherHouse"
PIN="694b745cdccb019799376933c637dfe3b4a914ebe5b8495fc82facddbb34be01"
ATLAS="4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440"
SECTOR_AT=[(0,0),(3,20)]
SHAPE=[26,35]
PORTS={
    "into_house":(H,2,(36,16),(36,17),I,(13,14),8,"Porta frontal de Aether House"),
    "out_house":(I,1,(13,15),(13,14),H,(36,17),2,"Aether House para o pátio"),
    "into_playroom":(I,2,(5,4),(5,5),I,(13,33),8,"Recepção para brinquedoteca"),
    "out_playroom":(I,3,(13,34),(13,33),I,(5,5),2,"Brinquedoteca para recepção"),
}
ACTORS={
    "hunter":(4,(13,11),(13,12),8,"Hunter na Aether House","NPC_B2W2_Preschooler_Boy"),
    "hau":(5,(14,10),(14,11),8,"Hau na recepção da Aether House","NPC_USUM_Hau"),
    "headmaster":(6,(14,6),(14,7),8,"Oranguru diretor","Followers/ORANGURU"),
    "acerola":(7,(13,8),(13,9),8,"Acerola na recepção","NPC 28"),
}

def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n")
    rows=reg["maps"]; keys={H:"alola:usum:aether_house",I:"alola:usum:aether_house_interior"}
    for mid,k in keys.items():
        need([a for a,v in rows.items() if v["id"]==mid]==[k] and rows[k]["owner"]=="alola" and rows[k]["state"]=="reserved",
             "Aether House exterior/interior owner conflict")
    j=json.loads(b)
    need(sha256(b).hexdigest()==PIN and j["map_id"]==H and j["number"]==17 and not j["functional_transfers"] and
         [s["size"] for s in j["sectors"]]==[[26,16],[20,15]] and
         all(s["atlas_sha256"]==ATLAS for s in j["sectors"]),"Aether House approved sectors changed")
    return j["sectors"]

def compile_sectors(sectors,sheet):
    w,h=SHAPE
    need(masks(sheet,"@passages",425)&15==15,"Aether House vacuum tile must stay solid")
    layers=[[425]*(w*h),[0]*(w*h),[0]*(w*h)]
    for (ox,oy),part in zip(SECTOR_AT,sectors):
        sw,sh=part["size"]
        for y in range(sh):
            start=(y+oy)*w+ox
            for k in range(3):
                layers[k][start:start+sw]=part["layers"][k][y*sw:(y+1)*sw]
    return compile_map({"size":SHAPE,"layers":layers},sheet)

def mount(raw,yard,reg,outside,inside,index,files):
    need(I not in index and "map6103.rxdata" not in {f.casefold() for f in files},"Aether House interior ID occupied")
    a=loads(yard); g=layout(a);old=dict(a.attrs["@events"])
    need(g[:2]==(50,42) and set(old)=={1,2} and old[2].attrs["@x"]==36 and old[2].attrs["@y"]==16,
         "Aether House real front door not found")
    b=compile_sectors(source(raw,reg),inside)
    maps={H:a,I:b}
    del a.attrs["@events"][2]
    for key,(mid,i,xy,_,dst,land,dir,label) in PORTS.items():
        add_new(maps[mid],{i:portal(i,"Alola V01: "+label,xy,dst,land,dir,f"{MOD}.{key}?")})
    for key,(i,xy,_,_,label,sprite) in ACTORS.items():
        v=ev(i,"Alola V01: "+label,xy,[command(355,f"{MOD}.{key}".encode()),command(0)],sprite,repeats=(key!="acerola"))
        if key=="acerola":
            pages=v.attrs["@pages"]
            e=deepcopy(pages.pop())
            e.attrs["@condition"].attrs["@self_switch_valid"]=False
            pages[0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
            pages.insert(0,e)
        add_new(b,{i:v})
    walk=dry(b,inside)-{x[1] for x in ACTORS.values()}-{xy for m,_,xy,*_ in PORTS.values() if m==I}
    hall=connected((13,14),walk)
    room=connected((13,33),walk)
    need(not hall.intersection(room) and {q[2] for q in ACTORS.values()}|{(5,5)}<=hall and (13,28) in room and
         (36,17) in dry(a,outside),"Aether House sectors overlap or are physically blocked")
    legs={}
    for k,xy,q in [
      ("hunter",(13,14),(13,12)),("hau",(13,12),(14,11)),("captain",(14,11),(13,9)),
      ("headmaster",(13,9),(14,7)),("playroom",(14,7),(5,5)),("play-toy",(13,33),(13,28)),
      ("play-return",(13,28),(13,33)),("lobby-return",(5,5),(13,14)),
    ]:
        legs[k]=path(xy,q,walk)
    out={mid:serialize(m,extra_classes=CLASSES) for mid,m in maps.items()}
    need(all(loads(v)==maps[mid] for mid,v in out.items()) and layout(a)==g and old[1]==a.attrs["@events"][1],
         "Aether House rewrote the exterior matrix or return door")
    return out,legs
