"""Derive School story native movement only from the composed map and occupied event cells."""
from alola_primary_v01_opening import dry, need
from alola_primary_v01_school_actors import YARD, INSIDE, PICKUPS
from alola_primary_v01_school_interior import FRONT_STAND, SIDE_STAND, FRONT_IN, SIDE_IN, UP_STAND, DOWN_STAND
from alola_route01_primary_starter import path
from server.ruby_marshal import loads

# The native probe uses this progression, but order between early students remains player choice.
def proven_story_legs(yard_bytes, room_bytes, outside, inside):
    yd=loads(yard_bytes)
    bd=loads(room_bytes)
    def floor(m, sheet):
        occupied={(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}
        return dry(m,sheet)-occupied
    y,b=floor(yd,outside),floor(bd,inside)
    first={key:rec[2] for key,rec in YARD.items()}
    school={key:rec[2] for key,rec in INSIDE.items()}
    p={key:rec[2] for key,rec in PICKUPS.items()}
    cases={
        "side-welcome":(6030,SIDE_STAND,first[4],y),
        "welcome-joseph-early":(6030,first[4],first[7],y),
        "joseph-hiromi":(6030,first[7],first[5],y),
        "hiromi-joey":(6030,first[5],first[6],y),
        "joey-side":(6030,first[6],SIDE_STAND,y),
        "side-joseph":(6030,SIDE_STAND,first[7],y),
        "joseph-front":(6030,first[7],FRONT_STAND,y),
        "side-mia":(6095,SIDE_IN,school[5],b),
        "mia-stair":(6095,school[5],UP_STAND,b),
        "stair-side":(6095,UP_STAND,SIDE_IN,b),
        "front-stair":(6095,FRONT_IN,UP_STAND,b),
        "upstairs-emily":(6095,DOWN_STAND,school[6],b),
        "emily-stair":(6095,school[6],DOWN_STAND,b),
        "stair-front":(6095,UP_STAND,FRONT_IN,b),
        "pickups":(6030,FRONT_STAND,p[104],y),
        "pickup-route":(6030,p[104],(26,27),y),
    }
    out={tag:(mid,path(a,z,f)) for tag,(mid,a,z,f) in cases.items()}
    need(all(0<len(leg)<110 for _,leg in out.values()),"unexpectedly long or missing School proof leg")
    return out
