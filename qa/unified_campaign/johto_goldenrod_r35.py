"""Walk the exact donor Goldenrod-to-R35 edge to the National Park gate exterior."""
import re
import subprocess
import sys

from qa.unified_campaign import johto_goldenrod_flower as flower
from server.ruby_marshal import text

gold=flower.gold
a=gold.a
REQUIRE=a.REQUIRE
CITY,R35,R36=(83,114,116)
SPEC=(gold.SPEC[1],
      (R35,"JOHTO_ROUTE_35","Route 35 Regional QA",(84,51),
       "f5efaba19c0e6b7177206563ef1d13d0af4c14fa2f3e3608e0eda3c41feef5e2",
       "3d90704a601900b8aa6e7b1ed2b4ffc0f0b20ac91922d32b5dd432308555bfd6"))
SOURCE_ROW=dict(from_id=R35,from_edge="South",from_offset=0,to_id=CITY,to_edge="North",to_offset=10)
EXCLUDED_R36_ROW=dict(from_id=R35,from_edge="North",from_offset=26,to_id=R36,to_edge="South",to_offset=0)
HOME,CITY_EDGE,ROUTE_EDGE,PARK_APRON=flower.STREET,(32,0),(22,50),(16,19)
LEGS=[23,43,43,23]
STEPS=sum(LEGS)+2
HARNESS="Data/blue-johto-goldenrod-r35.rb"
RUBY="qa/unified_campaign/JohtoGoldenrodR35Check.rb"
MODULE="JohtoGoldenrodR35Check"
STATUS="WINDOWS_REGIONAL_JOHTO_GOLDENROD_R35_NATIVE_TO_PARK_EXTERIOR_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=19
PRIOR={"flower_shop_sidewalk":{"run":46697161211,"attempt":2,"commit":"3a50b42eaefb7eb7570922f4a658cf65a1836c8a"}}
PHASES=("GOLDENROD_R35_NORTH_ROAD","GOLDENROD_R35_AUTHORED_EDGE","R35_PARK_GATE_EXTERIOR",
        "R35_EXACT_SEAM_RETURN","GOLDENROD_R35_FLOWER_STREET_RETURN")
ORIGINS={
    "src/data/map_headers.h":"052e216165f67f5dd0dc5b38f09603853d8c48d4",
    "files/fielddata/eventdata/zone_event/073_T25.json":"569361344abe8294e149456a5c98e53249ef642f",
    "files/fielddata/eventdata/zone_event/036_R35.json":"8a5657196b6137d9c0ed6532a8e74f35737feaea",
    "files/fielddata/eventdata/zone_event/098_R35R0101.json":"4532f536e15e98d909bb33ab89475da141c96be5",
    "files/fielddata/eventdata/zone_event/093_D22R0101.json":"d069bd80a7746dd06fdb2da7dee0fdf9ba1559cd",
}
SCOPE={"source_topology_references":{flower.gym.radio.center.ORIGIN+p:h for p,h in ORIGINS.items()},
       "route34_started_on_previously_verified_apron":False,
       "goldenrod_started_at_previously_verified_flower_sidewalk":True,
       "source_is_donor_direct_seam_not_hgss_goldenrod_gatehouse":True,
       "national_park_exterior_gate_apron_xy":list(PARK_APRON),
       "national_park_interiors_or_bug_contest_tested":False,"route35_trainers_or_encounters_tested":False,
       "excluded_other_donor_route36_connection":EXCLUDED_R36_ROW,
       "route36_or_sudowoodo_tested":False,"squirtbottle_seeded_or_used":False}


def audit(grids,rows):
    relevant=[r for r in rows if {r["from_id"],r["to_id"]}=={CITY,R35}]
    other=[r for r in rows if {r["from_id"],r["to_id"]}=={R36,R35}]
    REQUIRE(relevant==[SOURCE_ROW] and other==[EXCLUDED_R36_ROW],
            "Conexão Goldenrod/R35 ou conexão explicitamente excluída mudou.")
    city,route=grids[CITY],grids[R35]
    g=a.g
    REQUIRE((city.shape,route.shape)==(SPEC[0][3],SPEC[1][3]) and
            tuple(g.tile_stack(gr,p) for gr,p in (
                (city,HOME),(city,CITY_EDGE),(route,ROUTE_EDGE),(route,PARK_APRON),
                (route,(16,18)),(route,(16,16))))==
            ((1126,969),(96,),(96,),(116,),(1894,396),(1983,394)),
            "A rua, borda ou fachada do National Park mudou.")
    city_component=g.walk(city,HOME)
    seam_pairs=g.edge_pairs(grids,SOURCE_ROW)
    widths=[x[0] for x,y in seam_pairs if y in city_component and g.allows(route,x,1) and g.allows(city,y,8)]
    REQUIRE(widths==[20,21,22,23] and (ROUTE_EDGE,CITY_EDGE) in seam_pairs,
            "A borda pavimentada a 10 tiles não corresponde.")
    route_component=g.walk(route,ROUTE_EDGE)
    REQUIRE([city_component.get(CITY_EDGE),route_component.get(PARK_APRON),
             g.walk(route,PARK_APRON).get(ROUTE_EDGE),g.walk(city,CITY_EDGE).get(HOME)]==LEGS and
            [route_component.get(p) for p in ((42,0),(43,0))]==[82,83],
            "Trajeto do parque ou acesso potencial fora de escopo mudou.")
    return widths


def mount(game,stage,rows,serialize):
    return gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)


def additional_files(_game):
    return {}


def regional_pbs(ids):
    c,r=ids
    # Only the exact donor pair. Never attach the R35→R36 shortcut here.
    return {a.LOCAL_PBS_CONNECTIONS:f"{r},South,0,{c},North,10\n".encode("ascii"),
            a.LOCAL_PBS_METADATA:"".join(f"[{slot:03d}]\nName = {spec[2]}\nOutdoor = true\n"
              for slot,spec in zip(ids,SPEC,strict=True)).encode("ascii")}


def preserve_tables(old,new,om,nm,ids):
    c,r=ids
    REQUIRE(isinstance(old,list) and isinstance(new,list) and len(new)==len(old)+1 and new[:-1]==old and
            all(isinstance(row,list) and len(row)==6 and not ({row[0],row[3]} & set(ids)) for row in old) and
            isinstance(new[-1],list) and len(new[-1])==6 and
            [new[-1][0],text(new[-1][1]),new[-1][2],new[-1][3],text(new[-1][4]),new[-1][5]]
              ==[r,"S",0,c,"N",10],"Vazou outra conexão ou não se preservou o deslocamento 10.")
    REQUIRE(isinstance(om,dict) and isinstance(nm,dict) and set(nm)-set(om)==set(ids) and
            all(nm.get(k)==v for k,v in om.items()) and
            all(text(nm[n].attrs["@real_name"])==spec[2] and nm[n].attrs["@outdoor_map"] is True
                for n,spec in zip(ids,SPEC,strict=True)),"Metadados antigos ou nomes das áreas divergiram.")


def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token regional inválido.")
    return ("JOHTO_GOLDENROD_R35_CONFIG_V1\n"+token+"\n"+",".join(map(str,ids))+"\n").encode("ascii")


def proof(raw,token,ids):
    REQUIRE(len(raw)<1000 and raw.endswith(b"\n"),"Recibo da R35 inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==9 and lines[:2]==["JOHTO_GOLDENROD_R35_RESULT_V1",token] and
            all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in lines[2:]),
            "Wire da R35 inválido.")
    c,r=ids
    exp=[[c,*HOME],LEGS,[c,*CITY_EDGE,8,r,*ROUTE_EDGE],[r,*PARK_APRON],
         [r,*ROUTE_EDGE,2,c,*CITY_EDGE],[c,*HOME],[STEPS,STEPS,0,0]]
    REQUIRE([list(map(int,row.split(","))) for row in lines[2:]]==exp,
            "O motor não comprovou a costura original, pátio externo ou retorno.")
    return {"native_walk_legs":LEGS,"native_step_callbacks":STEPS,"native_map_factory_border_crossings":2,
            "national_park_gate_apron_reached_on_route35":True,"national_park_entered":False,
            "route36_direct_shortcut_compiled":False,"new_event_warps":0,
            "synthetic_story_flags":0,"synthetic_autosaves":0}


if __name__=="__main__":
    try:
        gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto regional R35 não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
