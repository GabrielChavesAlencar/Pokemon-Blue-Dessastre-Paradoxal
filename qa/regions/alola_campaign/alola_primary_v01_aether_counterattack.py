"""Re-use Aether 1F for the rescue's three native Multi Battles."""
from copy import deepcopy
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MOD="BlueAlolaV01AetherCounterattack"
MAN="NPC_USUM_Aether_Foundation_Employee_Man"
WOMAN="NPC_USUM_Aether_Foundation_Employee_Woman"
GATE=(23,2)
ACTORS={
    "hau":(7,(19,8),(19,9),"Recepção: primeira dupla Aether",MAN,"battle(:hau)"),
    "hau_other":(8,(20,8),(20,9),"Recepção: segunda guarda Aether",WOMAN,"warning"),
    "gladion":(9,(16,6),(16,7),"Recepção: dupla enfrentada com Gladion",MAN,"battle(:gladion)"),
    "gladion_other":(10,(17,6),(17,7),"Recepção: reforço oeste",MAN,"warning"),
    "faba":(11,(23,5),(23,6),"Recepção: Faba e reforços",MAN,"battle(:faba)"),
    "faba_other":(12,(22,5),(22,6),"Recepção: reforço de Faba",WOMAN,"warning"),
}
def mount(blob,t):
    m=loads(blob);g=layout(m);old=deepcopy(m.attrs["@events"])
    need(g[:2]==(38,54) and set(old)==set(range(1,7)),"recepção must include original visits, lift and lone Faba")
    wicke=m.attrs["@events"][4]
    page=deepcopy(wicke.attrs["@pages"][0])
    page.attrs["@list"]=[command(355,f"{MOD}.wicke".encode()),command(0)]
    page.attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"C"})
    wicke.attrs["@pages"].append(page)
    for key,(i,at,_,label,sprite,action) in ACTORS.items():
        v=ev(i,"Alola V01: "+label,at,[command(355,f"{MOD}.{action}".encode()),command(0)],sprite,repeats=False)
        pages=v.attrs["@pages"]; empty=deepcopy(pages.pop())
        empty.attrs["@condition"].attrs["@self_switch_valid"]=False
        pages[0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
        pages.insert(0,empty)
        add_new(m,{i:v})
    d=dry(m,t)
    need({GATE,(23,3)}<=d and all({at,stand}<=d for _,at,stand,_,_,_ in ACTORS.values()),
         "1F staged counterattack intersects original architecture")
    f=d-{(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}
    steps={"hau":path((19,6),(19,9),f),"wicke":path((19,9),(19,14),f),
           "gladion":path((19,14),(16,7),f),"faba":path((16,7),(23,6),f),
           "north":path((23,6),(23,3),f-{GATE})}
    out=serialize(m,extra_classes=CLASSES)
    need(loads(out)==m and g==layout(m) and wicke.attrs["@pages"][:-1]==old[4].attrs["@pages"] and
         all(m.attrs["@events"][i]==v for i,v in old.items() if i!=4),
         "counterattack changed earlier hall pages or tiles")
    return out,steps
