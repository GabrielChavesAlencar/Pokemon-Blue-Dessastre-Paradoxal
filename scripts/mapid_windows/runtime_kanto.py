"""Finalize the exact 182-map Kanto gate in the disposable Lab build."""
import json
import os
from pathlib import Path

from scripts.mapid_windows.deployment import all_parents, plain
from kanto_reindexed_k06_native import render_gate, REGION
from kanto_remap_audit import ROOT, need

RUNTIME = "BlueMapIDLabWindows-v1"


def prepare(game, discard_pilot):
    game=all_parents(Path(game)).resolve(strict=True)
    need(game==ROOT/".blue-work/kanto-mapid-reindexed-182",
         "Kanto identity only applies to the isolated build")
    discard_pilot=all_parents(Path(discard_pilot))
    need(discard_pilot.parent.is_dir() and not discard_pilot.is_relative_to(game) and
         not os.path.lexists(discard_pilot), "pilot archive destination is not clean")
    c=json.loads((ROOT/"qa/mapid_lab/kanto_remap_candidate.json").read_bytes())
    expected={r["source_id"]:r["candidate_id"] for r in c["maps"].values()}
    expected.update({r["source_id"]:r["candidate_id"]
                     for r in c["supplements"]["k06_celadon_services"]["maps"].values()})
    install=all_parents(game/"Data/blue-kanto-install.json")
    marker=json.loads(install.read_bytes())
    actual={int(sid):v for sid,v in marker["maps"].items()}
    need(expected==actual and marker["lab_only"] is True and
         marker["content_stage"]=="K06_CELADON_SERVICES_CI" and "mapid_runtime" not in marker,
         "missing exact disposable Kanto source marker")
    pilot=plain(game/"Kanto pilot.json")
    need(pilot.is_file(),"missing standalone pilot metadata")
    locale_src=all_parents(game/"Data/blue-pt-br.dat")
    locale_dest=plain(game/"Data/blue-kanto-locale.dat")
    locale=locale_src.read_bytes()
    need(not os.path.lexists(locale_dest) and locale[:2]==b"\x04\x08" and len(locale)>64,
         "integrated locale source or destination unexpected")
    source=(ROOT/"scripts/battle_polish/RegionStart.rb").read_text(encoding="utf-8-sig")
    plugin=all_parents(game/REGION)
    need(plugin.read_text(encoding="utf-8-sig")==source,"stock RegionStart differs")
    ruby,labels=render_gate(source,expected,qa=False)
    need(not labels and RUNTIME in ruby and "BLUE_MAPID_KR04D_NONCE" not in ruby and
         "blue-mapid-kr04d-gate.txt" not in ruby, "QA guard leaked into the installed plugin")
    with discard_pilot.open("xb") as f:
        f.write(pilot.read_bytes())
    pilot.unlink()
    with locale_dest.open("xb") as f:
        f.write(locale)
    install.write_text(json.dumps({"schema":1,"source":"Essentials FRLG 21.1",
                                   **marker,"mapid_runtime":RUNTIME}),encoding="utf8")
    plugin.write_text(ruby,encoding="utf8")
    print("MAPID_SETUP_KANTO_RUNTIME_GATE_STAGED ids=182 qa_hooks=0",flush=True)
