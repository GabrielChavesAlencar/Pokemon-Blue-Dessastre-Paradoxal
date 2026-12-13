"""Pinned USUM encounter references and native walking probes (no engine invocation)."""
import json
from alola_primary_v01_opening import dry, layout, need
from alola_primary_v01_meadow_path import R3_STAND, R3_EDGE, M_STAND, BURROW, LILLIE, C_STAND, C_EDGE, ROPE, NEBBY
from alola_route01_primary_starter import path
from server.ruby_marshal import loads

AREAS={"north":"route3_north", "meadow":"meadow", "seaward":"seaward"}
IDS={"north":6012,"meadow":6036,"seaward":6037}
EDITIONS=("ULTRA_SUN","ULTRA_MOON")
CELLS={"north":(18,5), "meadow":(28,12), "seaward":(3,8)}
STARTS={"north":R3_STAND,"meadow":M_STAND,"seaward":C_STAND}
BLOCKS={"north":{R3_EDGE,(0,13)},"meadow":{BURROW,LILLIE},
        "seaward":{C_EDGE,ROPE,NEBBY,(25,19),(26,19)}}

def validate(raw):
    data=json.loads(raw)
    need(data["edition"]==list(EDITIONS),"edition order changed in Melemele encounter reference")
    tables=data["tables"]
    need(set(tables)==set(AREAS.values())|{"route3_south","route3_shadows"},
         "Melemele encounter sectors were conflated")
    for name,table in tables.items():
        for edition in EDITIONS:
            rows=table["base"]+table.get(edition,[])
            levels=table["level"] if "level" in table else table["level_by_edition"][edition]
            need(len({(r[0],r[1]) for r in rows})==len(rows) and all(type(n) is int and n>0 for _,_,n in rows) and
                 sum(r[2] for r in rows)==100 and 9<=levels[0]<=levels[1]<=13,
                 f"invalid {name}, {edition} reference")
    north=tables["route3_north"]["base"]
    south=tables["route3_south"]["base"]
    need(["BAGON",0,1] in south and not any(r[0]=="BAGON" for r in north),
         "Bagon belongs only to the southern Route 3 table")
    return tables

def stage(raw,blobs,sheets):
    tables=validate(raw)
    rows=[]
    legs={}
    for area,key in AREAS.items():
        table=tables[key]
        mid=IDS[area]
        for edition in EDITIONS:
            levels=table["level"] if "level" in table else table["level_by_edition"][edition]
            for name,form,weight in table["base"]+table.get(edition,[]):
                rows.append(",".join(map(str,(area,edition,name,form,weight,*levels))))
        m=loads(blobs[mid])
        w,h,ls=layout(m)
        x,y=CELLS[area]
        i=y*w+x
        need(ls[0][i] in table["terrain"] and ls[1][i]==ls[2][i]==0,
             "encounter proof coordinate no longer has the approved terrain")
        floor=dry(m,sheets[mid])-BLOCKS[area]
        legs[area]=path(STARTS[area],(x,y),floor)
        legs[f"{area}-back"]=path((x,y),STARTS[area],floor)
    return "\n".join(rows)+"\n",legs
