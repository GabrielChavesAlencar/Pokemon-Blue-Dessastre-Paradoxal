"""Order the independently reviewed West and Tohjo bindings; never mount or run."""
from __future__ import annotations

from copy import deepcopy

from johto_authored_well import PROTECTED
from johto_route27_west import LEGACY_TOWN, ROUTE, TOHJO
from johto_tohjo_falls import FALLS, FOYER
from johto_whirl_island_guard import _event

WEST_METHOD = "BlueJohtoRoute27West.register"
TOHJO_METHOD = "BlueJohtoTohjoFalls.register"


def _point(value, length):
    return (isinstance(value, (list, tuple)) and len(value) == length
            and all(type(v) is int and v >= 0 for v in value))


def prepare(*, tohjo: dict, west: dict | None) -> dict:
    """Use the actual detached outputs. No rebuilding edges, events or maps.

    With verified provenance, the caller may later execute the ordered
    operations as one explicitly authorized setup. No default linkage exists.
    """
    sealed = {"status": "SEALED_PENDING_TOHJO_NATIVE_WEST", "ready": False, "files": {}, "maps": {}}
    if west is None or west.get("status") == "SEALED_PENDING_NATIVE_SHORE_REVIEW":
        return sealed
    if (west.get("status") != "NATIVE_WEST_SEAM_PROOF_ONLY_NOT_INSTALLED"
            or west.get("ready") is not False or west.get("maps") != {} or west.get("files") != {}
            or west.get("no_terrain_change_or_map_connection") is not True
            or west.get("global_johto_guardian_gate_untouched") is not True
            or tohjo.get("ready") is not False
            or tohjo.get("leaves_new_bark_route26_and_guardian_unchanged") is not True):
        raise ValueError("Requer exatamente os dois planos fora de instalação")
    origin, falls = west["pending_registration"], tohjo["pending_registration"]
    if origin.get("method") != WEST_METHOD or falls.get("method") != TOHJO_METHOD:
        raise ValueError("O registro da porta deve vir dos dois produtores anteriores")
    town, route = origin.get("town"), origin.get("route")
    widths, rows = origin.get("town_width"), origin.get("rows")
    if (any(type(mid) is not int or not 1 <= mid <= 999 for mid in (town, route))
            or town == route or route in PROTECTED or (town != LEGACY_TOWN and town in PROTECTED)
            or type(widths) is not int or widths < 2 or not isinstance(rows, list) or not rows
            or any(not _point(row, 2) or row[0] != row[1] for row in rows)
            or len({row[0] for row in rows}) != len(rows)):
        raise ValueError("Identidades/pares nativos da borda oeste não coincidem")
    for coast in (origin.get("west"), origin.get("east")):
        if (not isinstance(coast, list) or len(coast) != 2 or any(not _point(p, 2) for p in coast)
                or sum(abs(x - y) for x, y in zip(*coast)) != 1):
            raise ValueError("Margens devem preservar a subida e a descida nativas")
    links = falls.get("links")
    if (not isinstance(links, list) or len(links) != 2
            or any(not isinstance(row, (list, tuple)) or len(row) != 4 or type(row[1]) is not int
                   or row[1] <= 0 or not _point(row[2], 2) or not _point(row[3], 4)
                   for row in links)):
        raise ValueError("Guarde ambas as portas originais de Tohjo")
    identity = tohjo["logical_ids"]
    if (identity.get(ROUTE) != route or links[0][0] != route
            or list(links[0][1:2]) + [list(links[0][2])] != origin.get("tohjo")
            or links[0][3][0] != identity.get(FOYER) or links[1][0] != identity.get(FOYER)
            or links[1][3][0] != identity.get(FALLS)):
        raise ValueError("O observador oeste não corresponde à porta física específica de Tohjo")
    event = _event(tohjo["maps"][route], TOHJO + "GO0", links[0][1]).attrs
    if (list(links[0][2]) != [event["@x"], event["@y"]] or len(event["@pages"]) != 1):
        raise ValueError("A porta e a posição física anteriores precisam permanecer")
    page = event["@pages"][0].attrs
    ops = page["@list"]
    if (page.get("@trigger") != 1 or [op.attrs.get("@code") for op in ops] != [355, 0]
            or ops[0].attrs.get("@parameters") != [b"BlueJohtoTohjoFalls.enter(0)"]):
        raise ValueError("Use a página nativa da porta, sem atalho alternativo")
    params = (town, route, widths, rows, origin["west"], origin["east"], origin["tohjo"])
    return {"status": "SOURCE_ONLY_TOHJO_NATIVE_WEST_ORDER_NOT_INSTALLED", "ready": False,
            "maps": {}, "files": {}, "runtime": ("JohtoTohjoFalls.rb", "JohtoRoute27West.rb"),
            "ordered_registration": (
                {"method": WEST_METHOD, "args": deepcopy(params)},
                {"method": TOHJO_METHOD, "args": (deepcopy(links), True)},
            )}
