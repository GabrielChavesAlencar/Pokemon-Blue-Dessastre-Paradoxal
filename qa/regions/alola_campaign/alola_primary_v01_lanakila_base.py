"""Mount the authentic Tapu stair, lower slope, and two separated Lanakila cave sections."""
from hashlib import sha256
import json
from alola_primary_v01_altar_ceremony import page
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_opening import add_new,command,connected,dry,ev,layout,masks,need
from alola_primary_v01_route2_seam import ATLAS,portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

BASE,CAVE=6112,6071
BASE_OWNER="alola:usum:mount_lanakila_lower_approach"
CAVE_OWNER="alola:usum:mount_lanakila"
BASE_ART="aa49835ed34c6d6f3a430c537fcd38f7908d1edc8626ebe243ad85f3fb36dee3"
CAVE_ART="88b74d44c46520d44cc2143de88b70800e62704a9b9a9a241ce0de1ab296ffb4"
CAVE_ATLAS="0e62c5731b40a9be632cf43a8d5bd28618008d9a4787204380a2fc6c27924e90"
SHAPE=(37,61)
MOD="BlueAlolaV01Lanakila"
G_ID,G_XY,G_ST=3,(12,35),(12,36)
PORTS={
    "into_base":(6007,18,(53,0),(53,1),BASE,(12,41),8,"Tapu Village para base de Lanakila"),
    "into_tapu":(BASE,1,(12,42),(12,41),6007,(53,1),2,"Base de Lanakila para Tapu Village"),
    "into_ice":(BASE,2,(16,7),(16,8),CAVE,(15,23),8,"Patamar para primeira caverna de Lanakila"),
    "into_slope":(CAVE,1,(15,24),(15,23),BASE,(16,8),2,"Primeira caverna para base de Lanakila"),
}
def source(raw_out,raw_cave,reg):
    bones=reg["maps"]
    for i,key in ((BASE,BASE_OWNER),(CAVE,CAVE_OWNER)):
        need([k for k,v in bones.items() if v["id"]==i]==[key] and bones[key]["owner"]=="alola" and bones[key]["state"]=="reserved",
             "Lanakila MapID ownership conflict")
    b,c=[x.replace(b"\r\n",b"\n") for x in (raw_out,raw_cave)]
    need(sha256(b).hexdigest()==BASE_ART and sha256(c).hexdigest()==CAVE_ART,"Lanakila approved source changed")
    o,i=json.loads(b),json.loads(c)
    need(o["map_id"]==[6071,6072] and o["size"]==[52,43] and not o["functional_transfers"] and
         o["tileset_sha256"]==ATLAS and [v["tile"] for v in o["visual_anchors"]]==[[12,42],[16,7],[40,24],[39,13]],
         "Lanakila outside reference mismatch")
    need(i["map_id"]==CAVE and i["number"]==19 and not i["functional_transfers"] and
         [v["size"] for v in i["sectors"]]==[[35,26],[37,30]] and
         all(v["atlas_sha256"]==CAVE_ATLAS for v in i["sectors"]),"Lanakila cave section mismatch")
    return o,i["sectors"]
def lower(o,sheet):
    width,height=26,43
    layers=[sum([layer[y*52:y*52+width] for y in range(height)],[]) for layer in o["layers"]]
    return compile_map({"size":[width,height],"layers":layers},sheet)
def compose(sectors,sheet):
    w,h=SHAPE
    need(masks(sheet,"@passages",461)&15==15,"Lanakila needs a solid divider between cave sections")
    layers=[[461]*(w*h),[0]*(w*h),[0]*(w*h)]
    for top,section in zip([0,31],sectors):
        sw,sh=section["size"]
        for z in range(3):
            for y in range(sh):
                p=(top+y)*w
                layers[z][p:p+sw]=section["layers"][z][y*sw:(y+1)*sw]
    return compile_map({"size":[w,h],"layers":layers},sheet)
def mount(raw_out,raw_caves,reg,out,cave,index,files,tapu):
    names={x.casefold() for x in files}
    need(all(i not in index and f"map{i}.rxdata" not in names for i in (BASE,CAVE)),
         "Lanakila cannot overwrite a deployed map")
    v=loads(tapu); vg=layout(v); prev=dict(v.attrs["@events"])
    need(vg[:2]==(78,42) and {1,2,3,4,5}<=set(prev),"Lanakila needs authentic Tapu Village")
    o,s=source(raw_out,raw_caves,reg)
    b,c=lower(o,out),compose(s,cave)
    m={6007:v,BASE:b,CAVE:c}
    floor={6007:dry(v,out),BASE:dry(b,out),CAVE:dry(c,cave)}
    for key,(mid,i,xy,where,target,land,face,label) in PORTS.items():
        need(where in floor[mid] and land in floor[target],"Lanakila arrival uses a non-dry tile")
        add_new(m[mid],{i:portal(i,"Alola V01: "+label,xy,target,land,face,f"{MOD}.cross?(:{key})")})
    need({G_XY,G_ST}<=floor[BASE],"Gladion's platform isn't safely playable")
    rival=ev(G_ID,"Alola V01: Gladion na subida do Monte Lanakila",G_XY,
        [command(355,b"BlueAlolaV01Lanakila.gladion"),command(0)],"AlolaV01SkullGrunt")
    rival.attrs["@pages"].append(page(rival,"","A"))
    add_new(b,{G_ID:rival})
    bf=floor[BASE]-{(12,42),(16,7),G_XY}
    path((12,41),G_ST,bf);path(G_ST,(16,8),bf)
    cf=floor[CAVE]-{(15,24)}
    need((16,2) in connected((15,23),cf) and
         not connected((15,23),cf)&connected((8,59),cf),"Different ice sections may not share a shortcut")
    blobs={i:serialize(a,extra_classes=CLASSES) for i,a in m.items()}
    need(all(loads(blobs[i])==a for i,a in m.items()) and layout(v)==vg and all(v.attrs["@events"][i]==x for i,x in prev.items()),
         "Lanakila staging changed older Tapu content")
    return blobs
