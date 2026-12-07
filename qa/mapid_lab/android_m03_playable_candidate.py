"""Combine original-source download with normal boot for runner-only QA.

This entry point cannot run on a phone. It creates no public asset and never
launches an engine. Normal boot is composed, not declared natively tested.
"""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import shutil
from tempfile import TemporaryDirectory

from android_m03_normal_boot_contract import NAMES, PREFIX, build, guard
from android_m03_python_overlay import build as build_overlay
from android_m03_preview_title import patch as patch_preview_title
from android_m03_source_bootstrap import INDEX_SHA, MAP_SHA, fetch, need, plain, sha
from compose_android_m03_boot_probe import entries, profiles
from windows_boot import DONOR

LABEL = "blue-mapid-android-playable-candidate-qa-v2"
SAVE = "MapID-Preview-Saves"
MUST = {"Game.exe", "Game.ini", "mkxp.json", "Data/Scripts.rxdata", "Data/Tilesets.rxdata"}

def snapshot(root):
    result = {}
    saves = root / SAVE
    need(saves.is_dir() and saves.resolve() == saves, "separate save directory missing or linked")
    for slot in saves.iterdir():
        need(slot.name in NAMES and plain(slot) and slot.stat().st_nlink == 1,
             "unexpected file in candidate save profile")
    for path in root.rglob("*"):
        need(path.resolve(strict=True) == path and not path.is_symlink(), "noncanonical installed path")
        if path.parent == saves or path.is_dir():
            continue
        key = path.relative_to(root).as_posix()
        result[key] = sha(path)
    return result

def verify(bundle):
    need(bundle.is_dir() and bundle.resolve() == bundle, "unsafe candidate path")
    receipt = bundle / "candidate.json"
    need(plain(receipt), "candidate receipt absent")
    record = json.loads(receipt.read_text(encoding="ascii"))
    nonce = record.get("nonce")
    need(record.get("label") == LABEL and record.get("source") == DONOR and
         isinstance(nonce, str) and re.fullmatch(r"[0-9a-f]{24}", nonce),
         "candidate recipe differs")
    root = bundle / (PREFIX + nonce)
    need({p.name for p in bundle.iterdir()} == {"candidate.json", root.name} and
         root.is_dir() and root.resolve() == root, "ambiguous candidate root")
    exact = snapshot(root)
    need(exact == record.get("files") and MUST <= exact.keys(), "candidate files changed")
    need(exact.get("Data/Map10000.rxdata") == MAP_SHA and exact.get("Data/MapInfos.rxdata") == INDEX_SHA,
         "accepted map bytes changed")
    ini = (root / "Game.ini").read_text(encoding="utf-8-sig")
    need(re.search(r"(?im)^[ \t]*Scripts[ \t]*=[ \t]*Data[/\\]Scripts\.rxdata[ \t]*$", ini),
         "Game.ini does not point at the validated archive")
    cfg = (root / "mkxp.json").read_text(encoding="utf-8")
    need(f'"dataPathApp": "{root.name}"' in cfg and '"dataPathOrg": "BlueMapID-Preview"' in cfg,
         "wrong mkxp-z profile settings")
    need((root / "mapid-preview-owner").read_text(encoding="ascii") == nonce + "\n" and
         (root / "Plugins").is_dir() and not list((root / "Plugins").iterdir()) and
         not any(name in exact for name in ("Data/PluginScripts.rxdata", "Game.rgssad", "preload.rb")),
         "candidate ownership or plugin restrictions differ")
    return root

def prepare(donor, overlay, bundle, *, host_ruby=True):
    bundle.mkdir()
    nonce = secrets.token_hex(12)
    name = PREFIX + nonce
    root = bundle / name
    root.mkdir()
    (root / "Plugins").mkdir()
    (root / SAVE).mkdir()
    for parts in entries(donor):
        if (parts[0] == "Plugins" or any(x.casefold() == "pluginscripts.rxdata" for x in parts)
                or parts == ("preload.rb",)):
            continue
        source = donor.joinpath(*parts)
        need(plain(source) and source.resolve() == source, "linked donor input")
        target = root.joinpath(*parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    for path in (overlay / "Data").iterdir():
        target = root / "Data" / path.name
        need(plain(path) and (path.name == "MapInfos.rxdata" or not target.exists()), "overlay collision")
        shutil.copyfile(path, target)
    script = root / "Data/Scripts.rxdata"
    stock = script.read_bytes()
    normal = build(stock, guard("/storage/emulated/0/Download/" + name, nonce), host_ruby=host_ruby)
    preview, _ = patch_preview_title(stock, normal, host_ruby=host_ruby)
    trace_token = os.getenv("M03_DISPOSABLE_TITLE_TRACE_TOKEN")
    if trace_token:
        need(host_ruby and os.getenv("GITHUB_ACTIONS") == "true" and
             os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and
             os.getenv("GITHUB_REPOSITORY") == "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
             os.getenv("GITHUB_REF") == "refs/heads/qa/mapid-m03-source-bootstrap",
             "title trace is external to the disposable runner")
        from android_m03_title_trace import with_title_trace
        preview = with_title_trace(preview, nonce, trace_token)
        print("M03_QA_TITLE_TRACE_ARCHIVE_READY diagnostic_only=true no_save=true", flush=True)
    script.write_bytes(preview)
    conf = root / "mkxp.json"
    updated = profiles(conf.read_text(encoding="utf-8"), nonce)
    updated = updated.replace('"BlueMapIDM03-' + nonce + '"', '"' + name + '"')
    updated = updated.replace('"BlueMapID-QA"', '"BlueMapID-Preview"')
    conf.write_text(updated, encoding="utf-8")
    (root / "mapid-preview-owner").write_text(nonce + "\n", encoding="ascii")
    receipt = {"label": LABEL, "source": DONOR, "nonce": nonce, "files": snapshot(root)}
    (bundle / "candidate.json").write_text(json.dumps(receipt, sort_keys=True), encoding="ascii")

def publish_locally(staged, installed, validate=verify):
    need(not installed.exists() and not installed.is_symlink(),
         "refusing to replace an existing candidate")
    validate(staged)
    staged.rename(installed)

def precommit_control(work):
    with TemporaryDirectory(prefix="mapid-precommit-control-", dir=work) as tmp:
        root = Path(tmp)
        proposed, final = root / "staged", root / "current"
        proposed.mkdir()
        probe = proposed / "not-a-real-game"
        probe.write_bytes(b"should not be installed")
        def reject(_):
            raise ValueError("intentional precommit QA refusal")
        try:
            publish_locally(proposed, final, reject)
        except ValueError as exc:
            need(str(exc) == "intentional precommit QA refusal", "wrong failure")
        else:
            raise AssertionError("candidate promoted despite validation failure")
        need(probe.read_bytes() == b"should not be installed" and not final.exists(),
             "failed candidate unexpectedly became visible")

def main(work):
    need(os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("RUNNER_OS") == "Linux" and
         os.getenv("GITHUB_REPOSITORY") == "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF") == "refs/heads/qa/mapid-m03-source-bootstrap",
         "candidate composition is restricted to its disposable GitHub runner")
    runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(work.parent == runner and work.is_dir() and work.resolve() == work and
         work.name.startswith("m03-playable-qa-"), "unexpected staging path")
    current = work / "candidate"
    if current.exists() or current.is_symlink():
        root = verify(current)
        print(f"M03_PLAYABLE_CANDIDATE_NOOP git_invocations=0 writes=0 root={root.name}")
        return
    need(not list(work.iterdir()), "use an empty work directory; never resume an incomplete stage")
    with (work / ".candidate-lock").open("x"):
        precommit_control(work)
        donor = work / "blue-m03-donor"
        scratch = work / "blue-m03-stage"
        scratch.mkdir()
        fetch(work, donor)
        overlay = scratch / "blue-mapid-m03-overlay-python"
        build_overlay(donor, overlay, scratch)
        with TemporaryDirectory(prefix="m03-assembly-", dir=work) as tmp:
            proposed = Path(tmp) / "incoming"
            prepare(donor, overlay, proposed)
            publish_locally(proposed, current)
        print("M03_PLAYABLE_CANDIDATE_ASSEMBLED maps=7 precommit_refusal=ok launch=test_pending export=false")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qa-work", type=Path, required=True)
    main(parser.parse_args().qa_work)
