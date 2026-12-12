"""G01D: exact SWSH Route 1 wild data + approved tall grass; no mount or RNG."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
import sys

from galar_approved_opening_b01 import PINS, geometry, registry, terrain
from galar_postwick_pilot import check

UPSTREAM = "86d58edd5280da16f0bd7d2b9db105b36eadccb4"
LOCALE_DIR = Path("PKHeX.Core/Resources/text/locations/gen8")
WILD_DIR = Path("PKHeX.Core/Resources/legality/wild/Gen8")
LOCATIONS = (2415, "439d75d7b4a7a9e212c5402fae77167cb40c5e6d")
SOURCES = {
    ("sword", "hidden_grass"): ("sw_hidden",4720,"e62bfd1785a6774346e950f262f5df409172147c"),
    ("sword", "visible_grass"): ("sw_symbol",6476,"66d2c4cfcd5a96c66d63f7a2db6952233417a215"),
    ("shield", "hidden_grass"): ("sh_hidden",4696,"f6f9ab82fc18bcc2d1f953f594c5224cf3506547"),
    ("shield", "visible_grass"): ("sh_symbol",6508,"2b0a19055a2c08b195b6febf0dd4ec02ec97323d"),
}
MAP, LOC = 7011, 12
SPECIES = {10:"CATERPIE",163:"HOOTHOOT",736:"GRUBBIN",819:"SKWOVET",
           821:"ROOKIDEE",824:"BLIPBUG",827:"NICKIT",831:"WOOLOO"}
EXPECTED = {"hidden_grass": (3,2,5,(819,824,10,736,163)),
            "visible_grass": (0,3,6,(819,821,831,827))}
SLOT = "galar.postwick.starter.v1"
STARTERS = {"GROOKEY","SCORBUNNY","SOBBLE"}
BANDS = ("north_inner","north_east","south_east","south_inner")


def pinned_file(path, spec):
    n, git_blob = spec
    d = path.read_bytes()
    check(len(d) == n and hashlib.sha1(b"blob " + str(n).encode() + b"\0" + d).hexdigest() == git_blob,
          "data not from pinned revision: " + str(path))
    return d


def blocks(blob, magic):
    check(8 <= len(blob) <= 16384 and blob[:2] == magic, "unexpected BinLinker signature")
    n, = struct.unpack_from("<H",blob,2)
    end = 4+(n+1)*4
    check(1 <= n <= 200 and end < len(blob), "invalid BinLinker offset count")
    offsets = struct.unpack_from("<"+"I"*(n+1),blob,4)
    check(offsets[0] == end and offsets[-1] == len(blob) and
          all(a < b and a % 4 == 0 and b % 4 == 0 for a,b in zip(offsets,offsets[1:])),
          "invalid BinLinker offset range")
    return [blob[a:b] for a,b in zip(offsets,offsets[1:])]


def route_record(block, method):
    check(len(block) >= 10 and block[0] == LOC and block[1] > 0, "wrong area header")
    n, p, groups = block[1], 2, []
    while n:
        check(p+6 <= len(block), "truncated encounter group")
        weather, low, high, count, typ = struct.unpack_from("<HBBBB",block,p)
        check(0 < count <= n and 1 <= low <= high <= 100 and p+6+count*2 <= len(block),
              "invalid encounter slots")
        check(weather == 1, "unexpected weather, trees or fishing on this Route 1 revision")
        p += 6
        ids = struct.unpack_from("<"+"H"*count,block,p)
        p += 2*count
        n -= count
        check(all((s & ~0x3ff) == 0 and s in SPECIES for s in ids), "unsupported species or form")
        check((typ,low,high,ids) == EXPECTED[method], "unexpected Route 1 source tuple")
        groups.append({"source_slot_type":typ, "source_weather_flags":weather,
                       "min_level":low, "max_level":high,
                       "slots":[{"national_dex":s,"species":SPECIES[s],"form":0,"weight":None} for s in ids],
                       "weights_status":"not_in_PKHeX_legality_data",
                       "step_rate":None})
    check(len(groups) == 1 and p + ((-p) % 4) == len(block) and not any(block[p:]),
          "unexpected group count or trailing data")
    return groups[0]


def import_pkhex(snapshot):
    txt = pinned_file(snapshot / LOCALE_DIR / "text_swsh_00000_en.txt", LOCATIONS)
    rows = txt.decode("utf-8-sig").splitlines()
    check((rows[6],rows[LOC],rows[14]) == ("Postwick","Route 1","Wedgehurst"),
          "unexpected SWSH location IDs")
    result = {"sword":{},"shield":{}}
    for (version,method),(stem,n,git_blob) in SOURCES.items():
        path = WILD_DIR / ("encounter_"+stem+".pkl")
        raw = pinned_file(snapshot / path,(n,git_blob))
        candidates = [b for b in blocks(raw,stem[:2].encode("ascii")) if b[0] == LOC]
        check(len(candidates) == 1, "Route 1 must appear exactly once for " + str((version,method)))
        result[version][method] = {"resource":path.as_posix(),"blob":git_blob,
                                   **route_record(candidates[0],method)}
    return result


def contains(x,y,polygon):
    yes = False
    for (ax,ay),(bx,by) in zip(polygon,polygon[1:]+polygon[:1]):
        if (ay>y) != (by>y) and x < ax+(bx-ax)*(y-ay)/(by-ay):
            yes = not yes
    return yes


def habitats(design):
    paths, grass = terrain(design)
    r = design[MAP]
    polys = r["visual_path_polygons"]["grass_bands"]
    check(len(polys) == len(BANDS) and len(grass) == 42, "expected four tall-grass bands")
    allowed = {}
    for x,y in sorted(grass,key=lambda p:(p[1],p[0])):
        where = [band for band,poly in zip(BANDS,polys) if contains(x+.5,y+.5,poly)]
        check(len(where) == 1 and (x,y) not in paths[MAP], "habitat overlap, gap or dry path hit")
        allowed[x,y] = where[0]
    check(Counter(allowed.values()) == dict(zip(BANDS,(8,11,10,13))), "approved partition changed")
    return allowed


def starter_allows(phase,owner,receipt):
    """Fixture of G01B save gate, not a runtime authorization primitive."""
    if phase != "granted" or type(owner) is not int or type(receipt) is not dict:
        return False
    return (set(receipt) == {"slot","species","level","personal_id","owner_id"} and
            type(receipt["owner_id"]) is int and receipt["owner_id"] == owner and
            receipt["slot"] == SLOT and type(receipt["level"]) is int and receipt["level"] == 5 and
            type(receipt["species"]) is str and receipt["species"] in STARTERS and
            type(receipt["personal_id"]) is int and 0 <= receipt["personal_id"] <= 0xffffffff)


def lookup(allowed,tables,*, map_id, x,y, version,method,phase,owner,receipt):
    """Reference eligibility; returns candidates, never picks or spawns an encounter."""
    if type(map_id) is not int or map_id != MAP or type(x) is not int or type(y) is not int:
        return None
    band = allowed.get((x,y))
    table = tables.get(version, {}).get(method) if type(version) is str and type(method) is str else None
    if not band or not table or not starter_allows(phase,owner,receipt):
        return None
    return band,table


def verify_contract(allowed,tables):
    cols,rows = PINS[MAP][3]
    permit = dict(slot=SLOT,species="GROOKEY",level=5,personal_id=900,owner_id=42)
    cases = 0
    for version, queue in tables.items():
        check(set(queue) == set(EXPECTED), "wrong imported methods")
        for method, table in queue.items():
            check(table["step_rate"] is None and all(s["weight"] is None for s in table["slots"]),
                  "legality candidates must not invent uniform or default rates")
            def probe(**changes):
                request = dict(map_id=MAP,x=19,y=6,version=version,method=method,
                               phase="granted",owner=42,receipt=permit)
                request.update(changes)
                return lookup(allowed,tables,**request)
            for mid in (7000,MAP,7001):
                for x in range(-1,cols+1):
                    for y in range(-1,rows+1):
                        got = probe(map_id=mid,x=x,y=y)
                        expected = (allowed[x,y],table) if mid == MAP and (x,y) in allowed else None
                        check(got == expected, "not restricted to one approved Route 1 habitat")
                        check(probe(map_id=mid,x=x,y=y,phase="opening") is None, "pre-starter encounter")
                        cases += 2
            for change in [
                {"phase":"at_yard"},{"phase":"met_leon"},{"receipt":None},{"phase":None},
                {"owner":43},{"receipt":dict(permit,owner_id=99)},
                {"receipt":dict(permit,personal_id=True)},{"receipt":dict(permit,level=4)},
                {"receipt":dict(permit,species="PIKACHU")},{"receipt":dict(permit,slot="other")},
                {"method":"fishing"},{"method":"surf"},{"method":"shaking_tree"},{"version":"default"},
                {"x":19.0},{"x":True},{"y":None},{"map_id":"7011"}
            ]:
                check(probe(**change) is None, "unsupported method, tile or starter receipt accepted")
                cases += 1
            for species in STARTERS:
                check(probe(receipt=dict(permit,species=species)) is not None, "valid starter variant denied")
                cases += 1
    # Exercise fail-closed decoder without changing the downloaded inputs or using `assert`.
    bad = [b"",b"sh"+b"\0"*20]
    for data in bad:
        try:
            blocks(data,b"sw")
        except (ValueError, RuntimeError):
            cases += 1
        else:
            raise ValueError("invalid linker accepted")
    for case in [bytes((12,2,0,0,2,5,2,3,10,0)),bytes((12,1,1,0,2,5,1,3,10,0,0,1))]:
        try:
            route_record(case,"hidden_grass")
        except (ValueError, RuntimeError):
            cases += 1
        else:
            raise ValueError("invalid encounter area accepted")
    return cases


def main(art,snapshot,out):
    registry()
    design = geometry(art)
    allowed,tables = habitats(design),import_pkhex(snapshot)
    cases = verify_contract(allowed,tables)
    receipt = {
        "schema":"galar-route01-encounter-plan-g01d-v1","native":False,"mounted":False,
        "can_spawn":False,"map_id":MAP,"pkhex_commit":UPSTREAM,"swsh_met_location_id":LOC,
        "geometry_blob":PINS[MAP][1],"art_sha256":PINS[MAP][2],
        "mode":"reference eligibility only; no probability data, habitat terrains or engine integration",
        "wild_eligibility_fixture_after":"G01B same-slot durable starter receipt; not map entry or a live-party test",
        "pending_before_native":["verified runtime tiles and passability with all intended grass cells",
                                 "reference-backed weights and rates or explicitly approved project balance",
                                 "actual Essentials hidden steps and visible actors kept distinct",
                                 "verified species database and real New Game/Continue regressions"],
        "habitats":{k:[list(p) for p,v in allowed.items() if v==k] for k in BANDS},
        "encounters":tables,"fixture_checks":cases,
    }
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(receipt,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G01D_ROUTE01_ENCOUNTER_PLAN_OK"
          f" versions=2 methods=2 species=8 grass_cells={len(allowed)} habitats=4"
          f" fixture_checks={cases} weights=unknown native=false mounted=false spawns=0")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("usage: galar_approved_opening_b01d_encounters.py APPROVED_ART PKHEX_SNAPSHOT RECEIPT")
    main(*map(Path,sys.argv[1:]))
