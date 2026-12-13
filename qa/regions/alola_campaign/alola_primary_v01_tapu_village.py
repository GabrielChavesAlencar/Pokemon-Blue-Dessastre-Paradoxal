"""Approved Tapu Village scene and reciprocal Route 13 seam."""
import json
from hashlib import sha256
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, masks, need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

V,R=6007,6022
MOD="BlueAlolaV01TapuVillage"
PIN="ee5c62c744105ca8a00a70654c11dfaf0fcde9a02059edfc42977cfbc7cae96b"
PORTS={
    "into_village":(R,8,(0,17),(1,17),V,(76,14),4,"Rota 13 para Tapu Village"),
    "out_village":(V,1,(77,14),(76,14),R,(1,17),6,"Tapu Village para Rota 13"),
}
ACTORS={
    "hau":(2,(53,4),(53,5),8,"Hau diante de Lanakila","NPC_USUM_Hau"),
    "angus":(3,(39,14),(39,15),8,"Veterano Angus de Tapu Village","NPC_USUM_Veteran_Man"),
    "lanakila":(4,(53,1),(53,2),8,"Vigia da escadaria de Lanakila","NPC 01"),
}
BRANCHES={(42,12),(53,0),(33,39),(13,12)}
GRASS=(16,25)

def source(raw,reg):
    b=raw.replace(b"\r\n",b"\n")
    rows=reg["maps"];k="alola:usum:tapu_village"
    need([name for name,x in rows.items() if x["id"]==V]==[k] and rows[k]["owner"]=="alola" and
         rows[k]["state"]=="reserved" and sha256(b).hexdigest()==PIN,"Tapu Village arts or owner mismatch")
    j=json.loads(b)
    need(j["map_id"]==V and j["size"]==[78,42] and not j["functional_transfers"] and
         [a["tile"] for a in j["visual_anchors"][:5]]==[[77,14],[42,12],[53,0],[33,39],[13,12]],
         "Tapu Village authentic anchors changed")
    return j

def mount(raw,thirteen,reg,sheet,index,files):
    need(V not in index and "map6007.rxdata" not in {p.casefold() for p in files},"Tapu Village already occupied")
    a=loads(thirteen);b=compile_map(source(raw,reg),sheet)
    g0=layout(a);g1=layout(b);old=dict(a.attrs["@events"])
    need(g0[:2]==(46,33) and set(old)==set(range(1,8)),"Tapu Village must follow real Route 13")
    maps={R:a,V:b}
    for key,(mid,i,xy,_,target,land,dir,label) in PORTS.items():
        add_new(maps[mid],{i:portal(i,"Alola V01: "+label,xy,target,land,dir,f"{MOD}.{key}?")})
    for key,(i,xy,_,_,label,sprite) in ACTORS.items():
        add_new(b,{i:ev(i,"Alola V01: "+label,xy,[command(355,f"{MOD}.{key}".encode()),command(0)],sprite)})
    floor=dry(b,sheet)-{row[1] for row in ACTORS.values()}-BRANCHES
    start=(76,14); near=connected(start,floor)
    need({(42,13),(33,38),(13,13),GRASS}|{x[2] for x in ACTORS.values()}<=near,"Tapu Village disconnected physically")
    w,h,l=g1
    fields={t for t in near if l[0][t[0]+t[1]*w] in (390,391) and l[1][t[0]+t[1]*w]==l[2][t[0]+t[1]*w]==0
              and masks(sheet,"@terrain_tags",l[0][t[0]+t[1]*w]) in (2,10)}
    need(GRASS in fields and len(fields)>20,"Tapu Village authorized land grass missing/blocked")
    walks={}
    for tag,p,q in [
        ("arrival",start,(53,5)),("lanakila",(53,5),(53,2)),("angus",(53,2),(39,15)),
        ("field",(39,15),GRASS),("village-east",GRASS,start),("village-return",(53,5),start),
    ]:
        walks[tag]=path(p,q,floor)
    out={i:serialize(m,extra_classes=CLASSES) for i,m in maps.items()}
    need(all(loads(v)==maps[i] for i,v in out.items()) and g0==layout(a) and g1==layout(b) and
         all(a.attrs["@events"][i]==e for i,e in old.items()),"Tapu Village changed the previous route or approved geometry")
    return out,walks,fields
