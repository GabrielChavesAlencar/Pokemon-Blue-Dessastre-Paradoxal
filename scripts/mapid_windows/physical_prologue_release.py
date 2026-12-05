"""Compile the proven physical prologues in the real Windows portable recipe."""
from hashlib import sha256
from pathlib import Path
import zlib
import sys

HERE = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(HERE / "qa/mapid_lab"), str(HERE / "scripts/regions")]

from scripts.mapid_windows.deployment import all_parents, need, plain
from scripts.mapid_windows.hoenn_physical_release_adapter import (
    BALL_SHA256, MOM_BLOB, NATIVE_MARKER, RECEIPT_MARKER, RECEIPT_PATH, render,
)
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump
from server.ruby_marshal import loads
from physical_prologue_baseline import ROOT, compose_verified_baseline, join_proposals
from physical_prologue_native_stage import (
    ELM_META, append_verified_provider, get_verified_asset, verified_compiled_hoenn_hashes,
)
from scripts.mapid_windows.physical_prologue_package import verify_compiled_prologue_controls
from scripts.mapid_windows.regional_start_stage import prepare as prepare_title
from scripts.mapid_windows.runtime_prepare import finish_prepared
from scripts.mapid_windows.regional_opening_audio import inject_johto, stage_sinnoh
from scripts.mapid_windows.sinnoh_opening_bgm import verify_compiled as verify_sinnoh_bgm
from scripts.mapid_windows import kanto_flash_machine

# Verified from the exact hosted job and commit before beginning package assembly.
# The final build must again prove equivalent compiled controls and source bytes.
# This evidence is for the same prologue only, not a legacy-save migration claim.
HOENN_PROOF = ("df979c626fa8211f309a1134c8fdf1a0387d1651", 47429715314, 145379481945)
INSTALLED_HOENN = "Data/blue-mapid-hoenn-physical-provider.rb"
PUBLICATION_MARKER = "MAPID_SETUP_PHYSICAL_PORTABLE_READY"
OPENING_AUDIO = {
    "HGSS 104 New Bark Town.ogg": "e3e353226501cb896b804f5046c7226bbdb8dab3cba5f99ddcadcbd7f668fca9",
    "BLUE_HOENN_Littleroot.ogg": "ba73ae5d1a5506020daab4153cc3e8f35492f7fc787f0f5e9bbdd4d803159305",
}


def stage_verified_opening_audio(runtime, scratch):
    # An explicit local QA build can provide these exact previously used
    # files. Regular source acquisition and distribution carry no audio copy.
    source = plain(scratch / "verified-opening-audio")
    if not source.exists():
        return
    need(source.is_dir(), "expected isolated opening audio input directory")
    existing = {item.name for item in source.iterdir()}
    need(bool(existing) and existing <= OPENING_AUDIO.keys(), "unexpected opening audio input")
    copies = []
    for name in sorted(existing):
        raw = plain(source / name).read_bytes()
        need(raw[:4] == b"OggS" and sha256(raw).hexdigest() == OPENING_AUDIO[name],
             "opening audio differs from its verified earlier QA copy: " + name)
        target = all_parents(runtime / "Audio" / "BGM" / name)
        if target.exists():
            need(target.is_file() and target.read_bytes() == raw, "opening audio destination collision")
        else:
            copies.append((target, raw))
    for target, raw in copies:
        with target.open("xb") as stream:
            stream.write(raw)



def native_boot(data):
    stream = Marshal(data)
    rows = stream.read()
    mains = [row for row in rows if row[1] == b"Main"]
    need(len(mains) == 1 and stream.i == len(data), "unexpected RPG Maker Main archive")
    row = mains[0]
    main = zlib.decompress(row[2]).decode("utf-8")
    entry = "    Game.set_up_system"
    need(main.count(entry)==1 and "BlueMapIDHoennPhysicalRelease" not in main,
         "unexpected compiled Main boot anchor")
    inject = """
    load "Data/blue-mapid-hoenn-physical-provider.rb"
    unless BlueMapIDHoennPhysicalRelease.bind_verified_release!
      raise "MapID Lab: a abertura de Hoenn não corresponde à instalação. Execute o instalador antes de abrir um save."
    end
    BlueMapIDLabRegionalStart.enable_opening_music!
    # MAPID_PHYSICAL_RELEASE_PROVIDERS_BOUND
"""
    row[2] = RubyString(zlib.compress(main.replace(entry,entry+inject).encode("utf-8")))
    return b"\x04\x08"+dump(rows)


def seal_hoenn(game, map_hashes):
    commit, run, job = HOENN_PROOF
    lines = [RECEIPT_MARKER, f"proof_commit={commit}", f"proof_run={run}",
             f"proof_job={job}", f"proof_marker={NATIVE_MARKER}",
             *(f"map_{mid}={map_hashes[str(mid)]}" for mid in (2000,2001,2004)),
             f"mom_git_blob={MOM_BLOB}", f"ball_sha256={BALL_SHA256}"]
    raw = ("\n".join(lines)+"\n").encode("ascii")
    receipt_sha = sha256(raw).hexdigest()
    provider = render(ROOT, raw, expected_receipt_sha256=receipt_sha)
    script = plain(game/"Data/Scripts.rxdata")
    compiled = native_boot(script.read_bytes())
    for path, value in ((RECEIPT_PATH,raw),(INSTALLED_HOENN,provider)):
        with plain(game/path).open("xb") as f:
            f.write(value)
    script.write_bytes(compiled)
    return receipt_sha


def prepare(scratch, seven, archive, *, mesa=None):
    scratch, seven = (all_parents(Path(value)).resolve(strict=True) for value in (scratch,seven))
    game, baseline = compose_verified_baseline(scratch)
    old_ids = tuple(sorted(loads((game/"Data/MapInfos.rxdata").read_bytes())))
    overrides, report, johto, hoenn, sinnoh = join_proposals(
        game, archive, scratch, seven, baseline, portable=True)
    ids = tuple(sorted(loads(overrides["Data/MapInfos.rxdata"])))
    need(len(ids)==991 and set(ids)==set(old_ids)|{1074} and johto["proposed_mapid"]==1074
         and sinnoh["provider_enabled"] is False, "physical install map identities differ")
    sinnoh_bgm = stage_sinnoh(game, scratch, overrides)
    need(sinnoh_bgm is not None, "Músicas obrigatórias de Sinnoh não verificadas; instalação anterior preservada.")
    for path, blob in overrides.items():
        dest = plain(game/("Data/blue-mapid-elm-metadata.txt" if path==ELM_META else path))
        need(dest.resolve().is_relative_to(game), "physical map escaped isolated build")
        with dest.open("wb" if dest.is_file() else "xb") as f:
            f.write(blob)
    get_verified_asset(game, hoenn)
    prepare_title(game)
    from scripts.mapid_windows.hoenn_verified_bgm import stage as stage_hoenn_bgm
    stage_hoenn_bgm(game, scratch)
    inject_johto(game, scratch)
    append_verified_provider(game, report, ids, installed=True)
    pocket = kanto_flash_machine.stage(game)
    runtime = finish_prepared(game, scratch, mesa=mesa, physical_ids=ids)
    kanto_flash_machine.verify_compiled(runtime, pocket)
    verify_sinnoh_bgm(runtime, sinnoh_bgm)
    data = runtime/"Data"
    resolved_ids = [int(path.stem[3:]) for path in data.iterdir()
                    if path.suffix==".rxdata" and path.stem.startswith("Map") and path.stem[3:].isdigit()]
    verify_compiled_prologue_controls(before_ids=old_ids,game_index=(data/"MapInfos.rxdata").read_bytes(),
        physical_ids=resolved_ids,metadata_bytes=(data/"map_metadata.dat").read_bytes(),
        connection_bytes=(data/"map_connections.dat").read_bytes())
    map_hashes = verified_compiled_hoenn_hashes(data, overrides)
    stage_verified_opening_audio(runtime, scratch)
    seal = seal_hoenn(runtime, map_hashes)
    # Elm adapter source is compiled into the signed installation inventory;
    # do not also carry the standalone intermediate copy.
    plain(data/"blue-mapid-johto-elm-prologue.rb").unlink()
    print(PUBLICATION_MARKER, "maps=991 connections=110 receipt_sha256="+seal, flush=True)
    return runtime
