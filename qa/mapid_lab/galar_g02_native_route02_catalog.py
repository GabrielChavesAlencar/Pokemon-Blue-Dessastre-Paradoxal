"""Hosted Game.exe proof of the isolated Galar native trainer/item catalog.

Keep the already verified six-map traverse and cold save witness unchanged.
No field battle, gift, native recolor or installer is enabled by this proof.
"""
import json
import os
from pathlib import Path
import sys
import galar_g02_windows_native_magnolia as stage

ROOT=stage.ROOT
check=stage.check
z=stage.z
CASE=ROOT/"qa/mapid_lab/galar_g02_native_route02_catalog.rb"
DATA=ROOT/"approved_galar_r02_catalog"
DATA_REV="30198f18fc49129fd3b3fcf33c0832e648119150"
MARKER="MAPID_GALAR_R02_GAME_EXE_CATALOG_OK"
OLD_ASSEMBLE=stage.assemble
OLD_OVERLAY=stage.overlay

def assemble(path):
    raw=OLD_ASSEMBLE(path).decode("utf8")
    raw=z.once(raw,"      Compiler.compile_trainer_types(*ty)\n      Compiler.compile_trainers(*teams)",
              "      BlueGalarG02NativeCatalog.compile!")
    raw=z.once(raw,"    c,dex=BlueGalarG02NativeSonia.setup(@profile)",
              "    need(BlueGalarG02NativeCatalog.verify_live!, \"Galar native catalog missing in cold process\")\n    c,dex=BlueGalarG02NativeSonia.setup(@profile)")
    return raw.encode()+b"\n"+CASE.read_bytes()

def overlay(source):
    body=OLD_OVERLAY(source)
    extra="".join('        game/"PBS"/'+json.dumps(name)+':(ROOT/"approved_galar_r02_catalog/qa/mapid_lab/galar_route02_pbs"/'+json.dumps(name)+').read_bytes(),\n'
      for name in ("trainer_types_galar_route02.txt","trainers_galar_route02.txt","items_galar_route02.txt"))
    body=z.once(body,"    additions={\n","    additions={\n"+extra)
    return z.once(body,'"schema":"galar-g02-native-magnolia-contacts-v1"',
                 '"schema":"galar-g02-native-route02-catalog-v1","native_trainer_rows":6,"native_item_rows":5,"field_battles_active":False')

def main(args):
    stage.checked_repo(DATA,DATA_REV)
    proof=json.loads((Path(os.environ["RUNNER_TEMP"])/"g02-magnolia-receipt/blue-galar-g02-magnolia-proof.json").read_bytes())
    check(proof.get("commit")=="8da5cd5da9a51c8d9652a7032803cb870b7eccf5" and
          proof.get("native_center_hop_route2_magnolia_roundtrip") is True and proof.get("base_restored") is True and
          proof.get("installer") is False, "exact accepted Windows travel proof differs")
    stage.assemble,stage.overlay,stage.MARKER=assemble,overlay,MARKER
    stage.main(args)

if __name__=="__main__":
    main(sys.argv[1:])
