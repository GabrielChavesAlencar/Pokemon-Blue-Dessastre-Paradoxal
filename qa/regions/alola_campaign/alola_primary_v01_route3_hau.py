"""Place returning Hau and Kukui beside the approved meadow exit."""
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_primary_v01_meadow_path import R3_STAND, R3_EDGE
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

ROW={
  3:((23,16),(23,17),"Hau depois de Nebby","NPC_USUM_Hau","meet_hau"),
  4:((25,16),(25,17),"Kukui indica Hala","AlolaV01KukuiKanto","meet_kukui"),
}

def stable_actor(id,tile,name,sprite,call):
    title="Alola V01: "+name
    e=ev(id,title,tile,[command(0)],through=True)
    show=ev(id,title,tile,[command(355,("BlueAlolaV01Route3Hau."+call).encode("ascii")),command(0)],sprite)
    active=show.attrs["@pages"][0]
    active.attrs["@condition"].attrs["@self_switch_valid"]=True
    e.attrs["@pages"].append(active)
    if id==3:
        hidden=ev(id,title,tile,[command(0)],through=True).attrs["@pages"][0]
        hidden.attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"B"})
        e.attrs["@pages"].append(hidden)
    return e

def mount(blob,outside):
    m=loads(blob)
    before=dict(m.attrs["@events"])
    layout0=layout(m)
    need(layout0[:2]==(43,44) and set(before)=={1,2} and
         m.attrs["@tileset_id"]==outside.attrs["@id"],"Hau needs the approved Route 3 and Meadow connection")
    floor=dry(m,outside)-{R3_EDGE}
    actors={v[0] for v in ROW.values()}
    stands={v[1] for v in ROW.values()}
    need(actors|stands<=floor and (stands&actors)==set(),"Route 3 story actors moved off the dry path")
    open0=connected(R3_STAND,floor)
    usable=floor-actors
    need(connected(R3_STAND,usable)==open0-actors,"Route 3 story actors would close a passage")
    for k,(tile,_,name,sprite,call) in ROW.items():
        add_new(m,{k:stable_actor(k,tile,name,sprite,call)})
    proof={
      "to-hau":path(R3_STAND,ROW[3][1],usable),
      "to-kukui":path(ROW[3][1],ROW[4][1],usable),
      "return":path(ROW[4][1],R3_STAND,usable),
    }
    wire=serialize(m,extra_classes=CLASSES)
    new=loads(wire)
    need(m==new and layout(new)==layout0 and
         all(new.attrs["@events"][k]==v for k,v in before.items()),"Hau altered the approved passage")
    return wire,proof
