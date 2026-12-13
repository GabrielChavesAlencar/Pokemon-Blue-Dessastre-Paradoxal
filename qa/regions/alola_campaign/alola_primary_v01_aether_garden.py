"""Bind the approved Aether north courtyard without opening its disconnected front."""
import json
from hashlib import sha256
from alola_primary_v01_aether_counterattack import GATE
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_opening import add_new,command,connected,dry,ev,layout,need
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

M,OWNER=6091,"alola:usum:aether_paradise_mansion"
ART="7cfc40466ad457b93ab98890ffeee16611d2cbe5ffdec73da39185da59b56cef"
ATLAS="269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650"
MOD="BlueAlolaV01AetherGarden"
GARDEN=(26,24)
HAU=(2,(27,22),(27,23),"Hau nos jardins da Fundação")
ITEMS={"west":(3,(15,16),(15,15),"Full Heal do jardim oeste"),
       "east":(4,(35,16),(35,15),"Full Heal do jardim leste")}

def source(raw,reg):
    r=reg["maps"]
    need([k for k,v in r.items() if v["id"]==M]==[OWNER] and r[OWNER]["owner"]=="alola" and r[OWNER]["state"]=="reserved",
         "exterior Aether belongs to an unexpected MapID")
    b=raw.replace(b"\r\n",b"\n")
    need(sha256(b).hexdigest()==ART,"approved exterior matrix changed")
    j=json.loads(b)
    need(j["map_id"]==M and j["size"]==[52,43] and j["tileset_sha256"]==ATLAS and
         [tuple(a["tile"]) for a in j["visual_anchors"]]==[GARDEN,(26,10),(26,42)] and
         not j["functional_transfers"],"Aether visual sectors do not match the approved anchors")
    return j

def mount(raw,reg,outside,inside,index,files,hall_blob):
    need(M not in index and f"map{M}.rxdata" not in {p.casefold() for p in files},"refuse to replace existing Map6091")
    hall=loads(hall_blob);g=layout(hall);old=dict(hall.attrs["@events"])
    need(g[:2]==(38,54) and set(old)==set(range(1,13)) and GATE in dry(hall,inside),
         "Aether lab and 1F fights must precede the gardens")
    m=compile_map(source(raw,reg),outside)
    d=dry(m,outside)
    add_new(hall,{13:portal(13,"Alola V01: Recepção norte para jardins Aether",GATE,M,GARDEN,8,f"{MOD}.cross?(:into_garden)")})
    def npc(i,at,label,key,sprite,once=False):
        return ev(i,"Alola V01: "+label,at,[command(355,f"{MOD}.{key}".encode()),command(0)],sprite,repeats=not once)
    add_new(m,{1:portal(1,"Alola V01: Jardins Aether para recepção norte",GARDEN,6089,(23,3),2,f"{MOD}.cross?(:into_hall)"),
              2:npc(HAU[0],HAU[1],HAU[3],"hau","NPC_USUM_Hau")})
    for k,(i,at,_,label) in ITEMS.items():
        add_new(m,{i:npc(i,at,label,f"pickup(:{k})","Object ball",True)})
    n=connected(GARDEN,d)
    need({(26,10),HAU[2],*(row[2] for row in ITEMS.values())}<=n and (26,40) not in n and (26,42) not in d,
         "Aether north gardens need separated southern landing and physical anchors")
    floor=d-{(v.attrs["@x"],v.attrs["@y"]) for i,v in m.attrs["@events"].items() if i!=1}
    routes={}; p=GARDEN
    for tag, at in (( "hau",HAU[2]),("west",ITEMS["west"][2]),("east",ITEMS["east"][2]),("mansion",(26,11))):
        routes[tag]=path(p,at,floor-{GARDEN}|({GARDEN} if p==GARDEN else set()));p=at
    routes["back"]=path(p,(26,23),floor-{GARDEN})
    h,b=serialize(hall,extra_classes=CLASSES),serialize(m,extra_classes=CLASSES)
    need(loads(h)==hall and loads(b)==m and layout(hall)==g and
         all(hall.attrs["@events"][i]==v for i,v in old.items()),"garden link changed earlier hall content")
    return h,b,routes
