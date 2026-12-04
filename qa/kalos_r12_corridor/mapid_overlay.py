"""Produce a detached R12 MapID delta; never modify or install its parent."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat

from kalos_opening_bundle import read_sheet
from server.ruby_marshal import loads, text
from qa.kalos_r12_corridor import prepare as recipe

PARENT_REVISION = "b6315916340adb316231dd5329596bcc50d4bfe5"
# From MAPID_SETUP_RUNTIME_TRANSACTION_OK in job 144745255073, run 47244814393.
PARENT_MANIFEST_PIN = "399d194e9e66d12b1662dee6b5a911bdb338eedfa6945f06fdda86b9bf76e376"
DEPLOYMENT_SCHEMA = "blue-mapid-lab-deployment-v1"
MAP_FILE = re.compile(r"Data/Map([0-9]+)\.rxdata\Z")
IS_HEX = re.compile(r"[0-9a-f]{64}\Z")
need = recipe.require
stock = recipe.stock


def plain(path):
    need(path.is_absolute() and ".." not in path.parts, "Noncanonical input or output path")
    for node in (*reversed(path.parents), path):
        flags = getattr(node.lstat(), "st_file_attributes", 0)
        need(not node.is_symlink() and not (flags & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)),
             "Redirected source or output path")
    return path


class Parent:
    """Verify only the enumerated read-only inputs, not all installed files."""
    def __init__(self, folder, *, pin=PARENT_MANIFEST_PIN, revision=PARENT_REVISION, count=990):
        self.folder = plain(folder.absolute())
        need(self.folder.is_dir() and self.folder.name == revision and
             {p.name for p in self.folder.iterdir()} == {"manifest.json", "runtime"},
             "Expected a fresh detached copy of versions/<approved revision>")
        self.root = plain(self.folder / "runtime")
        self.manifest_pin = pin
        raw = stock.read(self.folder, "manifest.json")
        need(IS_HEX.fullmatch(pin) and sha256(raw).hexdigest() == pin, "Wrong external runtime manifest pin")
        data = json.loads(raw)
        canonical = (json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n").encode()
        need(type(data) is dict and set(data) == {"schema", "revision", "files"} and data["revision"] == revision
             and data["schema"] == DEPLOYMENT_SCHEMA and type(data["files"]) is dict and canonical == raw,
             "Wrong runtime manifest schema")
        self.files = data["files"]
        self.verified = {}
        self.revision = revision
        self.index = loads(self.read("Data/MapInfos.rxdata"))
        declared = {name for name in self.files if MAP_FILE.fullmatch(name)}
        physical = {f"Data/{name.name}" for name in plain(self.root / "Data").iterdir()
                    if MAP_FILE.fullmatch(f"Data/{name.name}")}
        need(type(self.index) is dict and len(self.index) == count and
             {f"Data/Map{mid:03d}.rxdata" for mid in self.index} == declared == physical,
             "Runtime map index/files inventory changed")
        need("Game.exe" in self.files, "Parent runtime manifest lacks Game.exe")

    def read(self, relative):
        row = self.files.get(relative)
        need(type(row) is dict and set(row) == {"size", "sha256"} and type(row["size"]) is int and
             isinstance(row["sha256"], str) and IS_HEX.fullmatch(row["sha256"]), "Unattested input " + relative)
        raw = stock.read(self.root, relative)
        need(len(raw) == row["size"] and sha256(raw).hexdigest() == row["sha256"],
             "Parent input does not match external manifest: " + relative)
        self.verified[relative] = row["sha256"]
        return raw


def selected_maps(parent):
    old = {}
    for symbol, number in recipe.IDS.items():
        info = parent.index.get(number)
        need(info is not None and info.name == "RPG::MapInfo" and text(info.attrs["@name"]) == symbol,
             "Parent candidate does not own map " + symbol)
        name = f"Data/Map{number:03d}.rxdata"
        obj = loads(parent.read(name))
        need(obj.name == "RPG::Map" and obj.attrs["@events"] == {} and obj.attrs["@encounter_list"] == [],
             "Refuse to replace existing gameplay at " + name)
        old[name] = obj
    return old


def event_only_delta(parent, replacements, original):
    expected = set(original)
    need(set(replacements) == expected, "Detached corridor map scope changed")
    delta = {}
    for path, old in original.items():
        obj = loads(replacements[path])
        need(obj.name == old.name and bool(obj.attrs["@events"]) and
             {k: v for k, v in obj.attrs.items() if k != "@events"} ==
             {k: v for k, v in old.attrs.items() if k != "@events"},
             "Authored overlay would alter parent terrain, palette or settings: " + path)
        data = stock.serialize(obj, stock.EVENT_CLASSES)
        need(loads(data) == obj, "Native map did not survive Marshal round trip: " + path)
        delta[path] = data
    report = {
        "schema": 1, "status": "DETACHED_EVENT_DELTA_NOT_INSTALLED",
        "parent_revision": parent.revision, "parent_manifest_sha256": parent.manifest_pin,
        "parent_verified_file_sha256": parent.verified,
        "delta": {k: {"supersedes": parent.files[k]["sha256"], "sha256": sha256(v).hexdigest()}
                  for k, v in delta.items()},
    }
    return delta, report


def make_delta(parent, extracted_donor):
    old = selected_maps(parent)
    used_ids = {value.attrs["@tileset_id"] for value in old.values()}
    need(len(used_ids) == 1, "Four parent tileset slots no longer match")
    palette_id = next(iter(used_ids))
    installed = loads(parent.read("Data/Tilesets.rxdata"))
    selected = installed[palette_id]
    need(selected.name == "RPG::Tileset" and text(selected.attrs["@tileset_name"]) == "QA_Kalos_Win_Outside",
         "Parent does not use the approved Kalos outdoor palette")
    verified = {name: stock.read(extracted_donor, name) for name in stock.SOURCE["author_files"]}
    for name, contents in verified.items():
        need(stock.SOURCE["author_files"][name] == [len(contents), stock.sha(contents)],
             "Wrong official donor input: " + name)
    actual = loads(verified["Data/Tilesets.rxdata"])
    reference = read_sheet(extracted_donor, {"5": 5}, actual,
                           {"sheet_role": "Outside", "kanto_map_role": "5"})
    _, _, packed = stock.palettes(extracted_donor, [])
    approved = loads(packed)[0]
    stable_attrs = lambda o: {name: v for name, v in o.attrs.items() if name not in ("@id", "@name")}
    need(stable_attrs(selected) == stable_attrs(approved), "Parent outdoor palette differs from verified donor clone")
    for prop, subdir in (("@tileset_name", "Tilesets"), ("@autotile_names", "Autotiles")):
        values = selected.attrs[prop]
        for item in values if isinstance(values, list) else (values,):
            if not item:
                continue
            name = text(item)
            need(name.startswith("QA_Kalos_Win_"), "Unexpected externally named graphic")
            tail = name.removeprefix("QA_Kalos_Win_")
            need(parent.read(f"Graphics/{subdir}/{name}.png") == verified[f"Graphics/{subdir}/{tail}.png"],
                 "Parent palette image does not match the original source")
    parent.read("Data/Scripts.rxdata")
    sheet = (palette_id, *reference[1:])
    maps, plan = recipe.compose(parent.root, installed, sheet,
                                lambda _, path: parent.read(path), lab_terrain=True)
    delta, info = event_only_delta(parent, {f"Data/{name}": raw for name, raw in maps.items()}, old)
    info["authored_plan"] = plan
    return delta, info


def export(parent_folder, extracted_donor, output):
    destination = output.absolute()
    need(not os.path.lexists(destination), "Use a new disposable output directory")
    parent = Parent(parent_folder)
    donor = plain(extracted_donor.absolute())
    plain(destination.parent)
    need(all(not destination.is_relative_to(source) and not source.is_relative_to(destination)
             for source in (parent.folder, donor)), "Output must not overlap either input")
    delta, plan = make_delta(parent, donor)
    destination.mkdir()
    (destination / "maps").mkdir()
    for path, data in delta.items():
        with (destination / "maps" / Path(path).name).open("xb") as stream:
            stream.write(data)
    with (destination / "r12-mapid-event-delta.json").open("x", encoding="utf-8") as stream:
        json.dump(plan, stream, indent=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("parent_folder", "extracted_donor", "output"):
        parser.add_argument(name, type=Path)
    export(**vars(parser.parse_args()))
