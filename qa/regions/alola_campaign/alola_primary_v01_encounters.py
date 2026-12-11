"""Reference encounter rules. A future tile classifier must bind approved zones to Map6010.

No vanilla/Land block fallback: 1A and 1B share one MapID but have different
species, levels and progression locks. Supplying an unmapped zone fails closed.
"""
import json
from pathlib import Path
RULES=Path(__file__).with_name('primary_v01')/'route01_encounters.json'

def load_rules():
    data=json.loads(RULES.read_text(encoding='utf-8'))
    assert data["map_id"]==6010 and data["edition"]=="USUM"
    rows={}
    for zone in data["zones"]:
        key=zone["key"]
        if key in rows:raise ValueError("duplicate encounter zone")
        if "same_weights_as" in zone:
            src=rows[zone["same_weights_as"]]
            zone={**zone,"day":src["day"],"night":src["night"]}
        for time in ("day","night"):
            slots=zone[time]
            if (sum(s[2] for s in slots)!=100 or any(s[2]<=0 for s in slots)
                or len({tuple(s[:2]) for s in slots})!=len(slots)):
                raise ValueError("bad encounter slots")
        rows[key]=zone
    return rows

def choose(zone,*,method,night,progress,roll,level_roll):
    row=load_rules().get(zone)
    if not row or row['method']!=method or row['unlock'] not in progress:return None
    if not (type(roll) is int and 0<=roll<100 and type(level_roll) is int and
            0<=level_roll<=row['max']-row['min']):
        raise ValueError("roller outside audited bounds")
    for spec,form,weight in row['night' if night else 'day']:
        if roll<weight:return spec,form,row['min']+level_roll
        roll-=weight
    raise AssertionError("broken slots")
