"""JR01: inert provenance and allocation for the first two Johto Lab maps."""
from copy import deepcopy
import json
from pathlib import Path
import sys

from compose_audit import JOHTO, JOHTO_ARCHIVE_SHA256, JOHTO_PROOF, sha, summarize
from projection import Projection, Source, export_map_index, map_file
from registry import BLOCKS, RegistryError, audit_transition, parse, transition
from verify_fixture import loads, require, text

ROOT = Path(__file__).resolve().parents[2]
MARKER = "MAPID_JOHTO_JR01_AUTHOR_PAIR_AND_SCOPE_OK"


def main(donor, archive, receipt):
    require(not receipt.exists(), "refuse to overwrite JR01 receipt")
    require(archive.stat().st_size == 8_330_075 and sha(archive.read_bytes()) == JOHTO_ARCHIVE_SHA256,
            "author 7z digest mismatch")
    data = donor / "Data"
    names = {"MapInfos.rxdata", "Map083.rxdata", "Map113.rxdata"}
    require({p.name for p in data.iterdir()} == names and
            all((data / name).is_file() and not (data / name).is_symlink() for name in names),
            "expect only three inert RXDATA inputs")
    source = json.loads((ROOT / "data/regions/johto-source.json").read_text(encoding="utf-8"))
    require(set(map(int, source["maps"])) == set(range(79,153)) and
            source["source"]["archive_sha256"] != JOHTO_ARCHIVE_SHA256,
            "separate source catalog changed; review its provenance")
    kanto = json.loads((ROOT / "qa/mapid_lab/kanto_remap_candidate.json").read_text(encoding="utf-8"))
    kanto_ids = {v["candidate_id"] for v in kanto["maps"].values()}
    kanto_ids.update(v["candidate_id"] for group in kanto["supplements"].values() for v in group["maps"].values())
    require(len(kanto_ids) == 182 and max(kanto_ids) < 1000 and BLOCKS["johto"] == (1000,1999),
            "scope or Kanto overlap changed")
    base = parse((ROOT / "qa/mapid_lab/extended_registry.json").read_bytes())
    proof = deepcopy(base)
    index = loads((data / "MapInfos.rxdata").read_bytes())
    aliases, rows = [], []
    for (old, label, stable), expected in zip(JOHTO, (1000,1001), strict=True):
        key = "johto:" + stable
        require(text(index[old].attrs["@name"]) == label, "author map name changed")
        record = proof["maps"][key]
        require(record["id"] == expected and (record["state"] == "reserved" or
                (record["state"] == "occupied" and record["evidence"] == "jr02:windows-native-46872090203")),
                "unexpected lab reservation or exact pilot proof")
        raw = (data / map_file(old)).read_bytes()
        details = summarize(raw)
        require(details["events"] == 0 and not details["direct_transfers"] and not details["dynamic_review"],
                "additional authored actions require typed audit")
        if record["state"] == "reserved":
            transition(proof, key, "occupied", "jr01:verified_terrain:" + details["sha256"])
        identity = Source("original_johto", JOHTO_PROOF, old)
        aliases.append((identity,key))
        rows.append({"key":key,"source_id":old,"target_id":expected,**details})
    audit_transition(base,proof)
    plan = Projection(proof,aliases)
    files = export_map_index(plan,[(s,map_file(s.id_),0) for s,_ in aliases])
    require(set(files) == {1000,1001} and set(files).isdisjoint(kanto_ids), "bad candidate index")
    for profile, revision, old in [("original_johto",JOHTO_PROOF,604),
                                  ("legacy_johto","0"*40,604),("original_kanto",JOHTO_PROOF,83)]:
        try:
            plan.id_for(Source(profile,revision,old),"map-metadata")
        except RegistryError:
            continue
        raise ValueError("resolved unknown legacy ownership")
    result = {"marker":MARKER,"author_sha256":JOHTO_ARCHIVE_SHA256,"maps":rows,"candidate_index":files,
              "separate_inventories":{"catalog_terrain":74,"private_staged":82,"legacy_preview":100},
              "kanto_unchanged":182,"applied":False,"legacy_aliases":[]}
    with receipt.open("x",encoding="utf-8") as out:
        json.dump(result,out,indent=2,sort_keys=True)
        out.write("\n")
    print(MARKER)


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
