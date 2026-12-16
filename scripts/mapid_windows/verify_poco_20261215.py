"""Read-only comparison against the signed public POCO archive from 26f58941."""
from pathlib import Path
from zipfile import ZipFile
import argparse
import json
import re

from scripts.mapid_windows.celadon_windows import CUES, check, loads, sha, verified

ZIP = "3db667e85dc52cbbedb27a0e756e95ef27bfee0bb1d5d91456bdb39a3425303a"
MANIFEST = "c22d2fd61e6e361e6d71e0145ede483d8e47ef2d4ce52f69da047f51fbace237"
OPENING = (8000,8001,8002,8003,8012,8013,8014,8027,8028,8029,8031)


def compare(runtime, package, production):
    plan = json.loads(verified(package/"manifest.json",MANIFEST))
    path = package/"poco-20261215-public-source.zip"
    verified(path,ZIP)
    direct = 0
    with ZipFile(path) as z:
        check(len(plan["overlay_sha256"])==288, "overlay count")
        for key,pin in plan["overlay_sha256"].items():
            check(sha(z.read("overlay/"+key))==pin,key)
            native = runtime/key
            same = native.is_file() and sha(native.read_bytes())==pin
            check(same or not key.startswith("Graphics/"),"Different graphic "+key)
            direct += same
        check(sha(z.read("boot/kalos-android-boot.rb.template"))==plan["boot_template_sha256"],"boot")
        bindings = z.read("overlay/Data/blue-kanto-celadon-audio/CeladonMusic.rb").decode()
        songs = {int(i):int(v) for i,v in re.findall(r'(\d+)=>\["[^"]+",(\d+)\]',bindings)}
        check(len(songs)==14 and songs.items()<=CUES.items(),"Celadon cues")
        songs.update({653:32,654:15,655:40})
        lines = (runtime/"Data/blue-kanto-music.txt").read_text(encoding="utf8").splitlines()
        for mid,cue in songs.items():
            row, = [s for s in lines if s.startswith(f"MAP\t{mid}\t")]
            check(row.split("\t")[2].startswith(f"Kanto/1-{cue:02d}."),row)
        for mid in (653,654,655,*OPENING):
            label = f"Map{mid}.rxdata"
            folder = "blue-paldea-opening/" if mid in OPENING else ""
            incoming = loads(z.read("overlay/Data/"+folder+label)).attrs
            actual = loads((runtime/"Data"/label).read_bytes()).attrs
            allowed = {"@tileset_id"} if folder else {"@bgm"}
            if mid in (8013,8014):
                allowed.add("@data")  # certified separately by the terrain compiler
            if mid==8014 and 7 in actual["@events"]:
                verified(runtime/"Data"/label,"3f48829130956fa504abac082c1b8d3be0f8dd7749680a9001d5786a709c9e05")
                allowed.add("@width")
                for event in (2,3,4,5,6,7):
                    actual["@events"].pop(event)
            if mid==8031:
                actor = actual["@events"].pop(14)
                check(actor.attrs["@name"]==b"Paldea: Briar at the Academy [QA]","school trip")
            check(incoming.keys()==actual.keys() and
                  {k for k in actual if incoming[k]!=actual[k]}<=allowed,label)
    for key,pin in plan["required_applied_bgm_sha256"].items():
        source = runtime if "Blue_Paldea_SV_" in key else production
        verified(source/key,pin)
    return dict(overlay=288,identical=direct,celadon=14,west=3,opening=len(OPENING),
                media=len(plan["required_applied_bgm_sha256"]))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("runtime","package","production"):
        cli.add_argument(arg,type=Path)
    print(json.dumps(compare(**vars(cli.parse_args()))))
