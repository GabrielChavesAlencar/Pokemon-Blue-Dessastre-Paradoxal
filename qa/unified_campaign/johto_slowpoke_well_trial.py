"""Slowpoke Well terrain-only QA: official topology, proposed donor thresholds."""
from qa.unified_campaign import johto_native_overlay as o
from qa.unified_campaign import johto_route32_south_audit as g
from server.ruby_marshal import loads

TOWN,CHAMBER,B1F,B2F=82,90,91,92
WELL_SOURCES=(CHAMBER,B1F)
ZONE_URL=("https://github.com/pret/pokeheartgold/blob/1bb969ba758933a0bc319bbf4017ea0a2ffda588/"
          "files/fielddata/eventdata/zone_event/")
ZONE_BLOBS={
    "071_T23.json":"1edeaa19bc31b8565512211b654f846ae6b6eef3",
    "111_D26R0101.json":"12e4bbcf05fb73a4c69128593c162034ce064af1",
    "170_D26R0102.json":"13418f42bebc57d323b8c7523eaad0fac9ef375a",
}
GROUND_SHA=(
    "aec01f11ef5342d932acd071b6625a051f5b8ad55efe1e66734aac15b99f264f",
    "ccaddcd229fd326daf5cdaf41740d08a82d67e2e3827c22f6d43576b1bceddd8",
    "0ec81fe192388a2d971670a4f359f9e8077396d3eb61199491b31402860435c4",
)
SOURCE_WELL_ARCHIVE_MAP_SHA={
    CHAMBER:"92f2a9534b075b010748d1aacac6320c62015a6930b8038a1703e968d9ee4416",
    B1F:"2b2d5d0724c5128344c11d8f77a1a256acd3f79e0de07d519a3e01ff466f4d0c",
}
B1F_WAYPOINT=(33,28)
BASEMENT_LADDER=(19,24)
EDGE_A=(57,27)
WELL_TRIGGER,WELL_APRON=(49,20),(49,21)
LADDER_UP,LADDER_APRON=(23,13),(23,14)
CAVE_MOUTH,CAVE_APRON=(15,16),(15,17)
B1F_MOUTH,B1F_APRON=(34,31),(34,30)
CIRCUIT_STEPS=[16,15,14,3,4,14,1,14,3,4,14,14,16]
TOTAL_NATIVE_STEPS=sum(CIRCUIT_STEPS)+2
REQUIRE=o.REQUIRE


def exact_edges(author_rows):
    REQUIRE(not any({CHAMBER,B1F,B2F} & {r["from_id"],r["to_id"]} for r in author_rows),
            "A fonte passou a ter conexões do Poço; reauditar antes da proposta.")


def door_plan(ids):
    a,c,b=ids[1:]
    return [(a,1,WELL_TRIGGER,c,LADDER_APRON,2),(c,1,CAVE_MOUTH,b,B1F_APRON,8),
            (b,1,B1F_MOUTH,c,CAVE_APRON,2),(c,2,LADDER_UP,a,WELL_APRON,2)]


def checked_geometry(town,chamber,floor):
    REQUIRE([w.shape for w in (town,chamber,floor)]==[(58,54),(40,40),(58,48)],
            "Dimensões das três áreas do Poço mudaram.")
    points=[
        (town,WELL_TRIGGER,(2625,398)),(town,WELL_APRON,(396,)),
        (chamber,LADDER_UP,(1078,449,384)),(chamber,LADDER_APRON,(1086,392)),
        (chamber,CAVE_MOUTH,(582,392)),(chamber,CAVE_APRON,(590,384)),
        (floor,B1F_MOUTH,(697,392)),(floor,B1F_APRON,(384,)),
        (floor,BASEMENT_LADDER,(1052,385)),
    ]
    REQUIRE(all(g.tile_stack(w,p)==want for w,p,want in points),
            "Escadas ou bocas doadoras não correspondem às assinaturas revisadas.")
    traversals=[
        (town,EDGE_A,WELL_TRIGGER,()), (chamber,LADDER_APRON,CAVE_MOUTH,(LADDER_UP,)),
        (floor,B1F_APRON,B1F_WAYPOINT,(B1F_MOUTH,)),(floor,B1F_WAYPOINT,B1F_MOUTH,()),
        (chamber,CAVE_APRON,LADDER_UP,(CAVE_MOUTH,)),(town,WELL_APRON,WELL_TRIGGER,()),
        (town,WELL_APRON,EDGE_A,(WELL_TRIGGER,)),
    ]
    REQUIRE([g.walk(w,frm,blocked).get(to) for w,frm,to,blocked in traversals]==[15,14,3,4,14,1,14] and
            BASEMENT_LADDER not in g.walk(floor,B1F_APRON,overestimate_ledge_jumps=True),
            "Percurso seco ou separação da escada para B2F difere do mapa auditado.")


def mount(payload,ids,tools,author):
    exact_edges(author)
    REQUIRE(len(ids)==4 and len(set(ids))==4 and all(type(n) is int and 800<=n<1000 for n in ids),
            "Proposta do Poço exige quatro slots efêmeros distintos.")
    classes,page,_,ruby,marshal,_=tools
    def rel(n): return f"Data/Map{n:03}.rxdata"
    maps={n:loads(payload[rel(n)]) for n in ids[1:]}
    prior={n:dict(w.attrs) for n,w in maps.items()}
    REQUIRE(all(p["@events"]=={} for p in prior.values()) and
            tuple(o.sha(p["@data"].data) for p in prior.values())==GROUND_SHA,
            "A geometria intocada do Poço divergiu da revisão auditada.")
    tiles=loads(payload[o.TILES])
    checked_geometry(*(g.Ground(w,tiles) for w in maps.values()))
    plan=door_plan(ids)
    entrances={(n,p) for n,_,p,_,_,_ in plan}
    REQUIRE(len(entrances)==4 and not any((m,q) in entrances for _,_,_,m,q,_ in plan),
            "Chegada excepcionalmente encadeada com outra porta.")
    for label,(n,e,pt,dst,arrival,face) in zip(
        ("DESCENT","B1F_IN","B1F_OUT","ASCENT"),plan,strict=True
    ):
        ev=page(warp=(dst,*arrival),touch=True)
        ev.attrs["@list"][0].attrs["@parameters"][4]=face
        REQUIRE([c.attrs["@code"] for c in ev.attrs["@list"]]==[201,0] and
                ev.attrs["@list"][0].attrs["@parameters"]==[0,dst,*arrival,face,0] and
                ev.attrs["@trigger"]==1 and e not in maps[n].attrs["@events"],
                "A proposta deve ser somente Player Touch e transferência nativa."
                )
        maps[n].attrs["@events"][e]=ruby("RPG::Event",id=e,name=("JH_WELL_GEOMETRY_QA_"+label).encode("ascii"),
                                        x=pt[0],y=pt[1],pages=[ev])
    patch={}
    for n,w in maps.items():
        REQUIRE(all(w.attrs[k]==v for k,v in prior[n].items() if k!="@events") and
                len(w.attrs["@events"])==sum(1 for p in plan if p[0]==n),
                "Proposta alterou mais que os quatro eventos geométricos.")
        blob=marshal(w,classes)
        REQUIRE(loads(blob)==w,"O mapa efêmero perdeu atributos durante a serialização.")
        patch[rel(n)]=blob
    return patch
