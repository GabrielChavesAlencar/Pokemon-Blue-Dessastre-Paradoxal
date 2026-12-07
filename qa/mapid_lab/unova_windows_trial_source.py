"""Guard the source delta before enabling the disposable Windows compiler."""
from hashlib import sha256
import re

from qa.mapid_lab.unova_windows_trial_scope import BIANCA, plan, require
from server.ruby_marshal import loads

INDEX="Data/MapInfos.rxdata"
TILESETS="Data/Tilesets.rxdata"
TOWN="Data/Map4002.rxdata"
HOUSE="Data/Map4078.rxdata"
BUNDLE={INDEX,TILESETS,TOWN,HOUSE}
PALETTE="Graphics/Tilesets/BlueUnovaBiancaInterior.png"
SOURCE_PNG="Graphics/Tilesets/Interior general.png"
PIN="4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440"


def dg(v):
    return sha256(v).hexdigest()


def physical_ids(names):
    casefold=set()
    found=set()
    for rel in names:
        require(type(rel) is str and re.fullmatch(r"[^:\\\x00]+",rel) is not None and
                all(x not in ("",".","..") for x in rel.split("/")), "noncanonical source path")
        key=rel.casefold()
        require(key not in casefold, "case-insensitive Windows file collision")
        casefold.add(key)
        m=re.fullmatch(r"data/map([0-9]+)\.rxdata",key)
        if m:
            mid=int(m[1])
            require(rel==f"Data/Map{mid:03d}.rxdata" and mid not in found,
                    "aliased physical MapID filename")
            found.add(mid)
    return found


def seal_source_delta(index, changed, report, png, original_paths, *, opt_in):
    names=tuple(original_paths)
    old_phys=physical_ids(names)
    existing={rel.casefold() for rel in names}
    require({INDEX.casefold(),TILESETS.casefold(),TOWN.casefold()} <= existing and
            not {HOUSE.casefold(),PALETTE.casefold()} & existing,
            "staging inputs absent or final Unova paths already occupied")
    require(set(changed)==BUNDLE and report.get("changed_sha256")=={k:dg(v) for k,v in changed.items()},
            "Unova source delta exceeds the exact authenticated bundle")
    before, after=loads(index),loads(changed[INDEX])
    require(type(before) is dict and type(after) is dict and before.keys()==old_phys and
            all(after.get(k)==v for k,v in before.items()), "an existing MapInfos record changed")
    scope=plan(before,after,old_phys|{BIANCA},opt_in=opt_in)
    require(report.get("old_index_sha256")==dg(index) and report.get("baseline_maps")==991 and
            report.get("candidate_maps")==992 and report.get("native_tested") is False and
            report.get("route_4047_mounted") is False and report.get("new_scripts")==0 and
            report.get("candidate_world_keys_sha256")==dg(",".join(map(str,scope.ids)).encode()),
            "not the exact source-only Unova receipt")
    require(report.get("asset")==dict(source_member=SOURCE_PNG,target=PALETTE,sha256=PIN,bundled=False)
            and png.startswith(b"\x89PNG\r\n\x1a\n") and dg(png)==PIN,
            "palette must be the originally pinned FRLG source, never redistributable")
    return {**changed,PALETTE:png},scope
