"""K02 source-only graph test of actual early Kalos generated directed doors."""
from collections import deque
from itertools import product
import ast
import inspect
import json

from kalos_opening_bundle import ARRIVAL_DIRECTION, build, event_page, opening_layouts
from kalos_opening_story_events import route2_gate
import kalos_camphrier as camphrier
import kalos_post_viola as post_viola
import kalos_route_seven as bridge

START = "QUARTO"
SERVICES = {"CRECHE_R07", "CAMPOS_BERRIES"}
FRONTIER = "R07_OESTE"
DESTINATIONS = {
    "letter": "R02", "bug_badge": "R04", "sycamore": "R05",
    "shabboneau": "R06", "snorlax": FRONTIER,
}
RULES = {
    ("AQUACORDE", "R02"): ("letter", route2_gate, b"BlueKalosOpening.route2_open?"),
    ("SANTALUNE", "R04"): ("bug_badge", post_viola.gate_r04, b"BlueKalosPostViola.r04_open?"),
    ("LUMIOSE_SUL", "R05"): ("sycamore", lambda p: camphrier.apply_gate(p, "r05"), b"BlueKalosCamphrier.r05_open?"),
    ("R07_LESTE", "R06"): ("shabboneau", lambda p: camphrier.apply_gate(p, "r06"), b"BlueKalosCamphrier.r06_open?"),
    bridge.BRIDGE: ("snorlax", bridge.apply_gate, b"BlueKalosRouteSeven.bridge_open?"),
}
CANONICAL_SCOPE = set("""
QUARTO TERREO VANIVILLE R01 AQUACORDE R02 FLORESTA R03 SANTALUNE CENTRO GINASIO
R04 LUMIOSE_SUL LAB_SYCAMORE R05 CAMPHRIER SHABBONEAU R07_LESTE R06 PARFUM_JARDIM
R07_OESTE CRECHE_R07 CAMPOS_BERRIES
""".split())


def need(ok, why):
    if not ok:
        raise ValueError(why)


def assert_compiler_wiring():
    tree = ast.parse(inspect.getsource(build))
    required = {
        "story and source == 'AQUACORDE' and (target_area == 'R02')": "route2_gate(page)",
        "post_viola and source == 'SANTALUNE' and (target_area == 'R04')": "post.gate_r04(page)",
        "route_seven and (source, target_area) == bridge.BRIDGE": "bridge.apply_gate(page)",
    }
    def normalized(text):
        return ast.dump(ast.parse(text, mode="eval").body, include_attributes=False)
    for condition, call in required.items():
        want = normalized(condition)
        need(any(isinstance(node, ast.If) and ast.dump(node.test, include_attributes=False) == want
                 and any(isinstance(line, ast.Expr) and ast.dump(line.value, include_attributes=False) == normalized(call)
                         for line in node.body) for node in ast.walk(tree)),
             "Production builder no longer wires directed gate " + call)
    west_lookup = "condition = west.GATES.get((source, target_area))"
    west_apply = "west.apply_gate(page, condition[0])"
    grouped = [n for n in ast.walk(tree) if isinstance(n, ast.If) and ast.unparse(n.test) == "camphrier"]
    need(any(any(ast.unparse(line) == west_lookup for line in n.body)
             and any(isinstance(c, ast.If) and ast.unparse(c.test) == "condition" and
                     any(ast.unparse(line) == west_apply for line in c.body) for c in n.body) for n in grouped),
         "Production builder no longer wires exact Camphrier gate table")
    need({k: row[0] for k, row in camphrier.GATES.items()} ==
         {("LUMIOSE_SUL", "R05"): "r05", ("R07_LESTE", "R06"): "r06"},
         "Camphrier gate table differs")


def source_doors(layouts):
    need(set(layouts) == CANONICAL_SCOPE, "Early corridor scope drift or an unapproved interior")
    # Anonymous test slots are not imported, registered, or published.
    test_ids = {area: i for i, area in enumerate(sorted(layouts), start=31)}
    parsed = {}
    for source, spec in layouts.items():
        for target in spec["links"]:
            need(target in test_ids and source in layouts[target]["links"],
                 f"Missing reciprocal authoring portal {source}->{target}")
            other = layouts[target]["links"][source]
            arrival = other["standing"]
            direction = ARRIVAL_DIRECTION[tuple(b-a for a, b in zip(other["trigger"], arrival))]
            page = event_page(warp=(test_ids[target], *arrival), touch=True)
            page.attrs["@list"][0].attrs["@parameters"][4] = direction
            rule = RULES.get((source, target))
            if rule:
                rule[1](page)
            ops = [o.attrs for o in page.attrs["@list"]]
            transfers = [o for o in ops if o["@code"] == 201]
            need(len(transfers) == 1 and transfers[0]["@parameters"] ==
                 [0, test_ids[target], *arrival, direction, 0],
                 f"Wrong transfer record at {source}->{target}")
            if rule:
                need([o["@code"] for o in ops] == [111, 201, 0, 411, 355, 0, 412, 0] and
                     ops[0]["@parameters"] == [12, rule[2]] and
                     [o["@indent"] for o in ops] == [0,1,1,0,1,1,0,0],
                     f"Invalid or bypassable guarded page {source}->{target}")
            else:
                need([o["@code"] for o in ops] == [201, 0] and transfers[0]["@indent"] == 0,
                     f"Unexpected return guard {source}->{target}")
            parsed[source, target] = rule[0] if rule else None
    need(set(RULES) <= set(parsed), "Missing authored edge")
    return parsed


def reachable(start, edges, flags, exclude=()):
    route = {start}
    waiting = deque([start])
    exclude = set(exclude)
    while waiting:
        origin = waiting.popleft()
        for (a, b), required in edges.items():
            if a == origin and b not in exclude and b not in route and (required is None or required in flags):
                route.add(b)
                waiting.append(b)
    return route


def audit(edges):
    all_flags = set(DESTINATIONS)
    need(reachable(START, edges, all_flags) == CANONICAL_SCOPE,
         "An authored place is inaccessible in fully unlocked source graph")
    service_edges = {(s, FRONTIER) for s in SERVICES} | {(FRONTIER, s) for s in SERVICES}
    need({edge for edge in edges if set(edge).intersection(SERVICES)} == service_edges,
         "Optional service bypasses the bridge or loses its own return")
    positive_returns = 0
    checks = 0
    for bits in product((False, True), repeat=len(all_flags)):
        granted = {k for k, b in zip(sorted(all_flags), bits) if b}
        visited = reachable(START, edges, granted)
        for flag, destination in DESTINATIONS.items():
            need(flag in granted or destination not in visited, f"Gate bypass from start: {flag}")
            checks += 1
        for area in visited:
            need(START in reachable(area, edges, granted), f"No guaranteed return from {area}")
            positive_returns += 1
        for service in SERVICES:
            need((service in visited) == (FRONTIER in visited), "Optional service bypasses the R07 bridge")
    without_services = reachable(START, edges, all_flags, exclude=SERVICES)
    need(without_services == CANONICAL_SCOPE - SERVICES, "Main path requires an optional service")
    return {"scope": "authored_early_directed_graph_not_gameplay",
            "maps": len(CANONICAL_SCOPE), "transfer_records": len(edges),
            "directional_gates": len(RULES), "gate_state_combinations": 2**len(all_flags),
            "forward_deny_checks": checks, "return_checks": positive_returns,
            "optional_service_dead_ends": len(SERVICES)}


def run():
    assert_compiler_wiring()
    layouts = opening_layouts(river_services=True)
    return audit(source_doors(layouts))


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True))
    print("KALOS_K02_EARLY_GATE_AND_RETURN_GRAPH_OK")
