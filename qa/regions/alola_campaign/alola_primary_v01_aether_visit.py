"""First Aether Paradise visit: approved dock, entrance hall and conservation garden."""
import json
from hashlib import sha256
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, masks, need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

DOCK,VISIT=6088,6089
ART="8d1047ac102a532a06e29e14c7d95f7e34f75a5a92b82257c5b60de514ec406e"
ATLAS="4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440"
MOD="BlueAlolaV01AetherVisit"
FABA="NPC_USUM_Aether_Foundation_Employee_Man"
WICKE="NPC_USUM_Aether_Foundation_Employee_Woman"
SHAPE=(38,54)
ORDER=[("aether_paradise_docks",6088),("aether_paradise_conservation",6089),
       ("aether_paradise_labs",6090),("aether_paradise_mansion",6091)]

def source(raw,registry):
    b=raw.replace(b"\r\n",b"\n")
    r=registry["maps"]
    for n,i in ORDER:
        k="alola:usum:"+n
        need([q for q,v in r.items() if v["id"]==i]==[k] and r[k]["state"]=="reserved" and
             r[k]["owner"]=="alola","Aether owner conflict")
    need(sha256(b).hexdigest()==ART,"approved Aether sectors were altered")
    j=json.loads(b)
    need(j["number"]==24 and j["map_id"]==[6088,6089,6090,6091] and not j["functional_transfers"] and
         len(j["sectors"])==8,"Aether photo source not the approved eight sectors")
    s=j["sectors"][:3]
    need([o["size"] for o in s]==[[37,23],[34,23],[38,27]] and all(o["atlas_sha256"]==ATLAS for o in s),
         "Aether first-visit sectors have the wrong palette or shape")
    return s

def composite(parts,t):
    w,h=SHAPE
    need(masks(t,"@passages",425)&15==15,"Aether floor separators no longer solid")
    layers=[[425]*(w*h),[0]*(w*h),[0]*(w*h)]
    for (dx,dy),s in zip([(2,0),(0,27)],parts):
        mw,mh=s["size"]
        for z in range(3):
            for y in range(mh):
                start=(dy+y)*w+dx
                layers[z][start:start+mw]=s["layers"][z][y*mw:(y+1)*mw]
    return compile_map({"size":list(SHAPE),"layers":layers},t)

def mount(raw,reg,t,index,files):
    known={p.casefold() for p in files}
    need(all(mid not in index and f"map{mid}.rxdata" not in known for mid in [DOCK,VISIT]),
         "first Aether visit cannot overwrite an existing owned file")
    s=source(raw,reg)
    a=compile_map(s[0],t); b=composite(s[1:],t)
    def gate(i,label,at,mid,land,dir,key):
        return portal(i,"Alola V01: "+label,at,mid,land,dir,f"{MOD}.{key}?")
    def actor(i,label,at,key,sprite):
        return ev(i,"Alola V01: "+label,at,[command(355,f"{MOD}.{key}".encode()),command(0)],sprite)
    add_new(a,{
      1:gate(1,"Docas para recepção Aether",(16,6),VISIT,(19,21),8,"into_reception"),
      2:actor(2,"Faba nas docas Aether",(29,12),"dock_faba",FABA),
    })
    add_new(b,{
      1:gate(1,"Recepção Aether para docas",(19,22),DOCK,(16,7),2,"into_dock"),
      2:gate(2,"Recepção Aether para conservação",(19,5),VISIT,(19,52),8,"into_conservation"),
      3:gate(3,"Conservação para recepção Aether",(19,53),VISIT,(19,6),2,"into_hall"),
      4:actor(4,"Wicke no primeiro encontro",(19,13),"wicke",WICKE),
      5:actor(5,"Lusamine na área de conservação",(16,34),"lusamine",WICKE),
    })
    ft=dry(a,t)-{(16,6),(29,12)}
    fv=dry(b,t)-{(19,5),(19,13),(16,34)}
    need({(29,13),(16,7)}<=connected((31,19),ft) and {(19,14),(19,6)}<=connected((19,21),fv) and
         (16,35) in connected((19,52),fv) and not connected((19,21),fv).intersection(connected((19,52),fv)),
         "Aether visit cannot physically reach the approved actors and separate floors")
    steps={
      "dock-faba":path((31,19),(29,13),ft),"dock-lift":path((29,13),(16,7),ft),
      "hall-wicke":path((19,21),(19,14),fv),"hall-lift":path((19,14),(19,6),fv),
      "garden-lusamine":path((19,52),(16,35),fv),"garden-return":path((16,35),(19,52),fv),
    }
    out={DOCK:serialize(a,extra_classes=CLASSES),VISIT:serialize(b,extra_classes=CLASSES)}
    need(loads(out[DOCK])==a and loads(out[VISIT])==b,"Aether changed in event compilation")
    return out,steps
