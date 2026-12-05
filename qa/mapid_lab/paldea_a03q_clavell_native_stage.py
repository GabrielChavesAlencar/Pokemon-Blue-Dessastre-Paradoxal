"""Parked Windows fixture: genuinely walk from Mom to only Clavell."""
import paldea_a03q_clavell_living_stage as room
import paldea_a03p_first_mom_native_stage as mom

CLAVELL_MODE=True
CLAVELL_PNG=room.CLAVELL_PNG
BRANCH="refs/heads/qa/mapid-paldea-a03q-clavell-source"
PROFILE=mom.PROFILE
WITNESS="clavell-native-ok.txt"
MARKER="MAPID_PALDEA_A03Q_MOM_THEN_CLAVELL_NATIVE_NO_WRITE_OK"
FRONT_ACTION_PLUGIN=mom.FRONT_ACTION_PLUGIN
RUNTIME_FILES=(*mom.RUNTIME_FILES,"paldea_a03q_clavell_native_boot.rb")
DISPATCH='''      when "home"
'''+''.join(f'        load "Data/{name}"\n' for name in RUNTIME_FILES)+'''        PaldeaA03pFirstMomBoot.run'''
verify_stock=mom.verify_stock
verify_front_hotfix=mom.verify_front_hotfix


def with_mom(read,files):
    c=room.cabo
    inputs=[c.json_read(c.HERE/name) for name in ("paldea_academy_foyer_palette_receipt.json",
              "paldea_lighthouse_road_receipt.json","paldea_cabo_poco_layout.json")]
    staged,proof=room.prepare(read,files,*inputs)
    route=c.loads(staged[room.house.ROUTE])
    c.need(len(route)==2 and route[0]==room.house.channels() and
           route[1]==room.house.walking_sequences(),"verified house walk payload changed")
    staged[room.house.ROUTE]=c.serialize([*route,proof["steps"]])
    c.need(c.loads(staged[room.house.ROUTE])==[*route,proof["steps"]],"incorrect wire route")
    return staged


def verify_witness(raw,nonce):
    want=[nonce,MARKER,"29","14","1","2","451,452","2 Use","no save or state mutation",
          "[v21.1 Hotfixes] Misc bug fixes.rb:636","Section088:641"]
    room.cabo.need(raw.decode("ascii").replace("\r\n","\n")=="\n".join(want)+"\n",
                   "missing exact nonce-bound sequential native dialogues")
    return {"ordinary_steps":43,"clavell_approach":14,"native_stairs":1,"cold_stair_refusals":2,
            "dialogs":[451,452],"native_dismissals":2,"provisional_kanto":True,
            "save_writes":0,"story_owner_or_checkpoint_changes":False,
            "action_source":want[-2],"dialogue_close_source":want[-1]}
