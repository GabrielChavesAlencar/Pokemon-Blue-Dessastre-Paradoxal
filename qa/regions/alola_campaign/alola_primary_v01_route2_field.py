"""Preflight the Route 2 field capture walk without changing the approved map."""
from alola_primary_v01_opening import dry, layout, masks, need
from alola_route01_primary_starter import path
from server.ruby_marshal import loads

ENTRY=(13,34)
EDGE=(14,24)
CAPTURE=((15,24),(16,24))

def capture_approach(raw,outside):
    route=loads(raw)
    w,h,layers=layout(route)
    need((w,h)==(40,36) and set(route.attrs["@events"])=={1},"unexpected Route2 field scope")
    grass=set()
    for y in range(h):
        for x in range(w):
            tags=(masks(outside,"@terrain_tags",a[y*w+x]) for a in reversed(layers) if a[y*w+x])
            tag=next((t for t in tags if t not in (0,13,15)),0)
            if tag in (2,10,11,14):
                grass.add((x,y))
    floor=dry(route,outside)
    need(len(grass)==26 and set(CAPTURE)<=grass&floor and {ENTRY,EDGE}<=floor-grass,
         "certified Route2 field anchors changed")
    safe=path(ENTRY,EDGE,floor-grass)
    need(0<len(safe)<=38,"unproven dry capture approach")
    return safe
