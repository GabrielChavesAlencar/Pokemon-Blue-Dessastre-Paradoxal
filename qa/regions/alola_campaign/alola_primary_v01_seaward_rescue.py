"""Stage the USUM Seaward story actors on the existing approved sector."""
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, need
from alola_primary_v01_meadow_path import C_STAND, C_EDGE, NEBBY_STAND, ROPE, NEBBY
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

ACTORS={
  3:((25,19),"Esquadrao em Seaward","AlolaV01KukuiKanto",b"BlueAlolaV01SeawardRescue.fight"),
  4:((26,19),"Acompanhante em Seaward","AlolaV01LillieKanto",None),
  5:(NEBBY,"Nebby em Seaward","AlolaV01Nebby",b"BlueAlolaV01SeawardRescue.nebby"),
}

def mount(blob,caves):
    m=loads(blob)
    old=dict(m.attrs["@events"])
    geometry=layout(m)
    need(geometry[:2]==(34,27) and set(old)=={1,2} and m.attrs["@tileset_id"]==caves.attrs["@id"],
         "Seaward story requires the approved cave entrance and rope")
    floor=dry(m,caves)-{ROPE,C_EDGE}
    occupied={tile for tile,_,_,_ in ACTORS.values()}
    need(occupied<=floor and C_STAND in floor and NEBBY_STAND in floor and NEBBY_STAND not in occupied,
         "Seaward story actor moved off the dry corridor")
    before=connected(C_STAND,floor)
    need(connected(C_STAND,floor-occupied)==before-occupied,"Seaward story actors would cut off the cave")
    for k,(tile,role,sprite,call) in ACTORS.items():
        commands=[command(355,call),command(0)] if call else [command(0)]
        add_new(m,{k:ev(k,"Alola V01: "+role,tile,commands,sprite,repeats=False)})
    going=path(C_STAND,NEBBY_STAND,floor-occupied)
    back=path(NEBBY_STAND,C_STAND,floor-occupied)
    wire=serialize(m,extra_classes=CLASSES)
    actual=loads(wire)
    need(actual==m and layout(actual)==geometry and all(actual.attrs["@events"][k]==v for k,v in old.items()),
         "Seaward story changed approved map geometry or previous event")
    return wire,{"enter":going,"leave":back}
