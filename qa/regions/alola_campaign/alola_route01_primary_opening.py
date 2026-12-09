"""Compose the approved Alola opening maps from detached, checked inputs.

This module builds map bytes only. It does not load scripts into the engine,
register graphics/items, allocate map IDs, install data or read/write saves.
The existing neutral rescue cast is still for engine QA, not shipping.
"""
from alola_route01_primary import require
from alola_route01_primary_hala import wire_hala
from alola_route01_primary_hau import wire_hau
from alola_route01_primary_home import wire_home
from alola_route01_primary_iki import wire_iki
from alola_route01_primary_mahalo import wire_mahalo
from alola_route01_primary_nebby import wire_lillie
from alola_route01_primary_rescue import wire_rescue
from alola_route01_primary_starter import wire_starter


def compose_opening(home, route, sheet, registry, *, iki=None, mahalo=None,
                    lillie=False, native_rescue=False, hala_report=False):
    """Return one bundle; town/trail inputs include their authored dry floor.

    The Mahalo tuple includes the authored tread separately from dry floor.
    Keeping both preserves the narrower Lillie approach while validating all
    actor positions against the complete dry portion of the map.
    """
    require(mahalo is None or iki is not None, "Mahalo requires Iki")
    require(not lillie or mahalo is not None, "Lillie requires Mahalo")
    require(not native_rescue or lillie, "Rescue requires Lillie")
    require(not hala_report or native_rescue, "Hala report requires the rescue")

    bundle = wire_home(home, route)
    bundle[6010] = wire_hau(wire_starter(bundle[6010]), sheet)
    if iki is not None:
        town, town_floor = iki
        bundle.update(wire_iki(bundle[6010], town, sheet, town_floor, registry))
    if mahalo is not None:
        trail, trail_floor, tread = mahalo
        bundle.update(wire_mahalo(bundle[6000], trail, town_floor, trail_floor, registry))
        if hala_report:
            bundle[6000] = wire_hala(bundle[6000], town_floor)
        if lillie:
            bundle[6028] = wire_lillie(bundle[6028], tread, registry)
        if native_rescue:
            bundle[6028] = wire_rescue(bundle[6028], trail_floor, native=True)
    return bundle
