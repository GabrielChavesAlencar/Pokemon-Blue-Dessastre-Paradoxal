"""Native Proton proposed placement: original dry north B1F alcove."""
from copy import copy
from qa.unified_campaign import johto_native_overlay as o
from qa.unified_campaign import johto_route32_south_audit as geo
from qa.unified_campaign import johto_well_rocket as rocket
from qa.unified_campaign import johto_slowpoke_well_trial as well
from server.ruby_marshal import loads

REQUIRE=o.REQUIRE
POS,STANCE=(27,10),(27,11)
FIELD_ART="Graphics/Characters/NPC_HGSS_Proton.png"
FIELD_BLOB="e65c61fea858da344a27d6ddc50699a08d9b028a"
BATTLE_PLACEHOLDER="Graphics/Trainers/ROCKETBOSS.png"
BATTLE_BLOB="7d2b4e892a80285321753b884024d8fe53afaec9"
TARGET_BATTLE=f"Graphics/Trainers/{rocket.PROTON_TYPE}.png"
SOURCE_SCRIPT=("https://github.com/pret/pokeheartgold/blob/1bb969ba758933a0bc319bbf4017ea0a2ffda588/"
               "files/fielddata/script/scr_seq/scr_seq_0060_D26R0102.s")
SOURCE_BLOB="e602ecb6369ad3710a639962e460e763aa4c3a3d"
PROTON_HGSS_ID=486
PROTON_EVENT="BlueJohtoAzalea.rocket_executive"


def verify_art(game,git,rev):
    for rel,digest in ((FIELD_ART,FIELD_BLOB),(BATTLE_PLACEHOLDER,BATTLE_BLOB)):
        REQUIRE(git(game,"rev-parse",f"{rev}:{rel}")==digest and
                git(game,"hash-object","--no-filters",rel)==digest and
                o.read(game,rel,limit=64_000).startswith(b"\x89PNG\r\n\x1a\n"),
                "Arte de Proton ou retrato provisório da base não corresponde ao blob.")


def stage_proton(payload,ids,tools):
    _,_,_,floor=ids
    classes,page,_,ruby,marshal,_=tools
    p=f"Data/Map{floor:03d}.rxdata"
    m=loads(payload[p]); previous=dict(m.attrs)
    geom=copy(m); geom.attrs={**m.attrs,"@events":{}}
    grid=geo.Ground(geom,loads(payload[o.TILES]))
    obstacles=(*rocket.POS,POS)
    first,second=rocket.STANCES
    paths=[(well.B1F_APRON,STANCE),(STANCE,first),(first,STANCE),
           (STANCE,second),(second,STANCE),(STANCE,well.B1F_MOUTH)]
    expected=[26,24,24,15,15,27]
    REQUIRE(tuple(m.attrs["@events"])==(1,2,3) and
            tuple(geo.tile_stack(grid,q) for q in (POS,STANCE))==((385,),(393,)) and
            [geo.walk(grid,src,obstacles+(() if dest==well.B1F_MOUTH else (well.B1F_MOUTH,))).get(dest)
             for src,dest in paths]==expected,
            "A rota seca do Proton, seus três atores ou tiles norte divergiram.")
    actor=page(script=PROTON_EVENT,sprite="NPC_HGSS_Proton")
    m.attrs["@events"][4]=ruby("RPG::Event",id=4,name=b"JH_WELL_PROTON_QA",x=POS[0],y=POS[1],pages=[actor])
    blob=marshal(m,classes)
    REQUIRE(loads(blob)==m and all(m.attrs[k]==v for k,v in previous.items() if k!="@events"),
            "Evento de Proton alterou geometria original.")
    return {p:blob}
