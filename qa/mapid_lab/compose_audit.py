"""Read-only W05a plan from pinned Kanto and Johto physical samples."""
import base64
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import sys

from urllib.request import Request, urlopen

from baseline import DONOR, DONOR_SHA, api
from projection import Projection, Source, export_map_index, map_file
from registry import empty, reserve, transition
from verify_fixture import loads, text, require

KANTO_ARCHIVE_SHA256 = "48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683"
KANTO_CONTRACT = "ea3aaf9687a4cb08a98235b574dd4e0e39374b1a"
JOHTO_ARCHIVE_SHA256 = "0ec75515960c8ce8a5b415afb6698ceb3ad141448f0196f8659c3bcf6e436db2"
JOHTO_PROOF = "31a498e68c84105b2fe2784149e6e419d0c29248"
KANTO = [(86, "Route 9", "route_9"), (87, "Route 10", "route_10"),
         (88, "Rock Tunnel Pokémon Center", "rock_tunnel_center")]
JOHTO = [(83, "Goldenrod City", "goldenrod"), (113, "Route 34", "route_34")]


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


@lru_cache(maxsize=2)
def exact_stock_blob(blob):
    filename, size = STOCK_CONTROLS[blob]
    url = f"https://raw.githubusercontent.com/{DONOR}/{DONOR_SHA}/Data/{filename}"
    with urlopen(Request(url, headers={"User-Agent": "Blue-MapID-Lab"}), timeout=45) as response:
        raw = response.read(size + 1)
    require(len(raw) == size, "donor stock file length mismatch")
    require(hashlib.sha1(f"blob {size}".encode("ascii") + bytes(1) + raw).hexdigest() == blob,
            "donor Git blob hash mismatch")
    return raw


def binary(blob):
    if blob in STOCK_CONTROLS:
        return exact_stock_blob(blob)
    r = api("git/blobs/" + blob)
    raw = base64.b64decode("".join(r["content"].split()), validate=True)
    require(hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == blob,
            "donor Git blob hash mismatch")
    return raw


# Exact Data tree 7def4fecd4196a4f788b1984805c3de6af1aacf3 at DONOR_SHA.
# Download the two required files from the same upstream commit without its
# rate-limited metadata API. Source blobs and the full map ID inventory are pinned.
STOCK_MAP_RANGES = (
    (1, 1), (22, 22), (32, 33), (42, 43), (48, 48), (76, 275),
)
STOCK_CONTROLS = {
    "6901f5fa54bcb3ee7d4fe98d40b2912185501b30": ("MapInfos.rxdata", 10343),
    "15ecd8990c28b95835d3dbb9a0e62eb25a0dd8cc": ("Tilesets.rxdata", 339391),
}
STOCK_MAPINFOS = "6901f5fa54bcb3ee7d4fe98d40b2912185501b30"
STOCK_TILESETS = "15ecd8990c28b95835d3dbb9a0e62eb25a0dd8cc"


def read_donor():
    info_raw = binary(STOCK_MAPINFOS)
    idx = loads(info_raw)
    exact = {i for first, last in STOCK_MAP_RANGES for i in range(first, last + 1)}
    require(len(idx) == len(exact) == 207 and set(idx) == exact and max(idx) == 275,
            "stock source changed")
    return idx, info_raw, STOCK_TILESETS


def summarize(raw):
    obj = loads(raw)
    require(obj.name == "RPG::Map", "wrong RXDATA class")
    require(obj.attrs["@width"] > 0 and obj.attrs["@height"] > 0 and obj.attrs["@tileset_id"] > 0
            and obj.attrs["@data"].name == "Table", "bad RXDATA dimensions or table")
    transfers, dynamic = [], []
    for id_, event in obj.attrs["@events"].items():
        for page, group in enumerate(event.attrs["@pages"], 1):
            for offset, cmd in enumerate(group.attrs["@list"]):
                code, params = cmd.attrs["@code"], cmd.attrs["@parameters"]
                if code == 201 and params[0] == 0:
                    transfers.append([id_, page, offset, params[1]])
                elif code in (201, 355, 655):
                    dynamic.append([id_, page, offset, code])
    return {"sha256": sha(raw), "width": obj.attrs["@width"], "height": obj.attrs["@height"],
            "tileset": obj.attrs["@tileset_id"], "events": len(obj.attrs["@events"]),
            "direct_transfers": transfers, "dynamic_review": dynamic}


def plan_dry_run(samples, donor_idx):
    state = empty()
    state["quarantine"] = {str(i): "w00:untouched_stock" for i in range(1,max(donor_idx)+1)}
    aliases = []
    for row in samples:
        stable = row["region"] + ":" + row["stable"]
        reserve(state, stable, "w05:source_inventory")
        transition(state, stable, "occupied", "w05:source_digest")
        aliases.append((Source(row["profile"], row["revision"], row["source_id"]), stable))
    p = Projection(state, aliases)
    # Samples from different projects do not share parent trees. The test
    # plan roots these selections; it is not a publishable map index.
    index = export_map_index(p, [(s, map_file(s.id_), 0) for s,_ in aliases])
    require(set(index).isdisjoint(donor_idx), "scratch install would overwrite donor")
    known = {(s.profile,s.id_): p.id_for(s, "map-metadata") for s,_ in aliases}
    for row in samples:
        row["lab_id"] = known[(row["profile"],row["source_id"])]
        row["unmapped_direct"] = [loc for loc in row["direct_transfers"] if (row["profile"],loc[3]) not in known]
    return {"index": index, "registry": state, "samples": samples}


def main(root, archive, johto, johto_archive, receipt, output=None):
    require(archive.stat().st_size == 155411292 and sha(archive.read_bytes()) == KANTO_ARCHIVE_SHA256,
            "Kanto archive differs from pinned source")
    ki = loads((root / "Data/MapInfos.rxdata").read_bytes())
    require(johto_archive.stat().st_size == 8_330_075 and sha(johto_archive.read_bytes()) == JOHTO_ARCHIVE_SHA256,
            "Johto archive differs from pinned author source")
    ji = loads((johto / "Data/MapInfos.rxdata").read_bytes())
    donor_idx, donor_info, tileset_blob = read_donor()
    samples = []
    for rowset, ids, region, revision in ((KANTO,ki,"kanto",KANTO_CONTRACT),(JOHTO,ji,"johto",JOHTO_PROOF)):
        for source_id, expected_name, stable in rowset:
            name = text(ids[source_id].attrs["@name"])
            require(name == expected_name, f"{region} source {source_id} name diverged: {name!r}")
            filename = map_file(source_id)
            raw = ((root if region == "kanto" else johto) / "Data" / filename).read_bytes()
            samples.append({"source_id": source_id, "name": name, "stable": stable, "region": region,
                            "profile": "original_" + region, "revision": revision, **summarize(raw)})
    result = plan_dry_run(samples, donor_idx)
    repeated = plan_dry_run([dict(x) for x in samples], donor_idx)
    require(result == repeated, "composition plan is nondeterministic")
    result.update(marker="MAPID_W05_SOURCE_INVENTORY_OK", donor_maps_untouched=len(donor_idx), johto_archive_sha256=JOHTO_ARCHIVE_SHA256,
                  prior_johto_route_proof=JOHTO_PROOF, kanto_archive_sha256=KANTO_ARCHIVE_SHA256,
                  scope="exact five source maps, read-only planning; no map was installed or played")
    if output is not None:
        from geometry_compose import compose
        import tempfile
        tile_bytes = binary(tileset_blob)
        first = compose({"kanto":root,"johto":johto}, result, donor_info, tile_bytes, output)
        with tempfile.TemporaryDirectory(prefix="mapid_w05_replay_") as tmp:
            replay = compose({"kanto":root,"johto":johto}, result, donor_info, tile_bytes, Path(tmp)/"replay")
        require(first == replay, "real composed output is not byte deterministic")
        result["staged"] = {k:v for k,v in first.items() if k != "contents"}
        result["staged"]["sha256"] = {name:sha(raw) for name,raw in first["contents"].items()}
        result.update(marker="MAPID_W05_GEOMETRY_COMPOSE_OK",
                      scope="five exact terrain files with isolated palettes; story events not imported")
    receipt.write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    print(result["marker"])


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
