"""Read-only Alola Tauros readiness; identify an authored porch bypass, never grant a ride."""
from collections import deque
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
from struct import unpack_from
from urllib.request import urlopen

from alola_iki_stage import HOUSE, cells, plans

HERE = Path(__file__).resolve().parent
ROCK = "https://raw.githubusercontent.com/HazyCrazy/Pokemon-Decades/ff6091b23603b3298ad72a7584b02a51e1d01c0e/Graphics/Characters/Object%20rock.png"
ROCK_BLOB = "217b9018a0ef6f92b82af0e4c8bb1d68edbae4f0"
ROCK_SHA256 = "f4166bf0c100f0cb82cce1ffc27d1b83f8a558487081385795038f37292f82e7"
ENGINE = "https://raw.githubusercontent.com/Maruno17/pokemon-essentials/v21.1/Data/Scripts/012_Overworld/004_Overworld_FieldMoves.rb"
ENGINE_BLOB = "f58687e9a1afc536622b890f6af427f0476cb404"
MARKER = "MAPID_ALOLA_AL01AL_TAUROS_SOURCE_SEPARATION_OK"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read_authentic(url, pin):
    with urlopen(url, timeout=30) as res:
        data = res.read(100_001)
    require(len(data) < 100_001 and sha1(f"blob {len(data)}\0".encode()+data).hexdigest() == pin,
            "source changed or is too large")
    return data


def validate_rock(raw):
    require(raw[:16] == b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" and unpack_from(">II", raw, 16) == (128,128)
            and sha256(raw).hexdigest() == ROCK_SHA256, "not the authenticated original Kanto rock")


def validate_distinction(code):
    raw = code.decode("utf-8-sig")
    pattern = r"(?m)^def pbRockSmash\s*\n(.*?)(?=^end\s*$)"
    matches = re.findall(pattern, raw, flags=re.S)
    require(len(matches) == 1 and all(v in matches[0] for v in ("move = :ROCKSMASH",
            "$player.get_pokemon_with_move(move)", "Settings::BADGE_FOR_ROCKSMASH")),
            "Essentials field-move assumptions changed")
    require("facingEvent.name[/smashrock/i]" in raw and "pbRockSmashRandomEncounter" in raw,
            "Essentials event coupling changed")


def steps(p):
    x,y = p
    return ((x-1,y),(x+1,y),(x,y-1),(x,y+1))


def shortest(start, target, dry):
    require(start != target and {start,target} <= dry, "test endpoints must be distinct dry cells")
    q=deque([(start,0)])
    visited={start}
    while q:
        p,n=q.popleft()
        if p == target:
            return n
        for v in steps(p):
            if v in dry and v not in visited:
                visited.add(v)
                q.append((v,n+1))
    return None


def inspect_iki():
    doc,_ = plans()
    _, walls = cells(doc)
    w,h=doc["size"]
    dry={(x,y) for x in range(w) for y in range(h)}-walls
    house=[row["origin"] for row in doc["facades"] if row["role"] == "west_lower_facade"]
    require(len(house)==1, "west house ambiguous")
    x,y=house[0]
    # Into the original author's east side of the west façade; probes, NOT event coordinates.
    porch=(x+len(HOUSE[-1]),y+len(HOUSE)-1)
    start=(porch[0]+3,porch[1]+1)
    local_gaps={p for p in steps(porch) if p in dry}
    distances={p:shortest(start,porch,dry-{p}) for p in sorted(local_gaps)}
    require(len(distances)>=2 and all(v is not None for v in distances.values()),
            "porch geometry changed; review any gate update instead of assuming this bypass")
    register=json.loads((HERE/"extended_registry.json").read_text(encoding="utf8"))
    rows=[(k,a) for k,a in register["maps"].items() if a["id"]==6000]
    require(len(rows)==1 and rows[0][0]==doc["key"] and rows[0][1]["owner"]=="alola"
            and rows[0][1]["state"]=="reserved", "Iki is not uniquely Alola's reserved QA map")
    return {"comparison_only":True, "map":6000, "side_probe":porch, "from_plaza":start,
            "direct_distance":shortest(start,porch,dry),
            "distances_after_single_adjacent_tile_is_closed":list(distances.items()),
            "ride_granted":False, "event_staged":False, "rock_spawned":False,
            "sticker_granted":False, "akala_open":False}


if __name__ == "__main__":
    validate_rock(read_authentic(ROCK, ROCK_BLOB))
    validate_distinction(read_authentic(ENGINE,ENGINE_BLOB))
    print(json.dumps(inspect_iki()))
    print(MARKER)
