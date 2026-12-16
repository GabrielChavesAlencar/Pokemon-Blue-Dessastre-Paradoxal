"""Guarded cove binding for the disposable 1028-map Windows candidate."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zlib

from scripts.mapid_windows.celadon_windows import check, loads, sha

HERE = Path(__file__).resolve().parent
SCRIPT = "Data/MapIDCovePair.rb"
LOADER = "Data/MapIDRegional.rb"
LINE = ('load "' + SCRIPT + '"\n').encode()
BASE = "a44624e9dae8e3ad91134ae0ac3fd04b549fc4de903f7406108d949d69fc9136"
COVE = "e4ace12959eadb70983cf383aaf97f28e59c54548f87aabe5dbcaef9e1264d05"
SPRITES = {
    "KORAIDON": "cbe0ba06478443178edee3e9def43dca18ab814af8cc2275a5d564bf01232f77",
    "MIRAIDON": "6eabdb2d97c3a76721112685fc5c9577f7584a73a2ca122aa72b565e606a0ed0",
}


def source():
    return (HERE / "runtime/MapIDCovePair.rb").read_bytes().replace(b"\r\n", b"\n")


def audit_cove(root, extended=False):
    from scripts.mapid_windows.audit_regional_candidate import walk
    raw = (root / "Data/Map8028.rxdata").read_bytes()
    if extended and (root / "Data/MapIDLegends.rb").is_file():
        from scripts.mapid_windows.campaign.series import manifest
        upgrade = manifest("legends")["files"]["Data/Map8028.rxdata"]
        check(upgrade["before"] == COVE and sha(raw) == upgrade["after"], "Poco Path update")
    else:
        check(sha(raw) == COVE, "Poco Path preimage")
    m = loads(raw).attrs
    actor = m["@events"][6].attrs
    check(actor["@name"] == b"Paldea: companion in the lower cove [QA]" and
          (actor["@x"], actor["@y"]) == (12, 58), "Cove actor")
    blank, first, second = actor["@pages"]
    check(not blank.attrs["@graphic"].attrs["@character_name"], "Unbound initial actor")
    for page, tag, species in ((first, b"A", "KORAIDON"), (second, b"B", "MIRAIDON")):
        a = page.attrs
        name = "PaldeaQACove_" + species
        cond = a["@condition"].attrs
        check(a["@trigger"] == 0 and cond["@self_switch_valid"] and cond["@self_switch_ch"] == tag
              and a["@graphic"].attrs["@character_name"] == name.encode(), "Edition page")
        calls = [cmd.attrs["@parameters"] for cmd in a["@list"] if cmd.attrs["@code"] == 355]
        check(calls == [[b"PaldeaOpeningCovePath.contact(@event_id, get_character(0))"]], "Cove callback")
        check(sha((root / "Graphics/Characters" / (name + ".png")).read_bytes()) == SPRITES[species], name)
    tiles = loads((root / "Data/Tilesets.rxdata").read_bytes())
    for start, end, steps in [((25, 1), (20, 46), 60), ((23, 65), (20, 46), 22),
                              ((11, 58), (10, 55), 4), ((11, 58), (11, 59), 1)]:
        for a, b in ((start, end), (end, start)):
            check(walk({8028: m}, tiles, (8028, *a), (8028, *b), False) == steps, "Cove path")
    loader = (root / LOADER).read_bytes()
    if extended:
        from scripts.mapid_windows.campaign.series import verify_history
        from scripts.mapid_windows.campaign.series import profile
        verify_history(root, profile(root))
    check(((extended and loader.count(LINE)==1) or
          (loader.endswith(LINE) and sha(loader[:-len(LINE)]) == BASE)) and
          (root / SCRIPT).read_bytes() == source(), "Cove loader mismatch")


def exercise(work, root):
    plugins = loads((root / "Data/PluginScripts.rxdata").read_bytes())
    binding, = [zlib.decompress(row[-1]).decode().replace("\r\n", "\n")
                for p in plugins for row in p[2] if row[0] == b"RegionStart.rb"]
    start = binding.index("module PaldeaOpeningCove\n")
    last = binding.index("\nend\n", binding.index("module PaldeaOpeningCovePath\n")) + 5
    league = (work / "cdee73ff/qa/paldea_campaign/paldea_league_victory.rb").read_text(encoding="utf8")
    check(sha(league.encode()) == "29ce2970e3725e95d274a6bbdd0d75e291df3f71f36fc25ada5b1277c85310e6",
          "League receipt source")
    fixture = (HERE / "test_cove.rb").read_text(encoding="utf8")
    combined = "\n".join([binding[start:last], league, source().decode()])
    check(sha((work / "runtime/x64-msvcrt-ruby310.dll").read_bytes()) ==
          sha((root / "x64-msvcrt-ruby310.dll").read_bytes()), "Wrong Ruby DLL")
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        path = Path(tmp) / "pair.rb"
        path.write_bytes(fixture.replace("# INJECT_RUNTIME", combined).encode())
        result = subprocess.run([sys.executable, "-B", str(work / "ruby.py"), str(path)],
                                capture_output=True, encoding="utf8", errors="replace")
    check(result.returncode == 0 and "COVE_PAIR_OK" in result.stdout, result.stdout + result.stderr)
    return result.stdout.strip()


def atomic(path, raw):
    pending = path.with_name(path.name + ".cove-pending")
    with pending.open("xb") as handle:
        handle.write(raw)
    os.replace(pending, path)


def main(mode):
    from scripts.mapid_windows.audit_regional_candidate import audit
    work = Path(os.environ["MAPID_WORK"]).resolve(strict=True)
    h = work / "dot-windows-campaign-witness-20261215"
    root = h / "candidate"
    loader, target = root / LOADER, root / SCRIPT
    backup = h / "prior-cove-pair"
    check(all(p.resolve() == p for p in (root, loader, target, backup)), "Unexpected link")
    prior = loader.read_bytes()
    if mode == "rollback":
        audit_cove(root)
        old = (backup / "MapIDRegional.rb").read_bytes()
        check(sha(old) == BASE and prior == old + LINE, "Rollback conflict")
        atomic(loader, old)
        target.unlink()
        print(audit(root))
        return
    check(mode in ("install", "test"), "Use install, rollback or test")
    result = exercise(work, root)
    print(result)
    if mode == "test":
        if target.exists():
            audit_cove(root,extended=(root/"Data/Map8018.rxdata").is_file())
        return
    check(sha(prior) == BASE and not target.exists() and not backup.exists(), "Wrong predecessor")
    check(audit(root)["indexed"] == 1028, "Not the expected candidate")
    backup.mkdir()
    atomic(backup / "MapIDRegional.rb", prior)
    check(loader.read_bytes() == prior, "Loader changed")
    with target.open("xb") as handle:
        handle.write(source())
    try:
        atomic(loader, prior + LINE)
        audit_cove(root)
        record = dict(checks=result, before=BASE, after=sha(prior + LINE), script=sha(source()),
                      audit=audit(root), gameplay=False, league_present=False)
        atomic(backup / "receipt.json", json.dumps(record, indent=2).encode())
        print(record)
    except BaseException:
        if loader.read_bytes() == prior + LINE:
            atomic(loader, prior)
        if loader.read_bytes() == prior and target.read_bytes() == source():
            target.unlink()
        raise


if __name__ == "__main__":
    main(sys.argv[1])
