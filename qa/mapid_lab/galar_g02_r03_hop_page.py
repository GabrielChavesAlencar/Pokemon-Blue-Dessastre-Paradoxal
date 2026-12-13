"""Exact authoring contract for Hop outside Motostoke, before the Route 3 door."""
from hashlib import sha256

EVENT=7344
CAP=(0,13)
ROUTE3_APPROACH=(1,13)

def page(*,pages,check,probe,actor_probe,city,role,certified_city,contact):
    check(sha256(city).hexdigest()==certified_city,"signed Motostoke city input required")
    probe(city,role,CAP,ROUTE3_APPROACH,4)
    check(set(contact)=={"actor","stand","face","sprite"},"signed local actor coordinates required")
    cell,stand,look,sprite=(contact[k] for k in ("actor","stand","face","sprite"))
    check(tuple(cell) not in (CAP,ROUTE3_APPROACH) and tuple(stand) not in (CAP,ROUTE3_APPROACH) and
          1<=cell[0]<=8 and 1<=stand[0]<=8 and 11<=cell[1]<=16 and 11<=stand[1]<=16,
          "Hop blocks a native exit or moved outside the western Route 3 gate frontage")
    check(isinstance(sprite,str) and bool(sprite) and not any(x in sprite for x in ("..","/","\\")) and
          actor_probe(city,role,cell,stand,look),"Hop needs reachable dry actor and stance")
    cmd=b"BlueGalarMotostokeCeremony.active&.talk(:r03_hop,self) if defined?(BlueGalarMotostokeCeremony)"
    return EVENT,pages.action(EVENT,*cell,"GALAR_CEREMONY_R03_HOP",
                        [pages.cmd(355,0,cmd),pages.cmd(0,0)],sprite)
