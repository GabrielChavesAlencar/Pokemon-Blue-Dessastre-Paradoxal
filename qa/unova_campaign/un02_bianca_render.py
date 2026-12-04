"""Materialize the UN02 interior and render a source preview; never mount a map."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from struct import iter_unpack

from PIL import Image
from source_inventory import ROOT, loads, require
from un02_bianca_house_draft import FRLG_PINS, WIDTH, HEIGHT, materialize_from_fr_lg
from un02_bianca_access import facade

ARCHIVE_BYTES = 155411292
FRLG_ROOT = "Essentials FRLG"
SIZES = {"Data/Map007.rxdata":11087,"Data/Tilesets.rxdata":138751,
         "Graphics/Tilesets/Interior general.png":134214}

def render(archive, out, seven):
    package = json.loads((ROOT / "data/regions/kanto-source.json").read_bytes())
    require(archive.is_file() and archive.stat().st_size == ARCHIVE_BYTES, "FRLG source archive unexpected size")
    with archive.open("rb") as handle:
        require(hashlib.file_digest(handle,"sha256").hexdigest() == package["sha256"], "FRLG archive hash mismatch")
    with tempfile.TemporaryDirectory(prefix="un02-frlg-") as folder:
        subprocess.run([seven,"x",str(archive),f"-o{folder}","-y","-bd","-bso0","-bsp0",
                        *(f"{FRLG_ROOT}/{p}" for p in FRLG_PINS)],check=True)
        paths = {p:Path(folder)/FRLG_ROOT/p for p in FRLG_PINS}
        for p,f in paths.items():
            require(f.is_file() and f.stat().st_size == SIZES[p], "pinned FRLG member missing: " + p)
        raw = materialize_from_fr_lg(lambda p:paths[p].read_bytes())
        interior = loads(raw)
        require(interior.name == "RPG::Map" and not interior.attrs["@events"], "interior materialization not isolated")
        require((interior.attrs["@width"],interior.attrs["@height"]) == (WIDTH,HEIGHT), "interior dimensions changed")
        geometry = [v for v, in iter_unpack("<H",interior.attrs["@data"].data[20:])]
        sheet = Image.open(paths["Graphics/Tilesets/Interior general.png"]).convert("RGBA")
        frame = Image.new("RGBA",(WIDTH*32,HEIGHT*32),(24,24,32,255))
        for i, tile in enumerate(geometry):
            if tile == 0:
                continue
            tile -= 384
            sx,sy = tile%8*32,tile//8*32
            art = sheet.crop((sx,sy,sx+32,sy+32))
            require(art.getbbox() is not None, f"empty sprite in tile {tile+384}")
            xy = ((i%WIDTH)*32,((i//WIDTH)%HEIGHT)*32)
            frame.alpha_composite(art,xy)
        route = facade()
        out.parent.mkdir(parents=True, exist_ok=True)
        frame.convert("RGB").save(out)
        return {"interior_rxdata_sha256":hashlib.sha256(raw).hexdigest(),"frame":frame.size,
                "preview_sha256":hashlib.sha256(out.read_bytes()).hexdigest(),
                "native_execution":False,"source_approach":route}

if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("out",type=Path)
    cli.add_argument("--seven",default="7z")
    ns=cli.parse_args()
    print("UNOVA_UN02_FRLG_HOUSE_RENDERED_AND_APPROACH_VERIFIED_SOURCE_ONLY",
          json.dumps(render(ns.archive.resolve(),ns.out,ns.seven),sort_keys=True))
