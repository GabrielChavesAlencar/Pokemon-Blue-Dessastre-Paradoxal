"""Owner-checked Memorial Hill, Akala Outskirts and Ruins of Life approach."""
import json
from hashlib import sha256
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

R9,HILL,OUT,LIFE=6018,6051,6052,6053
MOD="BlueAlolaV01LifeCorridor"
ART={
    HILL:("memorial_hill",[72,37],"041026bb7f9a33bb38fe42104ee8aa2c3e7404cec0d118dd8e3500668fd2fa79"),
    OUT:("akala_outskirts",[58,52],"81317332f5c2f29607a9b87c058daa5e7a76ef9c4ba659c964d652d7bff7cc8d"),
    LIFE:("ruins_of_life",[40,49],"0e2a90adf5d7a748ea1c40c6bcff91224547eb0da7937461f751e78c027c2e64"),
}
PORTS={
    "into_hill":(R9,4,(23,25),HILL,(1,32),6,"Rota 9 para Memorial Hill"),
    "into_nine":(HILL,1,(0,32),R9,(23,24),8,"Memorial Hill para Rota 9"),
    "into_outskirts":(HILL,2,(71,29),OUT,(1,41),6,"Memorial Hill para Akala Outskirts"),
    "out_outskirts":(OUT,1,(0,41),HILL,(70,29),4,"Akala Outskirts para Memorial Hill"),
    "into_life":(OUT,2,(15,0),LIFE,(19,47),8,"Akala Outskirts para Ruínas da Vida"),
    "out_life":(LIFE,1,(19,48),OUT,(15,1),2,"Ruínas da Vida para Akala Outskirts"),
}
NPCS={
    "aether":(HILL,3,(64,28),"Representante Aether no Memorial","AlolaV01KukuiKanto",True),
    "grunt":(HILL,4,(66,28),"Recruta Skull no Memorial","NPC_USUM_Skull_Grunt_Man",False),
    "plumeria":(OUT,3,(15,3),"Plumeria em Akala Outskirts","NPC_USUM_Skull_Grunt_Woman",False),
    "lillie":(LIFE,2,(18,26),"Lillie nas Ruínas da Vida","AlolaV01LillieKanto",True),
    "olivia":(LIFE,3,(19,26),"Olivia nas Ruínas da Vida","NPC_USUM_Olivia",True),
}
def source(raw,reg):
    out={}
    for i,(name,shape,digest) in ART.items():
        k="alola:usum:"+name
        row=reg["maps"]
        b=raw[i].replace(b"\r\n",b"\n")
        need([key for key,v in row.items() if v["id"]==i]==[k] and row[k]["owner"]=="alola" and
             row[k]["state"]=="reserved" and sha256(b).hexdigest()==digest,"Akala ruin assets or owner mismatch")
        j=json.loads(b)
        need(j["map_id"]==i and j["size"]==shape and not j["functional_transfers"],"wrong approved Akala asset")
        out[i]=j
    return out

def mount(route_blob,raw,reg,sheet,index,files):
    known={p.casefold() for p in files}
    need(all(i not in index and f"map{i}.rxdata" not in known for i in ART),"Akala ruin maps already occupied")
    r9=loads(route_blob)
    g=layout(r9)
    existing=dict(r9.attrs["@events"])
    need(g[:2]==(36,28) and set(existing)=={1,2,3},"Memorial must follow the approved Konikoni gate")
    maps={i:compile_map(j,sheet) for i,j in source(raw,reg).items()}
    maps[R9]=r9
    for key,(m,i,at,dest,xy,face,label) in PORTS.items():
        add_new(maps[m],{i:portal(i,"Alola V01: "+label,at,dest,xy,face,f"{MOD}.{key}?")})
    for key,(m,i,at,label,sprite,repeats) in NPCS.items():
        add_new(maps[m],{i:ev(i,"Alola V01: "+label,at,[command(355,f"{MOD}.{key}".encode()),command(0)],
                               sprite,repeats=repeats)})
    floor={i:dry(m,sheet)-{xy for x,_,xy,*_ in PORTS.values() if x==i}-
         {xy for x,_,xy,*_ in NPCS.values() if x==i} for i,m in maps.items()}
    need({(64,29),(66,29),(70,29)}<=connected((1,32),floor[HILL]) and
         {(15,4),(15,1)}<=connected((1,41),floor[OUT]) and
         {(18,27),(19,27)}<=connected((19,47),floor[LIFE]),"an Akala mission gate is not physically reachable")
    walks={}
    for name,m,a,b in [
      ("r9-hill",R9,(5,10),(23,24)), ("hill-aether",HILL,(1,32),(64,29)),
      ("hill-skull",HILL,(64,29),(66,29)), ("hill-out",HILL,(66,29),(70,29)),
      ("out-plumeria",OUT,(1,41),(15,4)), ("out-gate",OUT,(15,4),(15,1)),
      ("life-lillie",LIFE,(19,47),(18,27)), ("life-olivia",LIFE,(18,27),(19,27)),
      ("life-return",LIFE,(19,27),(19,47)), ("life-revisit",LIFE,(19,47),(19,27)),
    ]:
        walks[name]=path(a,b,floor[m])
    builds={i:serialize(m,extra_classes=CLASSES) for i,m in maps.items()}
    need(all(loads(b)==maps[i] for i,b in builds.items()) and layout(r9)==g and
         all(r9.attrs["@events"][i]==e for i,e in existing.items()),"Memorial rewrote previous events or art")
    return builds,walks
