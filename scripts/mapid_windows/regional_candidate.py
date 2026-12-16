"""Compose the tested local deltas, without promoting them to the installed game."""
import json
from scripts.mapid_windows.kitakami_windows import attach
from pathlib import Path
from scripts.mapid_windows.celadon_windows import HERE, compose, check, sha, verified, replace_comp, loads
from scripts.mapid_windows.paldea_windows_habitat import south_two

RECEIPT = "Data/blue-windows-unova-native-receipt.json"
SEAL = "a07af981c4749fdc5000be9f373d703f523b243787a2685927108fb80ddb75f9"


def bind_decades_shop(base,files):
    """Use the migrated Cherryhill Center merchant when a nurse needs a shop."""
    source = "Plugins/ZZZZ Blue Story and Presentation/Economy.rb"
    plugin = "Data/PluginScripts.rxdata"
    donor = verified(base/"Data/Map9079.rxdata",
                     "0750829ef2374ff266de9b5663f609cf6319be15079348b07f71108bf468f882")
    check(loads(files["Data/MapInfos.rxdata"])[9079].attrs["@name"]==b"Cherryhill Center" and
          loads(donor).attrs["@events"][3].attrs["@name"]==b"Mart Trader","Missing regional merchant")
    raw = verified(base/source, "2b801ce10c8bfe3f8e3e2da0e55c442c67ee95feb51daf81455a1a133d1621f6")
    original = raw.decode("utf-8-sig")
    old = "load_data('Data/Map079.rxdata')"
    check(original.count(old)==1, "Unexpected Decades shop loader")
    replacement = original.replace(old,"load_data('Data/Map9079.rxdata')")

    def remap(code):
        check(code == original, "Economy script mismatch")
        return replacement

    files[plugin] = replace_comp(files[plugin],b"Economy.rb",remap)
    files[source] = replacement.encode("utf8")


def compose_all(base, celadon, artifact, projection, kitakami, music=None, canyon=None, campaign=None, art=None):
    files = compose(base, celadon)
    files.update(south_two(base, artifact, projection, canyon))
    files["Data/MapIDRegional.rb"] += b"\n" + (HERE/"MapIDHabitatBoot.rb").read_bytes()
    attach(base, files, kitakami)
    if campaign:
        from scripts.mapid_windows import dlc_continuation, titan_campaign, artazon_windows
        check(canyon and music,"Campaign requires Area Three and the opening score")
        dlc_continuation.attach(base,files,kitakami)
        titan_campaign.attach(base,files,canyon,campaign,artazon=True)
        from scripts.mapid_windows import titan_campaign_den
        check(art is not None, "Missing approved cavern art")
        titan_campaign_den.attach(base,files,canyon,campaign,art)
        artazon_windows.attach(base,files,kitakami,campaign)
    bind_decades_shop(base,files)
    if music is not None:
        from scripts.mapid_windows.paldea_windows_music import bind
        bind(files,music)
        for key in files:
            if key.startswith("Audio/BGM/Blue_Paldea_SV_") or key=="Data/MapIDPaldeaMusic.rb":
                check(not (base/key).exists() or (base/key).read_bytes()==files[key],"Audio collision: "+key)
    # Do not bypass the Unova boot seal. Re-issue it for the shared table only
    # after proving every original pin, and the precise set of changed rows.
    receipt = json.loads(verified(base/RECEIPT, SEAL))
    for key, pin in receipt.items():
        verified(base/key, pin)
        check(key == "Data/Tilesets.rxdata" or key not in files, "Unexpected overlap: "+key)
    table = "Data/Tilesets.rxdata"
    before = loads((base/table).read_bytes())
    after = loads(files[table])
    slots = [223,224] if canyon else [223]
    check([i for i,(a,b) in enumerate(zip(before,after[:len(before)],strict=True)) if a != b] == slots and len(after)==len(before)+(5 if campaign else 2),
          "Unrelated palette edit")
    owners = [p.name for p in (base/"Data").glob("Map[0-9]*.rxdata")
              if loads(p.read_bytes()).attrs["@tileset_id"] in slots]
    check(sorted(owners) == [f"Map{slot+7790}.rxdata" for slot in slots], "Shared terrain role")
    receipt[table] = sha(files[table])
    files[RECEIPT] = json.dumps(receipt,sort_keys=True,separators=(",",":")).encode()

    def reseal(code):
        old = SEAL.encode().hex()
        check(code.count(old)==1 and code.count('"UnovaNativeLateInit.rb"')==1, "Unexpected Unova boot")
        return code.replace(old,sha(files[RECEIPT]).encode().hex())

    files["Data/Scripts.rxdata"] = replace_comp(files["Data/Scripts.rxdata"], b"Main", reseal)
    if campaign:
        from scripts.mapid_windows.region_music import bind as bind_music
        bind_music(base,files)
    return files


def stage(base, celadon, artifact, projection, kitakami, output, music=None, canyon=None, campaign=None, art=None):
    files = compose_all(base, celadon, artifact, projection, kitakami, music, canyon, campaign, art)
    output.mkdir(parents=True,exist_ok=False)
    for path, raw in files.items():
        target = output/path
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(raw)
    pins = {key:{"before":sha((base/key).read_bytes()) if (base/key).exists() else None,
                 "after":sha(content)} for key,content in files.items()}
    (output/"regional-delta.json").write_text(json.dumps(pins,indent=2)+"\n",encoding="utf8")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base","celadon","artifact","projection","kitakami","output"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--music",type=Path,help="Verified local Paldea opening media directory")
    parser.add_argument("--canyon",type=Path,help="Verified South Three source archive")
    parser.add_argument("--campaign",type=Path,help="Pinned QA campaign source directory")
    parser.add_argument("--art",type=Path,help="Verified approved Paldea cave boards")
    stage(**vars(parser.parse_args()))
