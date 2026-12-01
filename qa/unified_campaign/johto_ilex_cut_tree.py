"""One native CutTree event on a proven bottleneck; no terrain or global edits."""
from copy import deepcopy
from qa.unified_campaign import johto_native_overlay as o
from qa.unified_campaign import johto_route32_south_audit as g
from qa.unified_campaign import johto_ilex_cut as i
from qa.unified_campaign import johto_ilex_route34 as route34
from server.ruby_marshal import loads

REQUIRE=o.REQUIRE
TREE=(27,56)
STANCE=(27,57)
BEYOND=(27,55)
EVENT_ID=6
SPRITE="Object_Cut"
ASSET=f"Graphics/Characters/{SPRITE}.png"
ASSET_BLOB="d2ecd0aca07c38a66393ea5c86fe8dc3e4b64d57"
NAME="JH_ILEX_QA_CutTree"
HANDLER="JohtoIlexCutTreeCheck.request"


def verify_tree_art(game,git,revision):
    REQUIRE(git(game,"rev-parse",f"{revision}:{ASSET}")==ASSET_BLOB and
            git(game,"hash-object","--no-filters",ASSET)==ASSET_BLOB and
            o.read(game,ASSET,limit=64_000).startswith(b"\x89PNG\r\n\x1a\n"),
            "Arte de árvore nativa fora da revisão.")


def mount(payload,ids,tools):
    classes,page,_,ruby,marshal,_=tools
    forest=ids[2]
    rel=f"Data/Map{forest:03d}.rxdata"
    m=loads(payload[rel]); old=dict(m.attrs)
    events=m.attrs["@events"]
    REQUIRE(tuple(events)==(1,2,3,4,5) and o.sha(old["@data"].data)==i.SHA_TERRAIN[1],
            "Ilex divergente antes de inserir árvore; portas e atores devem ser V9.")
    actors={(e.attrs["@x"],e.attrs["@y"]) for e in events.values()}
    REQUIRE(not {STANCE,TREE,BEYOND}&actors,"Árvore conflita com ator/soleira anterior.")
    test=deepcopy(m);test.attrs["@events"]={}
    grid=g.Ground(test,loads(payload[o.TILES]))
    blocked=actors-{route34.F_DOOR}
    before=g.walk(grid,i.WOOD_STANCE,blocked|{TREE})
    after=g.walk(grid,i.WOOD_STANCE,blocked)
    REQUIRE(tuple(g.tile_stack(grid,p) for p in (STANCE,TREE,BEYOND))==
            ((669,398),(677,394),(669,398)) and before.get(STANCE)==27 and
            before.get(i.FAR0_STANCE)==24 and i.FAR1_STANCE in before and
            route34.F_DOOR not in before and BEYOND not in before and
            after.get(BEYOND)==29 and after.get(route34.F_DOOR)==190 and
            g.walk(grid,STANCE,actors).get(BEYOND)==2 and
            g.walk(grid,BEYOND,actors).get(STANCE)==2,
            "O candidato não é um gargalo real com continuidade após Cut.")
    event=page(script=HANDLER,sprite=SPRITE,touch=False)
    REQUIRE(event.attrs["@trigger"]==0 and event.attrs["@through"] is False,
            "Árvore QA não é evento sólido acionado por botão.")
    events[EVENT_ID]=ruby("RPG::Event",id=EVENT_ID,name=NAME.encode(),
                         x=TREE[0],y=TREE[1],pages=[event])
    raw=marshal(m,classes)
    REQUIRE(loads(raw)==m and all(m.attrs[k]==v for k,v in old.items() if k!="@events"),
            "Árvore não preservou terreno/atributos existentes de Ilex.")
    return {rel:raw}
