"""A13af review-only Station 4 door boundary, no serialization to the game."""
from dataclasses import dataclass
from enum import Enum

import paldea_a13ad_station_four_interior as room
import paldea_a13ae_station_four_console_contract as console

cabo=room.cabo
EXTERIOR_SHA=room.EXTERIOR_SHA
INTERIOR_SHA="fdf6f15dea8edbb17fb50811eb1f48b27e2bb067e1edd0d127882e4997319c12"


class Side(Enum):
    OUTSIDE="station_four_exterior"
    INSIDE="station_four_interior"


class Heading(Enum):
    NORTH=(0,-1)
    SOUTH=(0,1)
    EAST=(1,0)
    WEST=(-1,0)


@dataclass(frozen=True)
class Step:
    side: Side
    start: tuple[int,int]
    heading: Heading
    contact: tuple[int,int]


@dataclass(frozen=True)
class Landing:
    """Potential landing in an abstract test only, not an RPG Maker transition."""
    side: Side
    stand: tuple[int,int]
    heading: Heading


@dataclass(frozen=True)
class SourceEvidence:
    opening: object
    edition: console.Edition
    departure: tuple
    arrival: tuple
    first_three_station_observations: tuple


@dataclass(frozen=True)
class Face:
    side: Side
    toward_face: Heading
    sealed: tuple[tuple[int,int],...]
    safe: tuple[tuple[int,int],...]


def point(q):
    return type(q) is tuple and len(q)==2 and all(type(v) is int for v in q)


def vector(q,delta):
    return q[0]+delta[0],q[1]+delta[1]


def read_face(blob,proof,*,side,sha,slot,palette,shutter,row,heading):
    cabo.need(cabo.sha(blob)==proof["geometry_sha256"]==sha and row==next(iter(shutter))[1],
              "wrong exterior or interior preimage")
    m=cabo.loads(blob).attrs
    w,h=m["@width"],m["@height"]
    n=w*h
    t=cabo.table(m["@data"],3,w,h,3)
    p={int(k):v for k,v in palette["passage"].items()}
    z={int(k):v for k,v in palette["priority"].items()}
    cabo.need(m["@tileset_id"]==slot
              and not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs")),
              "active or mismatched Station 4 preimage")
    toward=heading.value

    def cell(q):
        x,y=q
        cabo.need(0<=x<w and 0<=y<h,"unbounded door coordinate")
        i=x+w*y
        return t[i],t[i+n],t[i+2*n]

    seals=tuple(sorted(shutter))
    cabo.need(len(seals)==4 and seals==tuple((seals[0][0]+i,row) for i in range(4)),
              "non-contiguous four-tile shutter")
    pads=tuple(vector(q,(-toward[0],-toward[1])) for q in seals)
    for wall,pad in zip(seals,pads):
        cabo.need(any(p.get(tile)==15 for tile in cell(wall) if tile),"door no longer solid")
        cabo.need(pad not in shutter and all(not tile or p.get(tile)==z.get(tile)==0 for tile in cell(pad)),
                  "arrival is not a safe dry tile")
    return Face(side,heading,seals,pads)


def faces():
    ext,ext_r=room.exterior.artifact()
    interior,int_r=room.build()
    cabo.need(ext_r["station_4_reference_only"]==8055 and int_r["interior_id"] is None
              and ext_r["connections"]==int_r["connections"]==0 and not int_r["paired_shutter"]
              and not int_r["console_operational"] and not int_r["rest_operational"]
              and int_r["steps_from_inside_shutter"]["rear_console_front"]==17,"active Station 4 predecessor")
    outside=read_face(ext,ext_r,side=Side.OUTSIDE,sha=EXTERIOR_SHA,slot=1,
                      palette=room.exterior.earlier.palette(),shutter=room.exterior.SHUTTER,row=13,heading=Heading.NORTH)
    inside=read_face(interior,int_r,side=Side.INSIDE,sha=INTERIOR_SHA,slot=room.indoor.SLOT,
                     palette=room.clean.receipt(),shutter=room.SHUTTER,row=25,heading=Heading.SOUTH)
    dx=outside.sealed[0][0]-inside.sealed[0][0]
    dy=outside.sealed[0][1]-1-inside.sealed[0][1]
    cabo.need(all(vector(b,(dx,dy))==vector(a,Heading.NORTH.value)
                  for a,b in zip(outside.sealed,inside.sealed)),"no straight authored alignment")
    return outside,inside,(dx,dy)


def supports_review(evidence):
    # Three earlier locks only: the #4 panel is inside and must not gate its own entrance.
    if type(evidence) is not SourceEvidence or type(evidence.first_three_station_observations) is not tuple:
        return False
    if len(evidence.first_three_station_observations)!=3:
        return False
    r=console.compare(evidence.opening,evidence.edition,evidence.departure,evidence.arrival,
                      evidence.first_three_station_observations)
    return (r.distinct_station_observations==3 and not r.matches_source_order and
            not r.recovered_voice_observed and not r.separate_lab_exterior_observed)


def abstract_cross(evidence,step):
    if (not supports_review(evidence) or type(step) is not Step or type(step.side) is not Side
            or type(step.heading) is not Heading or not point(step.start) or not point(step.contact)):
        return None
    outside,inside,_=faces()
    src,dst=(outside,inside) if step.side is Side.OUTSIDE else (inside,outside)
    if step.heading is not src.toward_face or step.contact not in src.sealed:
        return None
    lane=src.sealed.index(step.contact)
    if step.start!=src.safe[lane] or vector(step.start,step.heading.value)!=step.contact:
        return None
    landing=dst.safe[lane]
    if landing in dst.sealed or vector(landing,dst.toward_face.value)!=dst.sealed[lane]:
        return None
    return Landing(dst.side,landing,step.heading)


def receipt():
    a,b,offset=faces()
    lanes=[]
    for oc,op,ic,ip in zip(a.sealed,a.safe,b.sealed,b.safe):
        lanes.append({"outside_contact_sealed":oc,"outside_dry":op,"inside_contact_sealed":ic,"inside_dry":ip})
    return {"schema":"blue-paldea-inactive-station-door-review-v1","source_hashes":{"A13z":EXTERIOR_SHA,"A13ad":INTERIOR_SHA},
            "outside_reference_only":8055,"interior_map_id":None,"verified_lane_count":len(lanes),
            "authored_lanes":lanes,"interior_offset_in_door_frame_not_global_map_merge":offset,
            "heading_in":"north","heading_out":"south","precondition_model":"A13o_and_three_distinct_prior_station_observations",
            "fourth_console_not_entry_prerequisite":True,"original_coordinates_proven":False,
            "step_contact_only_no_trigger_at_landing":True,"emits_runtime_transition":False,
            "requires_native_and_campaign_review":True,"maps_written":0,"triggers":0,"registered_ids":0,
            "actors":0,"rest_or_healing_changed":False,"native_tested":False,"installed":False}
