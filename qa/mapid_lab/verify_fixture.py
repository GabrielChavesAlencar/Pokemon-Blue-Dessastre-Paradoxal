"""Independent check through the repository's Ruby Marshal importer."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from server.ruby_marshal import loads, text  # noqa: E402
from baseline import canonical_id, collect  # noqa: E402

IDS = (999, 1000, 1001, 5000, 9000, 9999, 10000)


def require(ok, problem):
    if not ok:
        raise ValueError(problem)


def check(fixture):
    data = fixture / "Data"
    entries = list(data.iterdir())
    require(all(p.is_file() and not p.is_symlink() for p in entries), "invalid file in fixture")
    infos = loads((data / "MapInfos.rxdata").read_bytes())
    require(tuple(infos) == IDS, "wrong sparse MapInfos order/IDs")
    ids = [[k, v.attrs["@parent_id"]] for k, v in infos.items()]
    rows = [{"path": p.relative_to(fixture).as_posix(), "type": "blob",
             "sha": hashlib.sha256(p.read_bytes()).hexdigest()} for p in entries]
    _, hashes = collect(rows, ids)
    require(len(entries) == len(IDS) + 1, "unexpected file in fixture")
    links = []
    for i, id_ in enumerate(IDS):
        m = loads((data / f"Map{id_:03d}.rxdata").read_bytes()).attrs
        require([m["@width"], m["@height"], m["@tileset_id"]] == [16, 12, 1], "wrong map metadata")
        require(len(m["@data"].data) == 20 + 16 * 12 * 3 * 2, "wrong Table length")
        expected = {3: [123, ["A", 0]]}
        if i > 0:
            expected[2] = [201, [0, IDS[i-1], 11, 6, 4, 0]]
        if i + 1 < len(IDS):
            expected[1] = [201, [0, IDS[i+1], 3, 6, 6, 0]]
        events = m["@events"]
        require(set(events) == set(expected), "unexpected event ids")
        for j, exp in expected.items():
            cmd, done = [c.attrs for c in events[j].attrs["@pages"][0].attrs["@list"]]
            params = [text(x) if exp[0] == 123 and k == 0 else x
                      for k, x in enumerate(cmd["@parameters"])]
            require([cmd["@code"], params] == exp and done["@code"] == 0, "bad event command")
            if exp[0] == 201:
                links.append([id_, params[1]])
    for invalid in ("Map000.rxdata", "Map01000.rxdata", "Map10001.rxdata"):
        try:
            canonical_id("Data/" + invalid)
        except ValueError:
            continue
        raise ValueError("accepted invalid filename " + invalid)
    return {"ids": IDS, "links": links, "map_sha256": hashes}


if __name__ == "__main__":
    one, two, output = (Path(x) for x in sys.argv[1:])
    result = check(one)
    require(result == check(two), "fixture binary or structure not reproducible")
    result.update(marker="MAPID_W01_FIXTURE_OK",
                  remaining="native terrain, battle, Windows save and load are W02")
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(result["marker"])
