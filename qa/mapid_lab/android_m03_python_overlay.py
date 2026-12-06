"""Construct only the seven clean-room M03 fixtures without host Ruby."""
import argparse
import hashlib
from pathlib import Path
import struct
from tempfile import TemporaryDirectory

from compose_android_m03_boot_probe import git
from verify_android_pilot_overlay import IDS, digest, plain, read_index, require, verify
from server.ruby_marshal import Reader, RubyData, RubyObject, dumps_simple, integer, loads
from windows_boot import DONOR

MAPINFO_BLOB = "6901f5fa54bcb3ee7d4fe98d40b2912185501b30"
TILESET_BLOB = "15ecd8990c28b95835d3dbb9a0e62eb25a0dd8cc"
MAGIC = bytes((4, 8))


def pinned_blob(path, sha):
    raw = plain(path).read_bytes()
    require(hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest() == sha,
            f"unexpected stock blob: {path.name}")
    return raw


def symbol(value):
    raw = value.encode("ascii")
    return b":" + integer(len(raw)) + raw


def marshal(value):
    # Emit inline symbols and no backreferences. Values are exclusively our fixtures.
    if isinstance(value, RubyObject):
        return b"o" + symbol(value.name) + integer(len(value.attrs)) + b"".join(
            symbol(k) + marshal(v) for k, v in value.attrs.items())
    if isinstance(value, RubyData):
        return b"u" + symbol(value.name) + integer(len(value.data)) + value.data
    if isinstance(value, dict):
        return b"{" + integer(len(value)) + b"".join(
            marshal(k) + marshal(v) for k, v in value.items())
    if isinstance(value, list):
        return b"[" + integer(len(value)) + b"".join(map(marshal, value))
    return dumps_simple(value)[2:]


def obj(class_name, /, **attrs):
    return RubyObject("RPG::" + class_name, {"@" + k: v for k, v in attrs.items()})


def command(code, *args):
    return obj("EventCommand", code=code, indent=0, parameters=list(args))


def event(i, x, y, cmd, name):
    condition = obj("Event::Page::Condition", switch1_valid=False, switch2_valid=False,
                    variable_valid=False, self_switch_valid=False, switch1_id=1,
                    switch2_id=1, variable_id=1, variable_value=0, self_switch_ch="A")
    graphic = obj("Event::Page::Graphic", tile_id=0, character_name="Object_Cut",
                  character_hue=0, direction=2, pattern=0, opacity=255, blend_type=0)
    route = obj("MoveRoute", repeat=True, skippable=False,
                list=[obj("MoveCommand", code=0, parameters=[])])
    page = obj("Event::Page", condition=condition, graphic=graphic, move_type=0,
               move_speed=3, move_frequency=3, move_route=route, walk_anime=True,
               step_anime=False, direction_fix=True, through=False, always_on_top=False,
               trigger=0, list=[cmd, command(0)])
    return obj("Event", id=i, name=name, x=x, y=y, pages=[page])


def fixture(i, ident):
    events = {3: event(3, 5, 5, command(123, "A", 0), "Lab self-switch")}
    if i + 1 < len(IDS):
        events[1] = event(1, 12, 6, command(201, 0, IDS[i+1], 3, 6, 6, 0), "Lab next")
    if i:
        events[2] = event(2, 2, 6, command(201, 0, IDS[i-1], 11, 6, 4, 0), "Lab return")
    grid = struct.pack("<5I", 3, 16, 12, 3, 576) + struct.pack("<H", 384)*192 + bytes(768)
    row = obj("MapInfo", name=f"Lab {ident}", parent_id=IDS[0] if i else 0,
              order=i+1, expanded=False, scroll_x=0, scroll_y=0)
    terrain = obj("Map", tileset_id=27, width=16, height=12, autoplay_bgm=False,
                  autoplay_bgs=False, encounter_list=[], encounter_step=30,
                  data=RubyData("Table", grid), events=events)
    return row, terrain


def tile_value(palette, key):
    t = palette.attrs["@" + key]
    require(isinstance(t, RubyData) and t.name == "Table", "invalid stock tile property")
    dim, w, h, z, count = struct.unpack_from("<5I", t.data)
    require(1 <= dim <= 3 and count == w*h*z and count > 384 and
            len(t.data) == 20+count*2, "invalid stock tile table")
    return struct.unpack_from("<H", t.data, 20+384*2)[0]


def build(donor, target, scratch, oracle=None):
    require(donor.is_absolute() and scratch.is_absolute() and target.is_absolute(),
            "use absolute paths")
    require(donor.resolve(strict=True) == donor and scratch.resolve(strict=True) == scratch
            and target.parent == scratch and target.name == "blue-mapid-m03-overlay-python"
            and not target.exists() and not target.is_symlink()
            and donor not in scratch.parents and scratch not in donor.parents and donor != scratch,
            "refusing unsafe output location")
    require(git(donor, "rev-parse", "HEAD").decode().strip() == DONOR
            and not git(donor, "status", "--porcelain"), "source must be clean and pinned")
    data = donor / "Data"
    require(data.resolve(strict=True) == data, "linked donor Data refused")
    raw = pinned_blob(data / "MapInfos.rxdata", MAPINFO_BLOB)
    before = read_index(raw)
    header = Reader(raw)
    require(header.take(1) == b"{" and header.count() == len(before)
            and not set(IDS).intersection(before), "unexpected stock index structure")
    palette = loads(pinned_blob(data / "Tilesets.rxdata", TILESET_BLOB))[27]
    require(tile_value(palette, "passages") & 15 == 0 and tile_value(palette, "priorities") == 0
            and tile_value(palette, "terrain_tags") == 0, "stock floor changed")
    plain(donor / "Graphics/Characters/Object_Cut.png")
    with TemporaryDirectory(prefix="m03-python-", dir=scratch) as tmp:
        stage = Path(tmp) / "overlay"
        out = stage / "Data"
        out.mkdir(parents=True)
        rows = {}
        for i, ident in enumerate(IDS):
            rows[ident], terrain = fixture(i, ident)
            (out / f"Map{ident:03d}.rxdata").write_bytes(MAGIC + marshal(terrain))
        merged = MAGIC + b"{" + integer(len(before)+len(rows)) + raw[header.i:] + b"".join(
            marshal(k) + marshal(v) for k, v in rows.items())
        require(list(read_index(merged)) == list(before) + list(IDS), "unexpected merged ID order")
        (out / "MapInfos.rxdata").write_bytes(merged)
        proof = verify(donor, stage, digest(raw))
        if oracle is not None:
            for f in sorted(out.iterdir()):
                other = plain(oracle / "Data" / f.name)
                require(loads(f.read_bytes()) == loads(other.read_bytes()), f"Ruby oracle mismatch: {f.name}")
        require(not target.exists() and not target.is_symlink(), "output appeared during staging")
        stage.rename(target)
    return proof


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("donor", "target", "scratch"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--ruby-oracle", type=Path)
    args = parser.parse_args()
    proof = build(args.donor, args.target, args.scratch, args.ruby_oracle)
    print("MAPID_M03_PYTHON_OVERLAY_OK", "maps=" + str(proof["map_count"]),
          "transfers=" + str(proof["transfer_count"]),
          "ruby_oracle=" + str(args.ruby_oracle is not None).lower(), "native=false")
