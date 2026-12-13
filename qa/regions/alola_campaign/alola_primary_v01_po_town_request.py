"""Return to the approved Aether House after Ghostium, then meet Grimsley by the water."""
from copy import deepcopy
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

V,R,A,I=6007,6024,6067,6103
MOD="BlueAlolaV01PoTownRequest"
ACTORS={
    "plumeria":(A,5,(38,20),(38,21),8,"Plumeria de volta a Aether House","NPC_USUM_Skull_Grunt_Woman",True),
    "grunt_one":(A,6,(37,20),None,0,"Recruta junto a Plumeria","NPC_USUM_Skull_Grunt_Man",True),
    "grunt_two":(A,7,(39,20),None,0,"Acompanhante de Plumeria","NPC_USUM_Skull_Grunt_Man",True),
    "child":(I,8,(10,8),(10,9),8,"Criança procura Yungoos","NPC_B2W2_Preschooler_Boy",False),
    "grimsley":(R,3,(34,31),(34,32),8,"Grimsley e a moeda","NPC_B2W2_Grimsley",False),
}
def hidden(i,name,xy,sprite,script,erased):
    a=ev(i,"Alola V01: "+name,xy,[command(355,script.encode()),command(0)] if script else [command(0)],sprite,repeats=False)
    parts=a.attrs["@pages"]
    blank=deepcopy(parts[1])
    blank.attrs["@condition"].attrs["@self_switch_valid"]=False
    parts[0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
    if not erased:
        parts.pop()
    parts.insert(0,blank)
    return a

def mount(blobs,outside,inside):
    maps={k:loads(v) for k,v in blobs.items()}
    need(set(maps)=={V,R,A,I},"Po Town request needs four approved maps")
    prev={mid:(layout(m),dict(m.attrs["@events"])) for mid,m in maps.items()}
    for mid,sh,n in [(V,(78,42),6),(R,(48,48),2),(A,(50,42),4),(I,(26,35),7)]:
        g,e=prev[mid]
        need(g[:2]==sh and set(e)==set(range(1,n+1)),"Po Town request prior chapter mismatch")
    for key,(mid,i,xy,_,d,name,sprite,erased) in ACTORS.items():
        add_new(maps[mid],{i:hidden(i,name,xy,sprite,f"{MOD}.{key}" if d else "",erased)})
    f={k:dry(m,inside if k==I else outside)-{(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}
       for k,m in maps.items()}
    legs={}
    for k,m,p,q in [
      ("tapu-west",V,(33,38),(13,13)),("yard-plumeria",A,(25,40),(38,21)),
      ("yard-house",A,(38,21),(36,17)),("child",I,(13,14),(10,9)),("child-return",I,(10,9),(13,14)),
      ("yard-return",A,(36,17),(25,40)),("grimsley",R,(43,30),(34,32)),
    ]:
        legs[k]=(m,path(p,q,f[m]))
    out={mid:serialize(m,extra_classes=CLASSES) for mid,m in maps.items() if mid!=V}
    need(all(loads(b)==maps[i] and layout(maps[i])==prev[i][0] and
      all(maps[i].attrs["@events"][k]==value for k,value in prev[i][1].items()) for i,b in out.items()),
      "Po Town request changed approved art or existing events")
    return out,legs
