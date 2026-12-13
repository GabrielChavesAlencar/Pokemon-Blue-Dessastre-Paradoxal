"""Author only the two signed Galar town Taxi contacts; no stock Fly alias."""
from hashlib import sha256

STOPS={"motostoke":(7002,7360,"motostoke_to_wedgehurst"),"wedgehurst":(7001,7361,"wedgehurst_to_motostoke")}
PEER={"motostoke":"wedgehurst","wedgehurst":"motostoke"}

def compose(*,pages,check,probe,maps,roles,layout,pins):
    check(set(maps)==set(roles)==set(layout)==set(pins)==set(STOPS),"missing signed Taxi stops")
    for key,body in maps.items():
        check(sha256(body).hexdigest()==pins[key],"Taxi source role changed: "+key)
        row=layout[key]
        check(set(row)=={"actor","stand","face","arrival","sprite"} and
            tuple(row["arrival"][:2])==tuple(row["stand"]) and row["arrival"][2] in (2,4,6,8) and
            len(row["arrival"])==3 and row["sprite"]=="BlueGalarTaxiStewardQA",
            "Taxi receiving stand must have an authenticated corresponding return NPC")
        check(probe(maps[key],roles[key],row["actor"],row["stand"],row["face"]),
            "Taxi actor or stand is not on the exact dry proof")
    out={}
    for src,(mid,eid,key) in STOPS.items():
        actor=layout[src]["actor"]
        dst=PEER[src]
        peer=STOPS[dst][0]
        test=("BlueGalarRegionalTaxi.active && BlueGalarRegionalTaxi.active.authorize!(:%s,self)"%key).encode()
        out[src]={eid:pages.action(eid,*actor,"GALAR_TAXI_"+src.upper(),[
            pages.cmd(111,0,12,test),
            pages.cmd(201,1,0,peer,*layout[dst]["arrival"],0),
            pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)],layout[src]["sprite"])}
    return out
