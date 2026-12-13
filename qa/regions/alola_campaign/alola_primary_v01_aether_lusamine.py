"""Stage Lusamine and Nebby inside the approved chamber. No active Ultra Wormhole."""
from copy import deepcopy
from alola_primary_v01_opening import add_new,command,dry,ev,layout,need
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

MOD="BlueAlolaV01AetherLusamine"
ROWS={
    "lillie":(2,(13,12),(13,13),"Lillie diante da câmara","AlolaV01LillieKanto","lillie"),
    "lusamine":(3,(14,7),(14,8),"Lusamine na câmara","NPC_USUM_Lusamine","fight"),
    "guzma":(4,(17,8),(17,9),"Guzma acompanha Lusamine","AlolaV01SkullGrunt","witness"),
    "nebby":(5,(15,10),(15,11),"Nebby no cubo","AlolaV01Nebby","nebby"),
    "recon":(6,(11,11),(11,12),"Aviso do Esquadrão Ultra na câmara","AlolaV01KukuiKanto","afterword"),
}
def mount(blob,t):
    m=loads(blob);g=layout(m);old=dict(m.attrs["@events"])
    need(g[:2]==(28,20) and set(old)=={1},"Lusamine chamber requires the approved return to the foyer")
    for k,(i,at,_,label,sprite,action) in ROWS.items():
        v=ev(i,"Alola V01: "+label,at,[command(355,f"{MOD}.{action}".encode()),command(0)],sprite,
             repeats=k in {"lillie","nebby"})
        pg=v.attrs["@pages"]
        if k=="nebby":
            evolved=deepcopy(pg[0])
            evolved.attrs["@graphic"].attrs["@character_name"]=b"Followers/COSMOEM"
            evolved.attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"A"})
            pg.append(evolved)
        elif k=="recon":
            empty=deepcopy(pg.pop())
            empty.attrs["@condition"].attrs["@self_switch_valid"]=False
            pg[0].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
            pg.insert(0,empty)
        elif k in {"guzma","lusamine"}:
            pg[1].attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"A"})
        add_new(m,{i:v})
    d=dry(m,t); f=d-{(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}
    need(all({at,stand}<=d for _,at,stand,_,_,_ in ROWS.values()),"Aether chamber staging touches a wall")
    legs={"lillie":path((14,17),ROWS["lillie"][2],f),"lusamine":path(ROWS["lillie"][2],ROWS["lusamine"][2],f),
          "nebby":path(ROWS["lusamine"][2],ROWS["nebby"][2],f),
          "recon":path(ROWS["nebby"][2],ROWS["recon"][2],f),
          "exit":path(ROWS["recon"][2],(14,17),f),"rest_exit":path(ROWS["lillie"][2],(14,17),f)}
    out=serialize(m,extra_classes=CLASSES)
    need(loads(out)==m and g==layout(m) and all(old[i]==m.attrs["@events"][i] for i in old),
         "Lusamine stage cannot change the approved chamber tiles or entry")
    return out,legs
