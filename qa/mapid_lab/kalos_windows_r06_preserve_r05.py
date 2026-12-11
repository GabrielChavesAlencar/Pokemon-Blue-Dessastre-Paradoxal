"""R06 seam adapter: keep the authenticated R05 map, changing its Camphrier arrival only."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import sys

from kalos_windows_r06_cross_approval import PIN, GOLDEN, PAIRS, pin, require

R05_MAP_SHA256 = "c24f30598ee9a2cfd401f8f164ddb843eb66d7aa9003bdbbc2ce9673ac112b2d"
R05_PALETTE_SHA256 = "c307746a66ba7dd2bc8b40f3d007028c940aec08daa806ea3f4a3717c7ec1903"
OLD = (31, 14)
NEW = (76, 58)
TOWN_SIDE = (0, 37)

def sha(raw):
    return sha256(raw).hexdigest()

def page_of(obj, event_id):
    e = obj.attrs["@events"][event_id]
    p, = e.attrs["@pages"]
    return e, p, p.attrs["@list"]

def patch_model(obj):
    require(obj.name == "RPG::Map" and
            tuple(obj.attrs[a] for a in ("@width", "@height", "@tileset_id")) == (65, 40, 219),
            "not the proven R05 map")
    result = deepcopy(obj)
    e, p, ops = page_of(result, 1)
    require((e.attrs["@x"], e.attrs["@y"]) == TOWN_SIDE and p.attrs["@trigger"] == 1 and
            [c.attrs["@code"] for c in ops] == [201, 0], "wrong old R05 Camphrier event")
    args = ops[0].attrs["@parameters"]
    original = list(args)
    require(len(args) == 6 and args[:4] == [0, 5022, *OLD] and args[4] in (0, 2, 4, 6, 8) and
            args[5] in (0, 1), "wrong old R05 Camphrier arrival")
    _, p2, ops2 = page_of(result, 2)
    require(p2.attrs["@trigger"] == 1 and [c.attrs["@code"] for c in ops2] == [201, 0] and
            ops2[0].attrs["@parameters"][:4] == [0, 5099, 1, 18], "R05 Lumiose link drift")
    peer, own = PAIRS[5022, 5110]
    require(tuple(peer[2]) == NEW and tuple(own[1]) == TOWN_SIDE and
            tuple(peer[1]) == (77, 58), "different authorized transfer pair")
    args[2:5] = [*NEW, 4]
    roundtrip = deepcopy(result)
    page_of(roundtrip, 1)[2][0].attrs["@parameters"][:] = original
    require(roundtrip == obj, "unrelated terrain, audio, encounters, or events changed")
    return result

def patch_exact(raw, palette, bundle):
    require(sha(raw) == R05_MAP_SHA256 and sha(palette) == R05_PALETTE_SHA256,
            "R05 payload differs from the successful hosted Windows build")
    obj = bundle.loads(raw)
    result = patch_model(obj)
    blob = bundle.serialize(result, bundle.EVENT_CLASSES)
    require(bundle.loads(blob) == result, "R05 map no longer round-trips")
    return blob

def main():
    root = Path.cwd()
    checkout = root / "kalos-provenance"
    pin(checkout, PIN)
    pin(root / "proven-r05", GOLDEN)
    sys.path[:0] = [str(checkout / "qa/kalos_fossil_windows"), str(checkout / "scripts/regions"), str(checkout)]
    import kalos_opening_bundle as b
    require(Path(b.__file__).resolve().is_relative_to(checkout), "serializer escaped pinned checkout")
    event = {}
    for eid, pos, dst, at in ((1,TOWN_SIDE,5022,OLD),(2,(64,13),5099,(1,18))):
        event[eid] = b.ruby("RPG::Event", id=eid, name=b"isolated QA fixture",
                           x=pos[0], y=pos[1], pages=[b.event_page(warp=(dst,*at),touch=True)])
    # This synthetic map intentionally has a different hash and cannot enter patch_exact.
    original = b.ruby("RPG::Map", width=65, height=40, tileset_id=219,
                      events=event, encounter_step=30, encounter_list=[7], autoplay_bgm=True)
    fixed = patch_model(original)
    require(fixed.attrs["@events"][2] == original.attrs["@events"][2] and
            fixed.attrs["@encounter_list"] == [7] and fixed.attrs["@autoplay_bgm"] and
            page_of(fixed,1)[2][0].attrs["@parameters"][:5] == [0,5022,*NEW,4], "proof drift")
    fail = 0
    for mutant in ("position", "destination", "arrival", "lumiose", "palette", "not_authenticated"):
        fake = deepcopy(original)
        try:
            if mutant == "position":
                fake.attrs["@events"][1].attrs["@x"] = 3
            elif mutant == "destination":
                page_of(fake,1)[2][0].attrs["@parameters"][1] = 5008
            elif mutant == "arrival":
                page_of(fake,1)[2][0].attrs["@parameters"][2] = 32
            elif mutant == "lumiose":
                page_of(fake,2)[2][0].attrs["@parameters"][1] = 5008
            elif mutant == "palette":
                fake.attrs["@tileset_id"] = 220
            else:
                patch_exact(b.serialize(fake,b.EVENT_CLASSES), b"synthetic palette", b)
            patch_model(fake)
        except ValueError:
            fail += 1
    require(fail == 6, "invalid R05 seam accepted")
    print("MAPID_WINDOWS_KALOS_R06_R05_SEAM_CONTRACT_OK negatives=6 changed_event=1 old=31,14 new=76,58 native_input=0 mounted=0")

if __name__ == "__main__":
    main()
