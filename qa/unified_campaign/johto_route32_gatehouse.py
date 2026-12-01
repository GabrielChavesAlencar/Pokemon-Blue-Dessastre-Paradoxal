"""QA-only candidate for the genuine R32 gatehouse; no IDs or release writes."""
import re

from qa.unified_campaign import johto_native_overlay as overlay
from qa.unified_campaign import johto_route32_gate as gate
from qa.unified_campaign import johto_route32_south_audit as audit
from qa.unified_campaign.johto_violet_corridor import Ground
from server.ruby_marshal import loads, text

HARNESS = "Data/blue-johto-route32-gatehouse.rb"
RECEIPT = "blue-johto-route32-gatehouse-windows-receipt.json"
WAYPOINT = (24,23)
REQUIRE = overlay.REQUIRE


def mount(payload, scenario, tools):
    """Return only two replacement entries to the already disposable V12 payload."""
    classes, page, _, ruby, marshal, _ = tools
    spawn = scenario["route32"]["gate"]["destination"]
    REQUIRE(scenario["runtime_ids_only"] is True and 800 <= spawn < 1000 and
            spawn == scenario["map_ids"][gate.ROUTE] and
            scenario["route32"]["gate"]["arrival"] == list(gate.ARRIVAL) and
            scenario["route32"]["return"]["threshold"] == list(gate.RETURN_TRIGGER),
            "R32 não corresponde ao overlay V12 efêmero.")
    route_file = f"Data/Map{spawn:03d}.rxdata"
    route = loads(payload[route_file])
    oldmap = loads(payload[route_file])
    native_system = loads(payload[overlay.SYSTEM])
    base_system = dict(native_system.attrs)
    tiles = loads(payload[overlay.TILES])
    events = route.attrs["@events"]
    REQUIRE(len(events)==1 and
            text(next(iter(events.values())).attrs["@name"])=="JH_ROUTE32_VIOLET",
            "R32 já ganhou eventos; reauditar sem sobrepor o retorno.")
    route.attrs["@events"] = {}
    ground = Ground(route, tiles)
    newground = audit.single_fence_opening(ground)
    original = route.attrs["@data"].data
    edited_cell = audit.FENCE[0] + audit.FENCE[1]*ground.width + ground.width*ground.height
    off = 20 + edited_cell*2
    REQUIRE(original[off:off+2]==(1009).to_bytes(2,"little") and
            all(v==w or (i==edited_cell and v==1009 and w==0)
                for i,(v,w) in enumerate(zip(ground.cells,newground.cells,strict=True))),
            "A correção de cerca excedeu a única célula esperada.")
    route.attrs["@data"].data = original[:off] + b"\0\0" + original[off+2:]
    route.attrs["@events"] = events
    door_points = (audit.WEST_DOOR,audit.EAST_DOOR)
    blocked = (gate.RETURN_TRIGGER,*door_points)
    laps=((gate.ARRIVAL,audit.WEST_DOOR),
          (audit.EAST_LANDING,WAYPOINT),
          (WAYPOINT,audit.EAST_DOOR),
          (audit.WEST_LANDING,gate.ARRIVAL))
    lengths=[audit.walk(newground,a,tuple(p for p in blocked if p!=b)).get(b) for a,b in laps]
    REQUIRE(lengths==[6,40,42,5] and WAYPOINT not in audit.walk(ground,gate.ARRIVAL,blocked),
            "Pisos do circuito a pé não correspondem à proposta.")
    for name, origin, dst, facing in (
        ("JH_R32_GATEHOUSE_WEST",audit.WEST_DOOR,audit.EAST_LANDING,6),
        ("JH_R32_GATEHOUSE_EAST",audit.EAST_DOOR,audit.WEST_LANDING,4),
    ):
        n=max(events)+1
        p=page(warp=(spawn,*dst),touch=True)
        p.attrs["@list"][0].attrs["@parameters"][4]=facing
        events[n]=ruby("RPG::Event",id=n,name=name.encode("ascii"),
                       x=origin[0],y=origin[1],pages=[p])
    system_new={**base_system,**dict(zip(("@start_map_id","@start_x","@start_y"),[spawn,*gate.ARRIVAL]))}
    native_system.attrs.update(system_new)
    saved_map=marshal(route,classes)
    saved_sys=marshal(native_system,overlay.NATIVE_SYSTEM_CLASSES)
    REQUIRE(loads(saved_map)==route and loads(saved_sys).attrs==system_new and
            all(oldmap.attrs[k]==route.attrs[k] for k in oldmap.attrs if k not in ("@data","@events")) and
            all(events[k]==v for k,v in oldmap.attrs["@events"].items()) and
            len(events)==len(oldmap.attrs["@events"])+2,
            "Falha ao preservar mapa, eventos ou System efêmero.")
    return ({route_file:saved_map,overlay.SYSTEM:saved_sys},
            {"map":spawn,"spawn":[spawn,*gate.ARRIVAL],"waypoint":[spawn,*WAYPOINT],
             "new_doors":[max(events)-1,max(events)],"steps":lengths,
             "original_events_preserved":len(oldmap.attrs["@events"]),
             "map_payload_sha256":overlay.sha(saved_map),
             "base_qa_map_sha256":overlay.sha(payload[route_file])})


def config(token, trial):
    REQUIRE(re.fullmatch(r"[a-f0-9]{24}", token), "Token QA inválido.")
    return ("\n".join(["JOHTO_R32_GATEHOUSE_CONFIG_V1",token,
            ",".join(map(str,[trial["map"],*trial["new_doors"]]))])+"\n").encode("ascii")


def proof(raw, token, t):
    REQUIRE(type(raw) is bytes and len(raw)<400 and raw.endswith(b"\n"),
            "Recibo do posto R32 inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==7 and lines[:2]==["JOHTO_R32_GATEHOUSE_RESULT_V1",token] and
            all(re.fullmatch(r"[0-9]+(?:,[0-9]+)*",s) for s in lines[2:]),
            "Formato de recibo R32 inválido.")
    boot, east, waypoint, west, finish=[list(map(int,ln.split(","))) for ln in lines[2:]]
    mid=t["map"]
    REQUIRE(boot==t["spawn"] and east==[mid,*audit.EAST_LANDING,6,t["steps"][0]] and
            waypoint==[*t["waypoint"],t["steps"][1]] and
            west==[mid,*audit.WEST_LANDING,4,t["steps"][2]] and
            finish==[*t["spawn"],t["steps"][3],sum(t["steps"])],
            "Game.exe não comprovou as duas portas, caminho ou volta de R32.")
    return {"western_door_arrival":east[1:3],"main_trail_waypoint":waypoint[1:3],
            "eastern_door_arrival":west[1:3],"returns_to_original_arrival":True,
            "physical_leg_steps":t["steps"],"total_native_step_callbacks":finish[-1]}
