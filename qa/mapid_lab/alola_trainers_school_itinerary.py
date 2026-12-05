"""AL01k: pin a true orthogonal native school-yard roundtrip before opening the runner slot."""
import json

from alola_trainers_school import ID, finish, geometry, load_plan, need

START = (17,27)
STEPS,BLOCKS=106,3
DELTA={2:(0,1),4:(-1,0),6:(1,0),8:(0,-1)}
PARKED=[[17,17],[10,17],[17,17],[25,17],[17,17],[17,11],8,[17,21],[4,21],[4,13],[5,13],6,[4,13],[4,21],[17,21],[17,27],2]
REQUIRED={(10,17),(25,17),(17,11),(4,20),(5,13)}
BARRIERS={(17,28),(17,10),(6,13)}


def itinerary(d, layers, walls, route=PARKED):
    floor=finish(d,layers,walls)
    current=START
    visited={current}
    denied=set()
    operations=[]
    count=0
    for waypoint in route:
        x,y=current
        if type(waypoint) is int:
            dx,dy=DELTA[waypoint]
            p=x+dx,y+dy
            need(p in walls and p in BARRIERS,"unexpected opened or unknown cap")
            denied.add(p)
            operations.append(f"B {waypoint}")
        else:
            a,b=waypoint
            need((x==a)!=(y==b),"route segment must be nonempty and axial")
            dx=(a>x)-(a<x)
            dy=(b>y)-(b<y)
            while (x,y)!=(a,b):
                x,y=x+dx,y+dy
                need((x,y) in floor,"route hit an authored obstacle")
                visited.add((x,y))
                count+=1
            current=(a,b)
            operations.append(f"M {a} {b}")
    need(current==START and REQUIRED<=visited and denied==BARRIERS and
         count==STEPS and len(operations)==17,"roundtrip, landmarks or control count changed")
    return ("\n".join(operations)+"\n").encode("ascii")


def contract():
    doc,donor=load_plan()
    layers,walls=geometry(doc)
    return doc,donor,layers,walls,itinerary(doc,layers,walls)


if __name__=="__main__":
    doc,kanto,layers,walls,encoded=contract()
    print("MAPID_ALOLA_TRAINERS_SCHOOL_NATIVE_ITINERARY_STATIC_OK",json.dumps(
        {"reference_id":ID,"steps":STEPS,"blocked_probes":BLOCKS,"native_executed":False,
         "roundtrip_cases":1,"opened_ports":0,"installed":False},sort_keys=True))
