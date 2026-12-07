"""Read exact FRLG counter metadata; never mount or patch the runtime.

The only modeled target is a symbolic coordinate. The fallback overlay is
a coordinate-scoped rehearsal, not a tileset mutation or engine hook.
"""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image

import galar_b08u_wyndon_desk_contact as prior
import galar_b08f_wyndon_stadium_reception as lobby
from galar_b05a_route06_terraces import walk
from galar_postwick_pilot import check, dry_cells, loads, map_bytes, table_values
import galar_b07a_spikemuth_dry_alley as render

A, DESK, TARGET = (30, 21), (30, 20), (30, 19)
DELTA = {2:(0,1),4:(-1,0),6:(1,0),8:(0,-1)}
COUNTER = 0x80
MAP, TILES, ART = lobby.indoor.MEMBERS


def exact(cache, key):
    n, digest = lobby.indoor.MEMBERS[key]
    data = (cache / key).read_bytes()
    check(len(data) == n and sha256(data).hexdigest() == digest, "donor version differs: " + key)
    return data


def palette(cache):
    donor = loads(exact(cache, MAP))
    check(donor.name == "RPG::Map" and donor.attrs["@tileset_id"] == 3, "donor palette changed")
    sheet = loads(exact(cache, TILES))[3]
    check(sheet.name == "RPG::Tileset" and sheet.attrs["@tileset_name"] == b"Interior general",
          "not the exact Kanto indoor tileset")
    attrs = sheet.attrs
    arrays = [table_values(attrs[k])[1] for k in ("@passages","@priorities","@terrain_tags")]
    check(all(len(a)>760 for a in arrays), "incomplete Kanto palette table")
    with Image.open(BytesIO(exact(cache, ART))) as art:
        check(art.format=="PNG" and art.width==256 and art.height%32==0, "invalid authored sheet shape")
        image = art.convert("RGBA")
    return *arrays, image


def tile_pixels(sheet, tile_id):
    n=tile_id-384
    if n<0 or n>=sheet.height//32*8:
        return None
    x,y=(n%8)*32,(n//8)*32
    return sheet.crop((x,y,x+32,y+32)).tobytes()


def counter_alias(passages, priorities, tags, sheet, tile):
    pixels=tile_pixels(sheet,tile)
    check(pixels is not None and any(pixels[3::4]), "desk role has no verifiable tile pixels")
    # First party exact counter only if same image, collision/other flags,
    # terrain tag and priority in the same authenticated palette.
    return next((i for i, flag in enumerate(passages)
                 if i!=tile and flag==passages[tile]|COUNTER
                 and (priorities[i],tags[i])==(priorities[tile],tags[tile])
                 and tile_pixels(sheet,i)==pixels),None)


def action(start, face, raw_at, target=TARGET, trigger="action", front_action=False):
    if trigger!="action" or face not in DELTA:
        return None
    dx,dy=DELTA[face]
    x,y=start
    front=(x+dx,y+dy)
    if front_action or front==target:
        return "front"
    if raw_at.get(front,0)&COUNTER and (front[0]+dx,front[1]+dy)==target:
        return "counter"
    return None


def audit(cache):
    passages, priorities, tags, sheet = palette(cache)
    rows=lobby.layout()
    roles=lobby.indoor.ROLE
    w,h=lobby.SIZE
    field,dry,digest=render.render(rows,lobby.SIZE,roles,3)
    check(digest==prior.FOYER_SHA and A==lobby.MARK["reception_desk"] and DESK==lobby.CAP["reception_desk"]
          and (field[DESK],field[TARGET])==("B","T"), "wrong Wyndon dry foyer or desk axis")
    cells=[roles[role][0] for role in field.values()]
    original=tuple(cells)+ (0,)*(2*w*h)
    original_bytes=map_bytes(w,h,original,3)
    check(sha256(original_bytes).hexdigest()==digest and
          loads(original_bytes).attrs["@events"]=={}, "foyer is no longer identical and event-free")
    for tile, mask, priority in roles.values():
        check(passages[tile]&15==mask and priorities[tile]==priority, "recorded source mask/priority drift")
    raw={p:passages[roles[role][0]] for p,role in field.items()}
    fol=roles["B"][0]
    desk_raw=raw[DESK]
    check(desk_raw&15==15 and DESK not in dry and TARGET not in dry, "desk must remain solid")
    alias=None if desk_raw&COUNTER else counter_alias(passages,priorities,tags,sheet,fol)
    candidate=dict(raw)
    table=original
    if not desk_raw&COUNTER:
        candidate[DESK]=desk_raw|COUNTER
        if alias is not None:
            off=DESK[0]+DESK[1]*w
            table=original[:off]+(alias,)+original[off+1:]
            check([i for i,(a,b) in enumerate(zip(original,table)) if a!=b]==[off], "more than one tile changed")
    want=[] if desk_raw&COUNTER else [DESK]
    check([p for p in raw if raw[p]!=candidate[p]]==want and
          all((raw[p]^candidate[p]) in (0,COUNTER) for p in raw),
          "counter bit leaked beyond the local desk")
    check(dry_cells(w,h,original,passages)==dry_cells(w,h,table,passages)==dry and
          all((raw[p]&0x7f)==(candidate[p]&0x7f) for p in field)
          and set(lobby.CAP.values()).isdisjoint(dry), "directional masks, dry cells or sealed caps changed")
    before=walk(lobby.MARK["forecourt"],dry)
    after=walk(lobby.MARK["forecourt"],dry_cells(w,h,table,passages))
    check(before==after and after[A]==16,"changed walking distance")
    # Enumerate every valid stance/facing: there must be no other way
    # to reach this symbolic second square by the modeled Action.
    actual={(p,f) for p in dry for f in DELTA if action(p,f,candidate) is not None}
    check(actual=={(A,8)} and action(A,8,candidate)=="counter" and
          action(A,8,raw)==("counter" if desk_raw&COUNTER else None),
          "reception contact not limited to one counter and north-facing approach")
    check(all(action(A,8,candidate,trigger=v) is None for v in ("arrival","touch","autorun")) and
          action(A,8,candidate,front_action=True)=="front" and
          action(A,8,candidate,target=(30,18)) is None,
          "counter must not auto-trigger, jump twice, or override a nearer action")
    return {
        "marker":"MAPID_GALAR_B08V_EXACT_KANTO_DESK_RAW",
        "palette_slot":3,"raw_desk_tile":fol,"raw_desk_passage":desk_raw,
        "raw_role_flags":{role:passages[t] for role,(t,_,_) in roles.items()},
        "desk_counter_bit_authored":bool(desk_raw&COUNTER),"same_image_and_metadata_counter_alias":alias,
        "review_result":("source_already_counter" if not want else "source_counter_alias_detached" if alias is not None
                         else "coordinate_only_flag_rehearsal_needs_owner_integration"),
        "hypothetical_desk_flags_after":candidate[DESK],
        "foyer_wall_role_occurrences":cells.count(fol),"changed_collision_cells":0,
        "unchanged_dry_cells":len(dry),"desk_approach_steps":after[A],
        "unique_manual_counter_approach":True,"source_foyer_sha256":digest,
        "simulated_counter_candidates_changed":len(want),
        "hypothetical_tile_cells_changed":int(alias is not None),
        "real_authored_event":False,"map_id":None,"native":False,"files_written":0,
    }


class ContactCases(unittest.TestCase):
    def test_counter_bit_is_not_walk_permission_or_second_hop(self):
        self.assertIsNone(action(A,8,{DESK:15}))
        self.assertEqual(action(A,8,{DESK:143}),"counter")
        self.assertIsNone(action(A,8,{DESK:143,TARGET:143},target=(30,18)))
    def test_nearest_action_stays_first(self):
        self.assertEqual(action(A,8,{DESK:143},front_action=True),"front")
        self.assertEqual(action(A,8,{},target=DESK),"front")
        self.assertIsNone(action(A,8,{DESK:143},trigger="touch"))
        self.assertIsNone(action(A,2,{DESK:143}))


if __name__=="__main__":
    cache=Path(sys.argv[1])
    print(json.dumps({**prior.engine(cache),**audit(cache)},sort_keys=True),flush=True)
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ContactCases))
    raise SystemExit(not result.wasSuccessful())
