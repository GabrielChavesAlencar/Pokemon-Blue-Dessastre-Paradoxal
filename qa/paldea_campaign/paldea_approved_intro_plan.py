"""Prepare a continuous New Game itinerary for the three real Paldea intro events."""
from collections import deque

from compose_approved_opening_transfers import read_cells

HOME=8027
CABO=8000
SPAWN=(13,13)
D={2:(0,1),4:(-1,0),6:(1,0),8:(0,-1)}
MOM="Paldea: Mom at home [QA]"
GEAR="Paldea: bag and hat by the bed [QA]"
CLAVELL="Paldea: Clavell presents partners [QA]"
STAIRS="Cabo Poco stairs [QA]"
DOOR="Cabo Poco home door [QA]"

def plan(root):
    scanned={}
    for mid in [HOME,CABO]:
        obj,(w,h),cells=read_cells((root/f"Data/Map{mid}.rxdata").read_bytes())
        floor={(i%w,i//w) for i,t in enumerate(cells[:w*h]) if t==385}
        rows={(v.attrs["@x"],v.attrs["@y"]):v for v in obj.attrs["@events"].values()}
        scanned[mid]=(floor,rows)
    mid,position=HOME,SPAWN
    lines=[]
    allow_mom=False

    def movement(end):
        nonlocal position
        floor,rows=scanned[mid]
        ignored={k for k,v in rows.items() if allow_mom and v.attrs["@name"]==MOM.encode()}
        reachable=(floor-set(rows))|ignored
        reachable|={position}
        if end not in reachable: raise ValueError(f"Target obstructed {mid} {end}")
        paths={position:[]}
        work=deque([position])
        while work and end not in paths:
            a=work.popleft()
            for direction,(dx,dy) in D.items():
                to=(a[0]+dx,a[1]+dy)
                if to in reachable and to not in paths:
                    paths[to]=paths[a]+[(direction,*to)]
                    work.append(to)
        if end not in paths: raise ValueError(f"No physical route from {mid} {position} to {end}")
        for direction,x,y in paths[end]: lines.append(("walk",direction,mid,x,y))
        position=end

    def trigger(mode,label,stance,target,number,dest,state):
        nonlocal mid,position,allow_mom
        movement(stance)
        floor,rows=scanned[mid]
        obj=rows[target].attrs
        page=obj["@pages"][0].attrs
        dx,dy=target[0]-stance[0],target[1]-stance[1]
        direction=next(d for d,delta in D.items() if delta==(dx,dy))
        if obj["@name"].decode()!=label or page["@trigger"]!=number:
            raise ValueError("Wrong real event at "+str((mid,target,label)))
        if mode=="touch" and target not in floor: raise ValueError(f"Touch event can't be reached: {label}")
        eventid=obj["@id"]
        lines.append((mode,direction,*dest,mid,eventid,*target,label,state))
        mid,position=dest[0],tuple(dest[1:])
        if label==MOM: allow_mom=True

    # The player attempts the gear early, then performs the authentic order.
    trigger("action",GEAR,(18,12),(19,12),0,(HOME,18,12),"none")
    trigger("action",STAIRS,(7,7),(6,7),0,(HOME,52,14),"none")
    trigger("touch",MOM,(51,14),(51,15),1,(HOME,51,15),"mom")
    trigger("action",STAIRS,(52,14),(52,13),0,(HOME,7,7),"mom")
    trigger("action",GEAR,(18,12),(19,12),0,(HOME,18,12),"gear")
    trigger("action",STAIRS,(7,7),(6,7),0,(HOME,52,14),"gear")
    trigger("touch",DOOR,(51,16),(51,17),1,(CABO,14,16),"gear")
    trigger("touch",CLAVELL,(18,14),(19,14),1,(CABO,19,14),"intro")
    trigger("action","Paldea: physical QUAXLY [QA]",(51,17),(51,18),0,(CABO,51,17),"declined")
    trigger("action","Paldea: physical FUECOCO [QA]",(50,17),(50,18),0,(CABO,50,17),"partner")
    trigger("touch","Paldea: Mom's farewell [QA]",(54,17),(54,16),1,(CABO,54,16),"partner")
    trigger("action","Paldea: Nemona first beach battle [QA]",(60,16),(61,16),0,(CABO,60,16),"beach")
    lines.append(("save",CABO,60,16))
    trigger("action","Paldea: Nemona first beach battle [QA]",(60,16),(61,16),0,(CABO,60,16),"beach")
    if not sum(line[0]=="walk" for line in lines)>30: raise ValueError("Unexpectedly short campaign walk")
    return ("\n".join("\t".join(map(str,l)) for l in lines)+"\n").encode("ascii")
