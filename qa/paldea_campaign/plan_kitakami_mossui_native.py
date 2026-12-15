"""Freeze the next continuous QA route using the installed source events, not direct map warps."""
import argparse
from collections import deque
from pathlib import Path

from compose_approved_opening_transfers import read_cells
from mount_approved_mossui_center import ARRIVAL, COUNTER, FRONT, INSIDE_CAP, OUTSIDE_CAP
from paldea_approved_intro_plan import ACADEMY, ACADEMY_DOOR, ACADEMY_STAIRS, CITY, D, plan as opening_plan
from stage_approved_kitakami_first_trip import ROAD, MOSSUI
from stage_approved_mossui_opening import CARETAKER, CARMINE
from stage_approved_opening_art import child, require


def plan(root):
    rows=opening_plan(root,provincial_only=True).decode("ascii").splitlines()
    require(rows[-1]==f"save\t{CITY}\t98\t46","Expected a previously proven same-save Mesagoza route")
    state=(CITY,(98,46))
    checked={}
    for mid in (CITY,ACADEMY,ROAD,MOSSUI):
        m,(w,h),cells=read_cells(child(root,f"Data/Map{mid}.rxdata").read_bytes())
        ents={(e.attrs["@x"],e.attrs["@y"]):e.attrs for e in m.attrs["@events"].values()}
        floor={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
        checked[mid]=(floor,ents)
    count=0
    def emit(*fields):
        rows.append("\t".join(str(x) for x in fields))

    def walk(end):
        nonlocal state
        mid,start=state
        floor,ents=checked[mid]
        available=(floor-set(ents))|{start}
        q=deque([start])
        steps={start:[]}
        while q and end not in steps:
            x,y=a=q.popleft()
            for direction,(dx,dy) in D.items():
                b=(x+dx,y+dy)
                if b in available and b not in steps:
                    steps[b]=steps[a]+[(direction,*b)]
                    q.append(b)
        require(end in steps,f"No surveyed walk on map {mid} from {start} to {end}")
        for direction,x,y in steps[end]:
            emit("walk",direction,mid,x,y)
        state=(mid,end)

    def action(at,spot,label,expected,dest):
        nonlocal state,count
        walk(at)
        mid,start=state
        event=checked[mid][1][spot]
        require(event["@name"].decode()==label and len(event["@pages"])==1 and
                event["@pages"][0].attrs["@trigger"]==0,"Native action does not match the QA owner")
        d,=[k for k,(x,y) in D.items() if (x,y)==(spot[0]-at[0],spot[1]-at[1])]
        emit("action",d,dest[0],*dest[1],mid,event["@id"],*spot,label,expected)
        state=dest
        count+=1

    def save():
        emit("save",state[0],*state[1])

    action((49,43),(49,42),ACADEMY_STAIRS,"invitations",(CITY,(49,40)))
    action((49,25),(49,24),ACADEMY_DOOR,"invitations",(ACADEMY,(20,19)))
    school="Paldea: Briar at the Academy [QA]"
    action((18,13),(18,12),school,"kit_trip_declined",(ACADEMY,(18,13)))
    save()
    action((18,13),(18,12),school,"kit_trip_accepted",(ROAD,(27,59)))
    path="Paldea: Kitakami Road toward Mossui [QA]"
    back="Paldea: Mossui toward Kitakami Road [QA]"
    action((41,21),(41,20),path,"kit_road_locked",(ROAD,(41,21)))
    action((27,59),(28,59),"Paldea: Briar on Kitakami Road [QA]","kit_mossui_briefing",(ROAD,(27,59)))
    save()
    action((41,21),(41,20),path,"kit_mossui_arrival",(MOSSUI,(1,30)))
    door="Paldea: Mossui Community Center entrance [QA]"
    action(FRONT,OUTSIDE_CAP,door,"kit_center_locked",(MOSSUI,FRONT))
    action((1,30),(1,31),back,"kit_road_return",(ROAD,(41,21)))
    action((41,21),(41,20),path,"kit_mossui_return",(MOSSUI,(1,30)))
    save()
    action(FRONT,CARMINE,"Paldea: Carmine at the Mossui Community Center [QA]","kit_carmine_result",(MOSSUI,FRONT))
    save()
    action(FRONT,OUTSIDE_CAP,door,"kit_center_entered",(MOSSUI,ARRIVAL))
    action(ARRIVAL,INSIDE_CAP,"Paldea: Mossui Community Center exit [QA]","kit_center_return",(MOSSUI,FRONT))
    action(FRONT,OUTSIDE_CAP,door,"kit_center_reentered",(MOSSUI,ARRIVAL))
    action(COUNTER,CARETAKER,"Paldea: Mossui Community Center caretaker [QA]","kit_caretaker",(MOSSUI,COUNTER))
    save()
    caretaker="Paldea: Mossui Community Center caretaker [QA]"
    action(COUNTER,CARETAKER,caretaker,"kit_study_rest",(MOSSUI,COUNTER))
    action(COUNTER,CARETAKER,caretaker,"kit_study_briefed",(MOSSUI,COUNTER))
    save()
    action(ARRIVAL,INSIDE_CAP,"Paldea: Mossui Community Center exit [QA]","kit_study_exit",(MOSSUI,FRONT))
    action((1,30),(1,31),back,"kit_study_road",(ROAD,(41,21)))
    briar="Paldea: Briar on Kitakami Road [QA]"
    action((27,59),(28,59),briar,"kit_study_home_declined",(ROAD,(27,59)))
    action((27,59),(28,59),briar,"kit_study_home",(ACADEMY,(18,13)))
    save()
    action((18,13),(18,12),school,"kit_study_revisit",(ROAD,(27,59)))
    require(count==22 and state==(ROAD,(27,59)),"Missing story proof steps")
    return ("\n".join(rows)+"\n").encode("ascii")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    require(not a.out.exists() and not a.out.resolve().is_relative_to(a.base.resolve()),"Choose fresh proof file")
    raw=plan(a.base)
    a.out.write_bytes(raw)
    print("PALDEA_APPROVED_KITAKAMI_ITINERARY_STATIC_OK",len(raw.splitlines()),"not_yet_Game_exe")
