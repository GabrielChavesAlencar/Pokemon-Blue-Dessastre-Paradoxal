"""Exercise real RXDATA rewrite against the Ruby engine shape and the Studio reader."""
import csv
from copy import deepcopy
import hashlib
import io
import json
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile

from projection import Projection, Source, export_map_index, map_file
from registry import empty, reserve, transition
from verify_fixture import IDS, check, loads, require

OWNERS = ("kanto", "johto", "hoenn", "sinnoh", "unova", "kalos", "base")
REV = "a7198448983ddae7128b633e9d8094abf1a0993b"
PROFILE = "w01_lab"
HERE = Path(__file__).resolve().parent


def serial_csv(rows):
    out = io.StringIO()
    csv.writer(out, lineterminator="\n").writerows(rows)
    return out.getvalue()


def main(destination, native_bundle=None):
    with tempfile.TemporaryDirectory(prefix="mapid-w04-rxdata-") as working:
        src, dst = Path(working) / "src", Path(working) / "dst"
        subprocess.run(["ruby", HERE / "fixture.rb", src], check=True)
        original = check(src)
        state = empty()
        if native_bundle is not None:
            # Keep the pinned donor's whole legacy low-ID span out of the
            # synthetic lab allocation; the first Kanto candidate becomes 276.
            state["quarantine"] = {str(n): "w00:stock_low_range" for n in range(1,276)}
        pairs = []
        for source_id, owner in zip(IDS, OWNERS, strict=True):
            key = f"{owner}:fixture"
            reserve(state, key, "w01:fixture")
            transition(state, key, "occupied", "w01:bytes_verified")
            pairs.append((Source(PROFILE, REV, source_id), key))
        plan = Projection(state, pairs)
        mapping = {s.id_: plan.id_for(s, "map-metadata") for s, _ in pairs}
        wire = Path(working) / "mapping.txt"
        wire.write_text(serial_csv(mapping.items()), encoding="ascii")
        subprocess.run(["ruby", HERE / "rekey_fixture.rb", src, dst, wire], check=True)
        invalid = Path(working) / "bad-wire.txt"
        invalid_map = dict(mapping)
        invalid_map[1000] = invalid_map[999]
        invalid.write_text(serial_csv(invalid_map.items()), encoding="ascii")
        rejected = Path(working) / "rejected"
        result = subprocess.run(["ruby", HERE / "rekey_fixture.rb", src, rejected, invalid],
                                capture_output=True, check=False)
        require(result.returncode != 0 and b"unmapped or duplicate ID" in result.stderr and not rejected.exists(),
                "duplicate output must abort before touching destination")
        require(check(src) == original, "source game/fixture changed")
        # Check runtime index using independent Studio loader, all attributes
        # byte-equivalent except MapInfo parent and event command destination.
        src_info = loads((src / "Data/MapInfos.rxdata").read_bytes())
        dst_info = loads((dst / "Data/MapInfos.rxdata").read_bytes())
        manifest = export_map_index(plan, [(s, map_file(s.id_), src_info[s.id_].attrs["@parent_id"])
                                           for s, _ in pairs])
        require(set(dst_info) == set(manifest), "Studio read wrong keys after projection")
        for source, target in mapping.items():
            info = deepcopy(src_info[source])
            info.attrs["@parent_id"] = manifest[target]["parent_id"]
            require(info == dst_info[target], "map metadata changed outside parent reference")
            x = loads((src / "Data" / map_file(source)).read_bytes())
            y = loads((dst / "Data" / map_file(target)).read_bytes())
            for event in x.attrs["@events"].values():
                for page in event.attrs["@pages"]:
                    for cmd in page.attrs["@list"]:
                        if cmd.attrs["@code"] == 201:
                            cmd.attrs["@parameters"] = plan.reference({
                                "role": "event-transfer", "profile": PROFILE, "revision": REV,
                                "value": cmd.attrs["@parameters"]})
            require(x == y, "terrain, non-transfer event, coordinate or transfer target mismatches")
        connection = plan.reference({"role": "connection", "profile": PROFILE, "revision": REV,
                                     "value": [999, "E", 0, 1000, "W", 0]})
        pbs_output = serial_csv([connection])
        require(next(csv.reader(io.StringIO(pbs_output))) == [str(mapping[999]),"E","0","1000","W","0"],
                "wrong PBS output")
        payload = {"marker":"MAPID_W04_RXDATA_ROUNDTRIP_OK",
                   "scope":"authored fixture: real RXDATA and typed PBS export, not runtime compilers",
                   "old_revision": REV, "mapping": mapping, "mapinfos": manifest,
                   "pbs_connection": pbs_output,
                   "output_sha256": {f.name: hashlib.sha256(f.read_bytes()).hexdigest()
                                     for f in sorted((dst / "Data").iterdir())}}
        if native_bundle is not None:
            native_bundle.mkdir()
            shutil.copytree(dst / "Data", native_bundle / "Data")
            (native_bundle / "connections.txt").write_text(pbs_output, encoding="ascii")
        destination.write_text(json.dumps(payload, indent=2) + "\n")
        print(payload["marker"])


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) == 3 else None)
