"""Place the return visit's Aether House actors without altering original scenes."""
from alola_primary_v01_altar_ceremony import page
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

ACTORS={
    "guzma":(6067,18,(33,17),(33,18),"Guzma na volta à Aether House","AlolaV01SkullGrunt"),
    "hau":(6067,19,(34,17),(34,18),"Hau na volta à Aether House","NPC_USUM_Hau"),
    "nanu":(6103,18,(16,9),(16,10),"Nanu no salão da Aether House","NPC_USUM_Nanu"),
}
def mount(outer,inner,outside,inside):
    maps={6067:loads(outer),6103:loads(inner)}
    dims={m:layout(a) for m,a in maps.items()}
    old={m:dict(a.attrs["@events"]) for m,a in maps.items()}
    need(dims[6067][:2]==(50,42) and dims[6103][:2]==(26,35) and
         {1,2,3,4}<=set(old[6067]) and set(range(1,8))<=set(old[6103]),"Return Aether guardians need genuine maps")
    floors={6067:dry(maps[6067],outside),6103:dry(maps[6103],inside)}
    for key,(mid,i,at,where,label,art) in ACTORS.items():
        need({at,where}<=floors[mid],"The Purple Petal actor must occupy dry flooring")
        e=ev(i,"Alola V01: "+label,at,[command(355,f"BlueAlolaV01FinalPetals.{key}".encode()),command(0)],art)
        blank=page(e,"","A")
        blank.attrs["@condition"].attrs["@self_switch_valid"]=False
        e.attrs["@pages"][0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
        e.attrs["@pages"].insert(0,blank)
        add_new(maps[mid],{i:e})
    for mid,m in maps.items():
        floors[mid]-={(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}
    path((25,40),(33,18),floors[6067]);path((33,18),(36,17),floors[6067]);path((13,14),(16,10),floors[6103])
    blobs={mid:serialize(a,extra_classes=CLASSES) for mid,a in maps.items()}
    need(all(loads(blobs[mid])==a and layout(a)==dims[mid] and
        all(a.attrs["@events"][i]==v for i,v in old[mid].items()) for mid,a in maps.items()),
        "Aether House revisits may not overwrite history")
    return blobs
