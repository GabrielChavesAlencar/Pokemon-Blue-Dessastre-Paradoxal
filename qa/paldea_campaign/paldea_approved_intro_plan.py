"""Prepare a continuous New Game itinerary for the three real Paldea intro events."""
from collections import deque

from compose_approved_opening_transfers import read_cells

HOME=8027
CABO=8000
POCO=8028
CAVE=8029
AREA=8012
TOWN=8001
CITY=8002
ACADEMY=8031
CORTONDO=8003
SOUTH_TWO=8013
SOUTH_THREE=8014
SHROODLE="Paldea: Team Star Shroodle [QA]"
ORB="Paldea: Nemona offers the Tera Orb [QA]"
YUNGOOS="Paldea: Team Star Yungoos [QA]"
ACADEMY_STAIRS="Paldea: stairs toward the Academy [QA]"
ACADEMY_DOOR="Paldea: front door of the Academy [QA]"
ACADEMY_RETURN="Paldea: return to the Academy stairway [QA]"
WELCOME="Paldea: Nemona welcomes you to the Academy [QA]"
TOWN_NORTH="Paldea: Los Platos north path [QA]"
ROUND_CENTER="Paldea: round the south Center toward the bridge [QA]"
NEMONA_GATE="Paldea: Nemona challenges at the Mesagoza gate [QA]"
CITY_GATE="Paldea: open south gate to Mesagoza [QA]"
CITY_BACK="Paldea: return from Mesagoza to Area One [QA]"
NORTH_ROAD="Paldea: north road after lighthouse [QA]"
SOUTH_BACK="Paldea: south road back to Poco Path [QA]"
TOWN_ROAD="Paldea: town road to Los Platos [QA]"
TOWN_BACK="Paldea: Los Platos road to Area One [QA]"
CLINIC="Paldea: Nemona introduces the Los Platos Center [QA]"
NURSE="Paldea: Los Platos nurse [QA]"
CLIFF="Paldea: cliff discovery [QA]"
PARTNER="Paldea: companion in the lower cove [QA]"
MOUTH="Paldea: lower mouth to Inlet Grotto [QA]"
RETURN="Paldea: lower mouth to Poco Path [QA]"
ROCK1="Paldea: guide breaks first rock [QA]"
PACK="Paldea: guide disperses Houndour [QA]"
ROCK2="Paldea: guide breaks second rock [QA]"
RESCUE="Paldea: Houndoom rescue [QA]"
LEDGE="Paldea: Nemona at upper grotto ledge [QA]"
DROP="Paldea: one-way drop to lighthouse road [QA]"
ARVEN="Paldea: Arven at lighthouse facade [QA]"
TOP="Paldea: ladder up to lighthouse lookout [QA]"
DOWN="Paldea: ladder down from lighthouse lookout [QA]"
LOOKOUT="Paldea: Nemona lighthouse lookout [QA]"
GATE="Paldea: gate to Poco Path [QA]"
BACK="Paldea: return to Cabo Poco [QA]"
FAREWELL="Paldea: Mom's farewell [QA]"
SPAWN=(13,13)
D={2:(0,1),4:(-1,0),6:(1,0),8:(0,-1)}
MOM="Paldea: Mom at home [QA]"
GEAR="Paldea: bag and hat by the bed [QA]"
CLAVELL="Paldea: Clavell presents partners [QA]"
STAIRS="Cabo Poco stairs [QA]"
DOOR="Cabo Poco home door [QA]"

def plan(root, *, provincial_only=False):
    scanned={}
    for mid in [HOME,CABO,POCO,CAVE,AREA,TOWN,CITY,ACADEMY,SOUTH_TWO,SOUTH_THREE]+([] if provincial_only else [CORTONDO]):
        obj,(w,h),cells=read_cells((root/f"Data/Map{mid}.rxdata").read_bytes())
        floor={(i%w,i//w) for i,t in enumerate(cells[:w*h]) if t==385}
        rows={(v.attrs["@x"],v.attrs["@y"]):v for v in obj.attrs["@events"].values()}
        scanned[mid]=(floor,rows)
    mid,position=HOME,SPAWN
    lines=[]
    passed=set()

    def movement(end):
        nonlocal position
        floor,rows=scanned[mid]
        ignored=set()
        for k,v in rows.items():
            name=v.attrs["@name"].decode()
            if name not in passed or k not in floor: continue
            pages=v.attrs["@pages"]
            if name in (ROCK1,PACK,ROCK2):
                condition=pages[-1].attrs["@condition"].attrs
                if len(pages)!=2 or not pages[-1].attrs["@through"] or not condition["@self_switch_valid"] or condition["@self_switch_ch"]!=b"A":
                    raise ValueError("Wrong cleared Grotto page for "+name)
                ignored.add(k)
            elif pages[0].attrs["@through"]:
                ignored.add(k)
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
        nonlocal mid,position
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
        if label in {MOM,CLAVELL,ROCK1,PACK,ROCK2}: passed.add(label)

    # The player attempts the gear early, then performs the authentic order.
    trigger("action",GEAR,(18,12),(19,12),0,(HOME,18,12),"none")
    trigger("action",STAIRS,(7,7),(6,7),0,(HOME,52,14),"none")
    trigger("touch",MOM,(51,14),(51,15),1,(HOME,51,15),"mom")
    trigger("action",STAIRS,(52,14),(52,13),0,(HOME,7,7),"mom")
    trigger("action",GEAR,(18,12),(19,12),0,(HOME,18,12),"gear")
    trigger("action",STAIRS,(7,7),(6,7),0,(HOME,52,14),"gear")
    trigger("touch",DOOR,(51,16),(51,17),1,(CABO,14,16),"gear")
    trigger("touch",CLAVELL,(18,14),(19,14),1,(CABO,19,14),"intro")
    trigger("touch",GATE,(32,1),(32,0),1,(CABO,32,0),"intro")
    trigger("action","Paldea: physical QUAXLY [QA]",(51,17),(51,18),0,(CABO,51,17),"declined")
    trigger("action","Paldea: physical FUECOCO [QA]",(50,17),(50,18),0,(CABO,50,17),"partner")
    trigger("touch","Paldea: Mom's farewell [QA]",(54,17),(54,16),1,(CABO,54,16),"partner")
    trigger("action","Paldea: Nemona first beach battle [QA]",(60,16),(61,16),0,(CABO,60,16),"beach")
    trigger("action","Paldea: Nemona first beach battle [QA]",(60,16),(61,16),0,(CABO,60,16),"beach")
    trigger("touch",FAREWELL,(55,16),(54,16),1,(CABO,54,16),"gift")
    trigger("touch",FAREWELL,(55,16),(54,16),1,(CABO,54,16),"gift")
    trigger("touch",GATE,(32,1),(32,0),1,(POCO,23,65),"gift")
    trigger("touch",BACK,(23,65),(23,66),1,(CABO,32,1),"gift")
    trigger("touch",GATE,(32,1),(32,0),1,(POCO,23,65),"gift")
    npc="Paldea: Nemona catching tutorial [QA]"
    for state in ("tutorial","tutorial","caught"):
        trigger("action",npc,(24,62),(25,62),0,(POCO,24,62),state)
    trigger("action",npc,(24,62),(25,62),0,(POCO,24,62),"caught")
    trigger("action",CLIFF,(20,46),(19,46),0,(POCO,11,58),"cove")
    trigger("touch",MOUTH,(10,55),(10,54),1,(POCO,10,54),"cove")
    trigger("action",PARTNER,(11,58),(12,58),0,(POCO,11,58),"cove")
    trigger("action",PARTNER,(11,58),(12,58),0,(POCO,11,58),"fed")
    trigger("touch",MOUTH,(10,55),(10,54),1,(CAVE,31,52),"fed")
    trigger("touch",RETURN,(31,52),(31,53),1,(POCO,10,55),"fed")
    trigger("touch",MOUTH,(10,55),(10,54),1,(CAVE,31,52),"fed")
    trigger("action",ROCK1,(30,38),(30,37),0,(CAVE,30,38),"g1")
    trigger("action",PACK,(29,28),(29,27),0,(CAVE,29,28),"g2")
    trigger("action",ROCK2,(28,23),(28,22),0,(CAVE,28,23),"g3")
    trigger("action",RESCUE,(26,15),(26,14),0,(POCO,35,19),"rescued")
    trigger("action",DROP,(34,19),(33,19),0,(POCO,34,19),"rescued")
    trigger("action",LEDGE,(35,19),(35,20),0,(POCO,35,19),"swift")
    trigger("action",LEDGE,(35,19),(35,20),0,(POCO,35,19),"swift")
    trigger("action",DROP,(34,19),(33,19),0,(POCO,32,19),"swift")
    trigger("action",TOP,(24,8),(24,7),0,(POCO,24,8),"swift")
    trigger("action",ARVEN,(25,10),(25,9),0,(POCO,25,10),"arven")
    trigger("action",ARVEN,(25,10),(25,9),0,(POCO,25,10),"arven")
    trigger("touch",NORTH_ROAD,(25,1),(25,0),1,(POCO,25,0),"arven")
    trigger("action",TOP,(24,8),(24,7),0,(POCO,24,2),"arven")
    trigger("action",LOOKOUT,(24,2),(24,1),0,(POCO,24,2),"viewed")
    trigger("action",LOOKOUT,(24,2),(24,1),0,(POCO,24,2),"viewed")
    trigger("action",DOWN,(24,2),(23,2),0,(POCO,24,8),"viewed")
    trigger("touch",NORTH_ROAD,(25,1),(25,0),1,(AREA,32,48),"viewed")
    trigger("touch",SOUTH_BACK,(32,48),(32,49),1,(POCO,25,1),"viewed")
    trigger("touch",NORTH_ROAD,(25,1),(25,0),1,(AREA,32,48),"viewed")
    trigger("touch",TOWN_ROAD,(35,28),(36,28),1,(TOWN,40,36),"viewed")
    trigger("touch",TOWN_BACK,(40,36),(40,37),1,(AREA,35,28),"viewed")
    trigger("touch",TOWN_ROAD,(35,28),(36,28),1,(TOWN,40,36),"viewed")
    trigger("action",CLINIC,(37,25),(37,24),0,(TOWN,37,25),"clinic")
    trigger("action",NURSE,(38,25),(38,24),0,(TOWN,38,25),"clinic")
    trigger("action",NURSE,(38,25),(38,24),0,(TOWN,38,25),"healed")
    trigger("action",CLINIC,(37,25),(37,24),0,(TOWN,37,25),"healed")
    trigger("touch",TOWN_NORTH,(24,1),(24,0),1,(AREA,36,24),"healed")
    trigger("action",ROUND_CENTER,(32,13),(32,12),0,(AREA,31,8),"healed")
    trigger("action",CITY_GATE,(31,1),(31,0),0,(AREA,31,1),"healed")
    trigger("action",NEMONA_GATE,(31,2),(32,2),0,(AREA,31,2),"rival")
    trigger("action",NEMONA_GATE,(31,2),(32,2),0,(AREA,31,2),"rival")
    trigger("action",CITY_GATE,(31,1),(31,0),0,(CITY,49,87),"rival")
    trigger("touch",CITY_BACK,(49,87),(49,88),1,(AREA,31,1),"rival")
    trigger("action",CITY_GATE,(31,1),(31,0),0,(CITY,49,87),"rival")
    trigger("action","Paldea: east road from Mesagoza [QA]",(98,46),(99,46),0,(CITY,98,46),"rival")
    trigger("action",ACADEMY_STAIRS,(49,43),(49,42),0,(CITY,49,43),"rival")
    trigger("action",SHROODLE,(47,47),(47,46),0,(CITY,47,47),"star1")
    trigger("action",ORB,(49,47),(49,46),0,(CITY,49,47),"star2")
    trigger("action",YUNGOOS,(51,47),(51,46),0,(CITY,51,47),"star3")
    trigger("action",ACADEMY_STAIRS,(49,43),(49,42),0,(CITY,49,40),"star3")
    trigger("action",ACADEMY_DOOR,(49,25),(49,24),0,(ACADEMY,20,19),"star3")
    trigger("action",WELCOME,(20,13),(20,12),0,(ACADEMY,20,13),"welcome")
    lines.append(("save",ACADEMY,20,13))
    trigger("action",WELCOME,(20,13),(20,12),0,(ACADEMY,20,13),"welcome")
    trigger("action",ACADEMY_RETURN,(20,19),(20,20),0,(CITY,49,25),"welcome")
    trigger("action",ACADEMY_DOOR,(49,25),(49,24),0,(ACADEMY,20,19),"welcome")
    # Exercise the desk's authentic event menu before and after prerequisites.
    def act_near(label,mid_id,at,state):
        floor,events=scanned[mid_id]
        stances=[(at[0]-dx,at[1]-dy) for dx,dy in D.values()]
        for stance in stances:
            if stance not in floor or stance in events: continue
            try:
                movement(stance)
            except ValueError:
                continue
            trigger("action",label,stance,at,0,(mid_id,*stance),state)
            return
        raise ValueError("No reachable actor interaction: "+label)

    desk="Paldea: Academy travel terminal [QA]"
    front=(21,10)
    trigger("action",desk,front,(21,9),0,(ACADEMY,*front),"desk_cancel")
    for phase,landing,actor,label in [
        ("homeroom",(56,16),(65,11),"Jacq first homeroom"),
        ("staff",(77,40),(73,33),"Nemona and La Primera in the staff room"),
        ("cafeteria",(88,17),(86,13),"Arven and Cassiopeia in the cafeteria"),
        ("director",(16,42),(16,37),"professor briefing in Clavell office"),
        ("dorm",(47,38),(45,32),"first night in the Academy dorm"),
    ]:
        trigger("action",desk,front,(21,9),0,(ACADEMY,*landing),"desk_"+phase)
        if phase=="dorm":
            act_near("Paldea: "+label+" [QA]",ACADEMY,actor,"dorm_cancel")
        act_near("Paldea: "+label+" [QA]",ACADEMY,actor,"done_"+phase)
        if phase=="cafeteria":
            act_near("Paldea: "+label+" [QA]",ACADEMY,actor,"done_"+phase)
        trigger("action","Paldea: Academy return from "+phase+" [QA]",landing,(landing[0],landing[1]+1),0,
                (ACADEMY,*front),"done_"+phase)
    trigger("action",desk,front,(21,9),0,(CITY,59,27),"desk_schoolyard")
    trigger("action","Paldea: return from the Academy schoolyard [QA]",(59,27),(60,27),0,
            (ACADEMY,*front),"done_dorm")
    trigger("action",desk,front,(21,9),0,(CITY,59,27),"desk_schoolyard")
    trigger("action","Paldea: Clavell announces the Treasure Hunt [QA]",(59,27),(59,26),0,
            (CITY,59,27),"announcement")
    trigger("action","Paldea: return from the Academy schoolyard [QA]",(59,27),(60,27),0,
            (CITY,49,25),"announcement")
    act_near("Paldea: Nemona at the start of the Treasure Hunt [QA]",CITY,(49,30),"invitations")
    lines.append(("save",mid,*position))
    act_near("Paldea: Arven at the start of the Treasure Hunt [QA]",CITY,(51,30),"invitations")
    trigger("action","Paldea: stairs back to Mesagoza plaza [QA]",(49,40),(49,41),0,(CITY,49,43),"invitations")
    trigger("action","Paldea: west road from Mesagoza [QA]",(1,50),(0,50),0,(SOUTH_TWO,64,30),"invitations")
    trigger("action","Paldea: return from South Province Area Two [QA]",(64,30),(65,30),0,(CITY,1,50),"invitations")
    trigger("action","Paldea: east road from Mesagoza [QA]",(98,46),(99,46),0,(SOUTH_THREE,3,25),"invitations")
    trigger("action","Paldea: return from South Province Area Three [QA]",(3,25),(2,25),0,(CITY,98,46),"invitations")
    lines.append(("save",CITY,98,46))
    if provincial_only:
        return ("\n".join("\t".join(map(str,l)) for l in lines)+"\n").encode("ascii")
    trigger("action","Paldea: west road from Mesagoza [QA]",(1,50),(0,50),0,(SOUTH_TWO,64,30),"invitations")
    trigger("action","Paldea: road to Cortondo [QA]",(5,13),(4,13),0,(CORTONDO,67,26),"invitations")
    attendant="Paldea: Cortondo course attendant [QA]"
    trigger("action",attendant,(47,16),(47,15),0,(CORTONDO,47,16),"invitations")
    trigger("action","Paldea: Cortondo reception entrance [QA]",(40,25),(40,24),0,(CORTONDO,90,19),"invitations")
    trigger("action","Paldea: Cortondo registration [QA]",(92,10),(92,9),0,(CORTONDO,92,10),"invitations")
    trigger("action","Paldea: Cortondo reception exit [QA]",(90,19),(90,20),0,(CORTONDO,40,25),"invitations")
    trigger("action",attendant,(47,16),(47,15),0,(CORTONDO,47,14),"invitations")
    from mount_approved_cortondo_court import STAND,START,GOAL,push_witness
    floor,actors=scanned[CORTONDO]
    walkable={(x,y) for x,y in floor if 39<=x<=53 and 9<=y<=14}
    movement(STAND)
    o=START
    count=0
    for avatar,witnessed in push_witness(walkable):
        if witnessed!=o:
            expect=(o[0]+o[0]-position[0],o[1]+o[1]-position[1])
            if avatar!=o or witnessed!=expect:
                raise ValueError("Native push direction differs from the approved witness")
            trigger("action","Paldea: Cortondo movable olive [QA]",position,o,0,(CORTONDO,*position),"invitations")
            lines.append(("olive",*witnessed,int(witnessed==GOAL)))
            piece=actors.pop(o)
            # Keep a through-only basket out of the physical planner once the olive reaches it.
            if witnessed==GOAL:
                if actors[witnessed].attrs["@name"]!=b"Paldea: Cortondo goal basket [QA]":
                    raise ValueError("Expected the authored finish marker")
            elif witnessed in actors:
                raise ValueError("An event obstructs the approved olive path")
            piece.attrs["@x"],piece.attrs["@y"]=witnessed
            actors[witnessed]=piece
            count+=1
            o=witnessed
            if count==4:
                lines.append(("save",mid,*position))
                lines.append(("olive",*witnessed,0))
        movement(avatar)
    if count!=13 or o!=GOAL:
        raise ValueError("Unexpected olive witness")
    trigger("action",attendant,(47,14),(47,15),0,(CORTONDO,47,16),"invitations")
    trigger("action","Paldea: road back from Cortondo [QA]",(67,26),(68,26),0,(SOUTH_TWO,5,13),"invitations")
    trigger("action","Paldea: road to Cortondo [QA]",(5,13),(4,13),0,(CORTONDO,67,26),"invitations")
    trigger("action",attendant,(47,16),(47,15),0,(CORTONDO,47,14),"invitations")
    lines.append(("olive",*GOAL,1))
    lines.append(("save",mid,*position))
    lines.append(("olive",*GOAL,1))
    # Use a disposable, isolated training roster only for the gym-battle witness.
    # The original story party is reinstated before the next native save.
    trigger("action",attendant,(47,14),(47,15),0,(CORTONDO,47,16),"invitations")
    trigger("action","Paldea: Cortondo reception entrance [QA]",(40,25),(40,24),0,(CORTONDO,90,19),"invitations")
    escort="Paldea: Cortondo battle escort [QA]"
    katy="Paldea: Katy at the Cortondo battle court [QA]"
    trigger("action",escort,(94,10),(94,9),0,(CORTONDO,34,18),"invitations")
    trigger("action",katy,(36,18),(36,17),0,(CORTONDO,94,10),"invitations")
    lines.append(("save",mid,*position))
    trigger("action",escort,(94,10),(94,9),0,(CORTONDO,34,18),"invitations")
    trigger("action",katy,(36,18),(36,17),0,(CORTONDO,94,10),"invitations")
    if not sum(line[0]=="walk" for line in lines)>30: raise ValueError("Unexpectedly short campaign walk")
    return ("\n".join("\t".join(map(str,l)) for l in lines)+"\n").encode("ascii")
