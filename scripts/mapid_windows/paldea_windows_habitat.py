"""Admit the certified South Two prairie only on the exact matching Windows terrain."""
from zipfile import ZipFile
import json
import struct
from scripts.mapid_windows.celadon_windows import check, verified, sha, loads, serialize, PINS
from scripts.mapid_windows.poco_kanto_west_stage import EVENT_CLASSES

ZIP = "84ce33fa18177933bfbf27580068d2de3222e7408873c0d28fe06829d5131bbc"
RUNTIME = "2c937d7aed0c01621dfd74542d130b8fb4acc06e9c1d164446c914295ab0ca80"
MAP = "03018b785fc4bbe34ce9191c4fa2fbe63086b8b8c85d1e7f1760650a5ce64078"


def south_two(game, artifact, projection, canyon=None):
    verified(artifact, ZIP)
    runtime = verified(projection, RUNTIME).decode("utf8")
    # mkxp has no stdlib Digest. The host verifies the source, then the Windows
    # SHA-256 provider rechecks the rebased map at boot.
    runtime = runtime.replace('require "digest"', '')
    name = "Data/Map8013.rxdata"
    path = "Data/Tilesets.rxdata"
    old = loads(verified(game/name, MAP))
    tiles = loads(verified(game/path, PINS["Tilesets.rxdata"]))
    with ZipFile(artifact) as z:
        field = loads(z.read("field-preimage/"+name))
        pre = loads(z.read("preimage/"+name))
        donor = loads(z.read(name))
        before = loads(z.read("preimage/"+path))[37]
        after = loads(z.read(path))[37]
        plan = json.loads(z.read("Data/blue-paldea-habitat/SouthTwo8013.json"))
        check(plan["maps"][0]["map_sha256"] == sha(z.read(name)), "Unbound plan")
        image = "Graphics/Tilesets/PaldeaApprovedGeometry8013.png"
        check((game/image).read_bytes() == z.read("preimage/"+image), "Unverified terrain art")
    check(pre.attrs["@tileset_id"] == donor.attrs["@tileset_id"] == 37, "Unexpected palette")
    pre.attrs["@tileset_id"] = donor.attrs["@tileset_id"] = 223
    before.attrs["@id"] = after.attrs["@id"] = 223
    check(old == pre and tiles[223] == before, "Windows preimage mismatch")
    check({k for k in old.attrs if old.attrs[k] != donor.attrs[k]} == {"@data"}, "Non-terrain edits")
    check({k for k in before.attrs if before.attrs[k] != after.attrs[k]} ==
          {"@terrain_tags","@priorities","@passages"}, "Unexpected palette changes")
    cells = set()
    for i,(a,b) in enumerate(zip(struct.iter_unpack("<H",field.attrs["@data"].data[20:]),
                                  struct.iter_unpack("<H",donor.attrs["@data"].data[20:]),strict=True)):
        if a != b:
            check(a[0] == 385 and b[0] == 386, "Wrong ground")
            cells.add((i%69, (i//69)%52))
    meta = plan["maps"][0]
    check(len(cells) == 36 and cells == set(map(tuple,meta["habitats"][0]["cells"])) and
          not cells.intersection(map(tuple,meta["reserved"])), "Unverified coordinates")
    check(not any((e.attrs["@x"],e.attrs["@y"]) in cells for e in old.attrs["@events"].values()),
          "Habitat covers an event")
    tiles[223] = after
    output = {name:serialize(donor,EVENT_CLASSES), path:serialize(tiles)}
    check(loads(output[name]) == donor and loads(output[path]) == tiles,"Marshal round trip failed")
    if canyon is not None:
        key,raw,three = south_three(game,canyon,tiles)
        output[key] = raw
        output[path] = serialize(tiles)
        plan["maps"].append(three)
    meta["map_sha256"] = sha(output[name])
    script = runtime + "\nMAPID_HABITATS = " + json.dumps(plan).replace('": ', '"=>') + "\n"
    output["Data/MapIDHabitat.rb"] = script.encode("utf8")
    return output

THREE_ZIP = "d76817859243726957b0e5f49ad4bb79b207aefe09eaf13fb7f33848cc20d4f1"
THREE_MAP = "b0a2d0f938b90b1e91f602ddb62ec448cde90526a8ca2f2607baa47259431735"


def south_three(game, artifact, tiles):
    """Import the approved west canyon floor only. The den requires its own story."""
    verified(artifact, THREE_ZIP)
    name = "Data/Map8014.rxdata"
    old = loads(verified(game/name, THREE_MAP))
    with ZipFile(artifact) as z:
        image = "Graphics/Tilesets/PaldeaApprovedGeometry8014.png"
        check((game/image).read_bytes() == z.read("preimage/"+image), "Canyon art mismatch")
        before = loads(z.read("preimage/Data/Tilesets.rxdata"))[38]
        after = loads(z.read("Data/Tilesets.rxdata"))[38]
        pre = loads(z.read("preimage/"+name))
        donor = loads(z.read(name))
        meta, = json.loads(z.read("Data/blue-paldea-habitat/SouthThree8014.json"))["maps"]
        check(meta["map_sha256"] == sha(z.read(name)), "Canyon digest")
    check(meta["shape"] == [136,48] and meta["map_id"] == 8014 and
          old.attrs["@width"] == 68 and old.attrs["@height"] == 48 and
          old.attrs["@tileset_id"] == 224, "Canyon shape")
    before.attrs["@id"] = after.attrs["@id"] = 224
    check(tiles[224] == before and {k for k in before.attrs if before.attrs[k] != after.attrs[k]} ==
          {"@terrain_tags","@priorities","@passages"}, "Canyon palette")
    cells = set(map(tuple,meta["habitats"][0]["cells"]))
    check(len(cells)==9 and all(x<68 for x,y in cells), "Canyon cells")
    meta["reserved"] = [[x,y] for x,y in meta["reserved"] if x<68]
    check(not cells.intersection(map(tuple,meta["reserved"])) and
          not any((e.attrs["@x"],e.attrs["@y"]) in cells for e in old.attrs["@events"].values()),
          "Protected canyon position")
    data = bytearray(old.attrs["@data"].data)
    ground = set()
    changed = set()
    for layer in range(3):
        for y in range(48):
            for x in range(68):
                i = 20 + 2*(x+68*(y+48*layer))
                j = 20 + 2*(x+136*(y+48*layer))
                a = struct.unpack_from("<H",data,i)[0]
                b,c = (struct.unpack_from("<H",m.attrs["@data"].data,j)[0] for m in (pre,donor))
                if c in (385,386) and layer==0:
                    ground.add((x,y))
                if a == b == c:
                    continue
                check(layer==0 and a==384 and b==385 and c in (385,386), "Unrelated canyon edit")
                struct.pack_into("<H",data,i,c)
                if c==386:
                    changed.add((x,y))
    check(cells==changed, "Rocky terrain mismatch")
    reachable = {(2,25)}
    todo = list(reachable)
    while todo:
        x,y = todo.pop()
        for step in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if step in ground and step not in reachable:
                todo.append(step)
                reachable.add(step)
    check(cells <= reachable, "Canyon has no path from entrance")
    old.attrs["@data"].data = bytes(data)
    raw = serialize(old,EVENT_CLASSES)
    check(loads(raw)==old, "Canyon marshal")
    tiles[224] = after
    meta.update(shape=[68,48],map_sha256=sha(raw))
    return name,raw,meta
