"""A03r Windows proof parked; no live Paldea owner, equipment or save."""
from hashlib import sha256
import zlib

import paldea_a03r_equipment_desk_stage as desk
import paldea_a03q_clavell_native_stage as clavell
from scripts.official_rules.prepare_restore import Marshal

EQUIPMENT_MODE=True
CLAVELL_MODE=True
CLAVELL_PNG=clavell.CLAVELL_PNG
BRANCH="refs/heads/qa/mapid-paldea-a03r-equipment-desk-source"
PROFILE=clavell.PROFILE
WITNESS="equipment-native-ok.txt"
MARKER="MAPID_PALDEA_A03R_MOM_CLAVELL_DESK_NATIVE_NO_WRITE_OK"
FRONT_ACTION_PLUGIN=clavell.FRONT_ACTION_PLUGIN
RUNTIME_FILES=(*clavell.RUNTIME_FILES,"paldea_a03r_equipment_native_boot.rb")
DISPATCH='''      when "home"
'''+''.join(f'        load "Data/{name}"\n' for name in RUNTIME_FILES)+'''        PaldeaA03pFirstMomBoot.run'''
verify_front_hotfix=clavell.verify_front_hotfix

DESK_SECTIONS=((42,b"Game_Map","8b2e10ce1b52b67c40241614d64606c657a81b17bee7c7e35d973b7f6ef9cb63"),
               (45,b"Game_Event","8c11fb7f170df5ca2aff17725e1dbed031c94deebabdbbae69dd926e24acafa7"))


def verify_stock(raw):
    clavell.verify_stock(raw)
    s=Marshal(raw)
    rows=s.read()
    for i,label,digest in DESK_SECTIONS:
        desk.cabo.need(rows[i][1]==label and sum(row[1]==label for row in rows)==1 and
                       sha256(zlib.decompress(rows[i][2])).hexdigest()==digest,
                       f"unverified solid desk behavior {label.decode('ascii')}")


def with_mom(read,files):
    c=desk.cabo
    inputs=[c.json_read(c.HERE/name) for name in ("paldea_academy_foyer_palette_receipt.json",
              "paldea_lighthouse_road_receipt.json","paldea_cabo_poco_layout.json")]
    staged,proof=desk.prepare(read,files,*inputs)
    route=c.loads(staged[desk.house.ROUTE])
    c.need(len(route)==2 and route[0]==desk.house.channels() and
           route[1]==desk.house.walking_sequences(),"verified house walk payload changed")
    compiled=[*route,desk.prior.route_proof(*inputs),
              [proof["movement"]["downstairs_reverse"],proof["movement"]["upstairs_reverse"]]]
    staged[desk.house.ROUTE]=c.serialize(compiled)
    c.need(c.loads(staged[desk.house.ROUTE])==compiled,"incorrect equipment wire route")
    return staged


def verify_witness(raw,nonce):
    want=[nonce,MARKER,"29","14","23","20","2","4","451,452,453","3 Use","no equipment, save or state mutation",
          "[v21.1 Hotfixes] Misc bug fixes.rb:636","Section088:641",
          "[v21.1 Hotfixes] Misc bug fixes.rb:547 -> Section045:133"]
    desk.cabo.need(raw.decode("ascii").replace("\r\n","\n")=="\n".join(want)+"\n",
                   "missing exact nonce-bound bedroom equipment proof")
    return {"ordinary_steps":86,"desk_return_steps":43,"native_stairs":2,"cold_stair_refusals":4,
            "dialogs":[451,452,453],"native_dismissals":3,"equipment_granted":False,
            "save_writes":0,"story_owner_or_checkpoint_changes":False,
            "desk_hotfix":want[-1],"action_source":want[-3],"dialogue_close_source":want[-2]}
