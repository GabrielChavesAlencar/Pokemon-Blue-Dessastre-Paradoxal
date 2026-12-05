"""Pin the actual Decades front-Action source; makes no runtime changes."""
from hashlib import sha256
import zlib

from paldea_a03n_physical_prologue import ROLES, cabo
from scripts.official_rules.prepare_restore import Marshal

STOCK_ARCHIVE="45a274306e513d760670d6b01803d9b12d797ce97efb388bbde6f73c18a52bda"
PINS={
 b"Game_Player":"e2eb5cb6cd2665d2bf0339439122bbae7d5b7a5fca287257616b83378e6e57de",
 b"Scene_Map":"886a0a231f8b6c4a173d13dff8cdd748fcc7bca5c6b4700d82b6b22c7aa87b46",
 b"Game_Event":"8c11fb7f170df5ca2aff17725e1dbed031c94deebabdbbae69dd926e24acafa7",
 b"Game_Character":"0cb6a5149f998c053055d3c7726d557fe1a1368fcabe14bb4a7c159f09a686b9",
 b"Interpreter":"b2f4c542a1542a5908d1208b87eae05d8b6f6ec0d26df1835871595842ed0355",
 b"Interpreter_Commands":"ec927a007bee1889223dbc8b3de115f062a5308ab4410f87dab965eef3032561",
}
SIGNATURES={
 b"Game_Player":(b"def check_event_trigger_there(triggers)",b"event.over_trigger?",b"event.start"),
 b"Scene_Map":(b"check_event_trigger_there([0, 2])",),
 b"Game_Event":(b"def over_trigger?",b"def clear_starting",b"def refresh"),
 b"Game_Character":(b"def unlock",b"attr_reader   :tile_id"),
 b"Interpreter":(b"def setup_starting_event",b"next if !event.starting"),
 b"Interpreter_Commands":(b"def command_355",b"def command_end",b"@list = nil"),
}


def verify_sections(raw, require_stock=False):
    if require_stock:
        cabo.need(sha256(raw).hexdigest()==STOCK_ARCHIVE,"not the pinned Decades source archive")
    stream=Marshal(raw)
    rows=stream.read()
    cabo.need(stream.i==len(raw),"unexpected trailing Scripts.rxdata bytes")
    for name,digest in PINS.items():
        found=[zlib.decompress(row[2]) for row in rows if row[1]==name]
        cabo.need(len(found)==1 and sha256(found[0]).hexdigest()==digest and
                 all(mark in found[0] for mark in SIGNATURES[name]),
                 f"changed or unsigned native Action/rollback section: {name.decode('ascii')}")
    return {"sections":[name.decode("ascii") for name in PINS],"direct_production_writes":0,
            "authorized_field_event_keys":[r[0] for r in ROLES]}
