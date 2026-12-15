"""Stage the verified Celadon BGM repair from the user's Android v6 and catalog.

Never accesses any live install, saves, map bodies, or global music config.
"""
import argparse
import json
import subprocess
import tarfile
from hashlib import sha1, sha256
from pathlib import Path

from server.ruby_marshal import loads, text

BASE = Path("android/poco-kanto-20261215-v6")
SOURCE_QA = Path("qa/android_celadon_music")
ARCHIVE = Path("android/poco-20261213/mapid-poco-20261213.tar.gz")
ARCHIVE_HASH = "ac9252d9b986ececdd53ff2e9ee26f7bd0000e71b532af35a8b8631c0bcfbd72"
INDEX_HASH = "2a45c6a97fb8fd43e3d94fbfe045ce7c9fcbd30632f96f8892405774c0f788cb"
BOOT = "Data/kalos-android-boot.rb"
BOOT_HASH = "262d21ff6b687b13c9a5e1625273395898b1702ae9afe9ec20194e6b94036ad2"
BINDINGS = "Data/blue-kanto-music.txt"
BINDINGS_HASH = "db96f4dd431a6b0f501509e650199301b6f8baa5e2810dda2fe19280e3c503f6"
AUDIO = "Audio/BGM/Blue_Kanto_FRLG_{}.ogg"
EXISTING_27_HASH = "912f60e2e83b216b38772ecd1d56535cb435eeb632b3ef9d32df713ecfa4677b"
EXISTING_21_HASH = "9292b38f9c6bde55d21a2e94c29f0cdab9eb5f04056f9dbdb099db520b9dc7fa"
MODULE = "Data/blue-kanto-celadon-audio/CeladonMusic.rb"
NAMES = {
    74: ("Celadon House", "CeladonCity_House1"),
    75: ("Celadon Mansion", "CeladonCity_Condominiums_1F"),
    372: ("Celadon City", "CeladonCity"),
    373: ("Centro Pokémon de Celadon", "CeladonCity_PokemonCenter_1F"),
    379: ("Loja de Celadon — terraço (prévia)", "CeladonCity_DepartmentStore_Roof"),
    380: ("Loja de Celadon — elevador (prévia)", "CeladonCity_DepartmentStore_Elevator"),
    381: ("Ginásio de Celadon — Erika", "CeladonCity_Gym"),
    598: ("Celadon Diner", "CeladonCity_Restaurant"),
    599: ("Celadon Hotel", "CeladonCity_Hotel"),
}
NAMES.update({373+i: (f"Loja de Celadon — {i}F (prévia)",
                       f"CeladonCity_DepartmentStore_{i}F") for i in range(1, 6)})


def digest(data):
    return sha256(data).hexdigest()


def git_blob(data):
    return sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def checked(path, pin):
    raw = path.read_bytes()
    if path.is_symlink() or digest(raw) != pin:
        raise ValueError(f"Unexpected preimage: {path}")
    return raw


def index_rows():
    checked(ARCHIVE, ARCHIVE_HASH)
    with tarfile.open(ARCHIVE, "r:gz") as tf:
        matching = [m for m in tf.getmembers() if m.name.endswith("/Data/MapInfos.rxdata") or
                    m.name == "Data/MapInfos.rxdata"]
        if len(matching) != 1 or not matching[0].isfile() or matching[0].size != 116581:
            raise ValueError("Invalid archived MapInfo entry")
        raw = tf.extractfile(matching[0]).read()
    if digest(raw) != INDEX_HASH:
        raise ValueError("Wrong archived POCO MapInfo")
    return {i: text(x.attrs.get("@name")) for i, x in loads(raw).items()}


def bind_boot(raw, runtime_sha, tracks):
    marker = b'    raise "Kalos title start unavailable"'
    if raw.count(marker) != 1:
        raise ValueError("Android v6 boot hook boundary differs")
    track_data = ",".join(f'{n}=>"{sha}"' for n, sha in sorted(tracks.items()))
    fragment = (
        '    # Celadon overworld only; leave native and regional battle audio untouched.\n'
        f'    celadon_music="{MODULE}"\n'
        '    if File.file?(celadon_music) && !File.symlink?(celadon_music) &&\n'
        f'       port_crypto.sha256(File.binread(celadon_music))=="{runtime_sha}"\n'
        '      begin\n'
        '        load celadon_music\n'
        f'        BluePocoCeladonMusic.install!(port_crypto, {{{track_data}}})\n'
        f'        BluePocoCeladonMusic.install_erika!(port_crypto, "{EXISTING_27_HASH}")\n'
        '      rescue StandardError, ScriptError\n'
        '        # Optional music must never prevent the main game from opening.\n'
        '      end\n'
        '    end\n'
    ).encode("ascii")
    if b"\r\n" in raw:
        fragment = fragment.replace(b"\n", b"\r\n")
    result = raw.replace(marker, fragment + marker, 1)
    if result.replace(fragment, b"", 1) != raw:
        raise ValueError("Existing boot or battle hooks modified")
    return result


def duration(p):
    raw = subprocess.check_output(["ffprobe", "-v","error","-select_streams","a:0",
        "-show_entries","stream=duration,codec_name","-of","json",str(p)])
    record, = json.loads(raw)["streams"]
    return record["codec_name"], float(record["duration"])


def stage(out):
    if out.exists() or out.resolve().is_relative_to(Path.cwd().resolve()):
        raise ValueError("Create a new external QA output directory")
    boot = checked(BASE/"overlay"/BOOT, BOOT_HASH)
    bindings = checked(BASE/"overlay"/BINDINGS, BINDINGS_HASH).decode("utf-8").splitlines()
    # The MP3 cue already exists for city and gym; do not alter preferences or
    # the manifest to activate normally silent, unreachable preview maps.
    if not {"SCOPE\t372\tCELADON_CITY\t0", "SCOPE\t381\tCELADON_GYM\t0",
            "MAP\t372\tKanto/1-40. Celadon City.mp3\t100\t100",
            "MAP\t381\tKanto/1-25. Pokémon Gym.mp3\t100\t100"} <= set(bindings):
        raise ValueError("Old Kanto Celadon rows differ")
    names = index_rows()
    if any(names.get(mid) != expected for mid,(expected, _) in NAMES.items()):
        raise ValueError("One or more actual Celadon map identities do not match")
    evidence = json.loads((SOURCE_QA/"frlg_evidence.json").read_text(encoding="utf-8"))
    tracks = {entry["number"]:entry for entry in evidence["tracks"]}
    official = evidence["maps"]
    wanted = {mid:evidence["stock_asset"][official[retail]["music"]] for mid, (_,retail) in NAMES.items()}
    if set(wanted.values()) != {21,25,40}:
        raise ValueError("Unexpected original cue family")
    checked(BASE/"overlay"/AUDIO.format(21), EXISTING_21_HASH)
    checked(BASE/"overlay"/AUDIO.format(27), EXISTING_27_HASH)
    payload = out/"overlay"
    hashes = {21:EXISTING_21_HASH}
    for n in (25,40):
        item = tracks[n]
        p = Path(item["repo_path"])
        source = p.read_bytes()
        if len(source) != item["bytes"] or git_blob(source) != item["git_blob_sha"]:
            raise ValueError(f"Original asset drift: {p}")
        dest = payload/AUDIO.format(n)
        dest.parent.mkdir(parents=True,exist_ok=True)
        subprocess.run(["ffmpeg", "-nostdin", "-v","error","-i",str(p),"-map","0:a:0",
            "-map_metadata","-1","-fflags","+bitexact","-flags:a","+bitexact","-c:a","libvorbis",
            "-q:a","5",str(dest)], check=True)
        codec, seconds = duration(dest)
        if codec!="vorbis" or abs(seconds-duration(p)[1])>0.10:
            raise ValueError(f"Invalid JoiPlay transcoding: {n}")
        hashes[n] = digest(dest.read_bytes())
    runtime = (SOURCE_QA/"CeladonMusic.rb").read_bytes()
    dest = payload/MODULE
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(runtime)
    (payload/BOOT).write_bytes(bind_boot(boot,digest(runtime),hashes))
    receipt = {
      "platform": "Android MapID v6 / JoiPlay candidate only",
      "after": {p.relative_to(payload).as_posix():digest(p.read_bytes()) for p in sorted(payload.rglob("*")) if p.is_file()},
      "before": {BOOT:BOOT_HASH},
      "protected_unchanged": {BINDINGS:BINDINGS_HASH, AUDIO.format(21):EXISTING_21_HASH,
                              AUDIO.format(27):EXISTING_27_HASH},
      "erika_battle_only": {"mapid":381,"type":"BLUE_KANTO_LEADER_ERIKA","name":"Erika",
                            "key":"KANTO_124_001","version":0,"track":27,"victory_unchanged":True,
                            "fire_red_battle_symbol":"MUS_VS_GYM_LEADER","fire_red_victory_symbol":"MUS_VICTORY_GYM_LEADER"},
      "map_index_source_sha256": INDEX_HASH,
      "scope": {mid:{"name":names[mid], "retail":retail, "track":wanted[mid],
               "original_map_blob":official[retail]["source_blob"], "preview_label":"(prévia)" in names[mid]}
                for mid,(_,retail) in sorted(NAMES.items())},
      "not_mounted": sorted(set(official)-{retail for _,retail in NAMES.values()}),
      "native_playtest":False,
      "save_touched":False
    }
    (out/"receipt.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("CE_CANDIDATE_MAPS",len(wanted),"EXISTING_STOCK_21_REUSED","CITY_AND_GYM_VORBIS_CHECKED")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    stage(parser.parse_args().output)
