"""Reversible donor-backed composer fixture, never an Android acceptance test."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from shutil import copy2
from tempfile import TemporaryDirectory
from unittest.mock import patch

import stage_celadon_west_route16 as c
from audit import load
from pilot import write_map
from server.ruby_marshal import text


def transplant(source, destination):
    destination.parent.mkdir(parents=True,exist_ok=True)
    copy2(source,destination)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--donor-items",type=Path,required=True)
    args=p.parse_args()
    source=args.source.resolve()
    infos,maps,tiles=c.source_values(source)
    targets={str(s):q for s,q in zip(c.SOURCE_IDS,(501,502,503),strict=True)}
    slots={str(s):maps[s].attrs["@tileset_id"] for s in c.SOURCE_IDS}
    with TemporaryDirectory(prefix="kanto-route16-qa-") as d:
        root=Path(d)
        base=root/"inputs"
        data=base/"Data"
        data.mkdir(parents=True)
        transplant(source/"Data/Map114.rxdata",data/"Map372.rxdata")
        transplant(source/"Data/Map111.rxdata",data/"Map369.rxdata")
        transplant(source/"Data/Tilesets.rxdata",data/"Tilesets.rxdata")
        transplant(args.donor_items,data/"items.dat")
        write_map(data/"MapInfos.rxdata",{372:infos[114],369:infos[111]})
        write_map(data/"map_connections.dat",[[372,b"E",0,369,b"W",0]])
        write_map(data/"map_metadata.dat",{})
        (data/"blue-kanto-install.json").write_text(json.dumps({"maps":{"114":372,"111":369}}))
        for slot in set(slots.values())|{maps[114].attrs["@tileset_id"]}:
            attrs=tiles[slot].attrs
            for folder,names in (("Tilesets",[attrs["@tileset_name"]]),("Autotiles",attrs["@autotile_names"])):
                for name in map(text,names):
                    if name:
                        k=f"Graphics/{folder}/{name}.png"
                        transplant(source/k,base/k)
        pins={name:c.digest(base/name) for name in c.BASE_FILES}
        dummy_archive=root/"android/poco-20261214"
        dummy_archive.mkdir(parents=True)
        (dummy_archive/"manifest.json").write_text(json.dumps({"protected_game_file_sha256":pins}))
        stock=c.exact_item_contract(data/"items.dat")
        assert stock["HM01"]["move"]=="CUT" and stock["HM02"]["move"]=="FLY"
        bad=load(data/"items.dat")
        for field,value in (("@move","WATERFALL"),("@field_use",3),("@consumable",True)):
            prev=bad["HM02"].attrs[field]
            bad["HM02"].attrs[field]=value
            try:
                c.exact_item_rows(bad)
            except ValueError as e:
                assert "Wrong compiled move or item type for HM02" in str(e)
            else:
                raise AssertionError("Accepted invalid HM02")
            bad["HM02"].attrs[field]=prev
        before={x.relative_to(base):c.digest(x) for x in base.rglob("*") if x.is_file()}
        out=root/"result"
        with patch.object(c,"ROOT",root):
            # Proof of closed-on-wrong-base first, before producing any candidate.
            wrong={**pins,"Data/Map372.rxdata":"f"*64}
            try:
                c.prep(base,source,{"pinned":wrong,"targets":targets,"tilesets":slots},out)
            except ValueError as e:
                assert "preimage" in str(e)
                assert not out.exists()
            else:
                raise AssertionError("Unmatched native city was accepted")
            c.prep(base,source,{"pinned":pins,"targets":targets,"tilesets":slots},out)
        assert {x.relative_to(base):c.digest(x) for x in base.rglob("*") if x.is_file()}==before
        expected=list(targets.values())
        assert set(load(out/"Data/MapInfos.rxdata"))=={372,369,*expected}
        assert load(out/"Data/map_connections.dat")==[[372,b"E",0,369,b"W",0],[372,b"W",0,501,b"E",0]]
        for sid,outid in targets.items():
            staged=load(out/f"Data/Map{outid:03}.rxdata")
            assert staged.attrs["@data"]==maps[int(sid)].attrs["@data"]
        route=load(out/"Data/Map501.rxdata")
        commands=route.attrs["@events"][3].attrs["@pages"][0].attrs["@list"]
        codes=[v.attrs["@parameters"] for v in commands if v.attrs["@code"]==111]
        assert codes and b"cut_allowed?" in codes[0][1] and codes[0][1].endswith(b"&& pbCut")
        house=load(out/"Data/Map503.rxdata")
        assert house.attrs["@events"][1].attrs["@name"]==c.FLY_NAME.encode()
        exit_event=house.attrs["@events"][4].attrs
        exit_page=exit_event["@pages"][0].attrs
        assert (exit_event["@x"],exit_event["@y"])==(4,8)
        assert exit_page["@trigger"]==1 and exit_page["@through"] and not exit_page["@graphic"].attrs["@character_name"]
        assert [v.attrs["@parameters"] for v in exit_page["@list"] if v.attrs["@code"]==201]==[[0,501,16,21,0,1]]
        assert not (out/"Data/Tilesets.rxdata").exists() and not (out/"Data/Map372.rxdata").exists()
        proof=json.loads((out/"SOURCE_ONLY_NOT_INSTALLABLE.json").read_text())
        assert proof["graph"]["cut_blocks_fly"] and proof["graph"]["fly_stance"]==[4,3]
        assert proof["graph"]["house_exit"]=="native_touch_on_blocked_step" and 28 in proof["graph"]["return_to_celadon_rows"]
        print("KANTO_ROUTE16_REVERSIBLE_COMPOSER_FIXTURE_OK registry=3 upper_doors=6 source_base_untouched native_gameplay=false")


if __name__=="__main__":
    main()
