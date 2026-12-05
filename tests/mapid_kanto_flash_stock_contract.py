"""Check three pinned public Decades inputs; stock bytes are never an artifact."""
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from scripts.mapid_windows.kanto_flash_machine import OUTPUT, fields, records, stage
from server.ruby_marshal import loads


PIN = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
SOURCE = "https://raw.githubusercontent.com/HazyCrazy/Pokemon-Decades/" + PIN + "/"
BLOBS = {
    "PBS/items.txt": (219309, "60a775df6b53c673a63b01bf662e86c27c91504e"),
    "PBS/pokemon.txt": (2029355, "039f1ec8e19aa0cd3328793ffeaf83a68ca9baef"),
    "Data/items.dat": (284663, "a95f40c9ae7e7b6616d2b2de181946a4f46fa42c"),
}


def read_native(relative, spec):
    length, sha = spec
    with urlopen(SOURCE + relative, timeout=30) as response:
        if response.geturl() != SOURCE + relative:
            raise ValueError("Unexpected redirect from pinned Decades source.")
        data = response.read(length + 1)
    wire_sha = sha1(f"blob {len(data)}\0".encode("ascii") + data, usedforsecurity=False).hexdigest()
    if len(data) != length or wire_sha != sha:
        raise ValueError(f"Decades blob differs: {relative}.")
    return data


def run():
    source = {relative: read_native(relative, spec) for relative, spec in BLOBS.items()}
    items = loads(source["Data/items.dat"])
    for key, move, kind in (("HM05","WATERFALL",4),("TM70","FLASH",5)):
        row = items[key]
        expected = {"@move":move, "@field_use":kind, "@pocket":9}
        if row.name != "GameData::Item" or any(
            type(row.attrs.get(k)) is not type(v) or row.attrs[k] != v for k, v in expected.items()
        ):
            raise ValueError(f"Authentic compiled stock {key} differs: "
                             f"{[(k, row.attrs.get(k)) for k in expected]}")
    with TemporaryDirectory(prefix="mapid-kanto-flash-official-") as folder:
        root = Path(folder)
        for path, raw in source.items():
            dest = root / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
        if stage(root) != 9:
            raise ValueError("Pinned live machine pocket differs.")
        out = root / "PBS" / OUTPUT
        (_key, _, _, body), = records(out.read_bytes(), {"HMFLASH"})
        if fields(body, {"Pocket","Move","FieldUse","Consumable"}) != {
            "Pocket":"9","Move":"FLASH","FieldUse":"HM","Consumable":"false"
        }:
            raise ValueError("Stage did not produce the requested native item metadata.")
        if any((root / path).read_bytes() != value for path, value in source.items()):
            raise ValueError("Staging unexpectedly rewrote an authentic stock input.")
    print("MAPID_KANTO_FLASH_PINNED_SOURCE_OK pocket=9 stock_hm05=WATERFALL/4 stock_tm70=FLASH/5 "
          "generated=HMFLASH/FLASH/reusable voltorb_native=1 stock_inputs_unchanged=3")


if __name__ == "__main__":
    run()
