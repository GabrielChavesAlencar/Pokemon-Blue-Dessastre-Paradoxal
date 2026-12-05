"""Parked first Mom Action; derives the fixture from the exact verified A03l map bundle."""
from hashlib import sha256
import zlib

import paldea_a03l_player_home_native_stage as house
import paldea_a03n_physical_prologue as intro
import paldea_a03o_single_action_source as action
from build_johto_events import EVENT_CLASSES
from scripts.official_rules.prepare_restore import Marshal

BRANCH="refs/heads/qa/mapid-paldea-a03p-first-mom-native-draft"
PROFILE="blue-paldea-prologue-action-profile"
WITNESS="first-mom-native-ok.txt"
MARKER="MAPID_PALDEA_A03P_FIRST_MOM_NATIVE_ACTION_NO_WRITE_OK"
RUNTIME_FILES=("paldea_a04_roundtrip_native.rb","paldea_a03l_player_home_native.rb",
               "paldea_a03n_physical_prologue.rb","paldea_a03o_single_action.rb",
               "paldea_a03p_first_mom_native_boot.rb")
DISPATCH='''      when "home"
'''+''.join(f'        load "Data/{name}"\n' for name in RUNTIME_FILES)+'''        PaldeaA03pFirstMomBoot.run'''
MESSAGES_SHA="82abdb33dfad9d735c4342ca63fa72483b1a34bb01bd2a1e034b03afa8207ec3"
MOM_GRAPHIC="Graphics/Characters/FRLG_Pilot_NPC 28.png"
MAP="Data/Map8027.rxdata"
MOM=451


def verify_stock(raw):
    # Boot may already carry pack metadata; require every Action section
    # plus the exact stock message implementation, never unwrapping a plug-in.
    action.verify_sections(raw)
    stream=Marshal(raw)
    rows=stream.read()
    msg=[zlib.decompress(row[2]) for row in rows if row[1]==b"Messages"]
    intro.cabo.need(stream.i==len(raw) and len(msg)==1 and sha256(msg[0]).hexdigest()==MESSAGES_SHA,
                    "unrecognized native message implementation")


def with_mom(read,files):
    intro.cabo.need(set(files)=={house.INDEX,house.ROUTE,MAP,"Data/Map8000.rxdata"},
                   "first Mom requires the untouched two-map A03l overlay")
    intro.cabo.need(sha256(read(MOM_GRAPHIC)).hexdigest()==intro.MOM_ART_SHA,
                   "verified installed FRLG Mom placeholder not present")
    m=intro.cabo.loads(files[MAP])
    base=dict(m.attrs)
    intro.cabo.need(set(base["@events"])=={401,402,403},"occupied A03l actor space")
    record=intro.ROLES[0]
    intro.cabo.need(record==(451,8027,(22,8),(22,9,8),intro.MOM,0,"mom_kitchen"),
                    "first Mom pose, graph or source identity drift")
    m.attrs["@events"]={**base["@events"],MOM:intro.make_event(record)}
    out=intro.cabo.serialize(m,EVENT_CLASSES)
    after=intro.cabo.loads(out).attrs
    intro.cabo.need(after["@events"].keys()==base["@events"].keys()|{MOM} and
                    all(after["@events"][i]==v for i,v in base["@events"].items()) and
                    all(after[k]==v for k,v in base.items() if k!="@events"),
                    "Mom changed a stair, door or underlying map byte field")
    return {**files,MAP:out}


def verify_witness(raw,nonce):
    want=[nonce,MARKER,"29","1","2","1 Mom Action","1 Use in exact message","no save or state mutation"]
    intro.cabo.need(raw.decode("ascii").replace("\r\n","\n")=="\n".join(want)+"\n",
                    "missing nonce-bound first Mom action evidence")
    return {"ordinary_steps":29,"native_stairs":1,"cold_stair_refusals":2,"dialogs":1,
            "usenative_dismissals":1,"save_writes":0,"story_owner_or_checkpoint_changes":False}
