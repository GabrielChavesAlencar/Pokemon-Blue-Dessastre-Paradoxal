"""Authorized hosted-only world build. Doesn't ship a release or touch user saves."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys
from urllib.request import Request, urlopen

from physical_prologue_baseline import BRANCH, REPO, ROOT, join_proposals, preflight
from scripts.mapid_windows.deployment import all_parents, need, plain
from scripts.mapid_windows import deployment as deploy
from scripts.mapid_windows.install_prepared import install_built
from scripts.mapid_windows.physical_prologue_package import verify_compiled_prologue_controls
from scripts.mapid_windows.regional_start_stage import prepare as prepare_title
from scripts.mapid_windows.runtime_prepare import finish_prepared
from server.ruby_marshal import loads

SCOPED_HOENN = "Graphics/Characters/NPC_RSE_Mom.png"
ELM_META = "PBS/map_metadata_johto_elm_prologue.txt"


def get_verified_asset(game, manifest):
    rows = [row for row in manifest["dependencies"]["assets"] if row["path"] == SCOPED_HOENN]
    need(len(rows)==1, "exact Hoenn mother dependency missing")
    row = rows[0]
    url = row["url"]
    need(url.startswith("https://raw.githubusercontent.com/SocomSeal/The-PMon-World-Project/") and
         url.endswith("/Graphics/Characters/NPC_RSE_Mom.png"), "unexpected single asset source")
    dst = plain(game / SCOPED_HOENN)
    if dst.is_file():
        raw = dst.read_bytes()
    else:
        with urlopen(Request(url,headers={"User-Agent":"Blue-MapID-Lab"}),timeout=30) as response:
            need(response.geturl()==url,"authored asset source redirected")
            raw=response.read(3076)
    digest_is_exact = sha256(raw).hexdigest() == row["sha256"] and len(raw) == 3075
    need(digest_is_exact, "authored Hoenn graphics do not match the named source")
    if not dst.exists():
        with dst.open("xb") as f:
            f.write(raw)


def append_verified_provider(game, report, ids):
    targets=report["regions"]
    coords={key: targets[key]["spawn"] for key in ("JOHTO","HOENN","SINNOH")}
    need(coords == {"JOHTO":[1002,13,34,2],"HOENN":[2004,25,6,2],"SINNOH":[3000,9,8,2]},
         "physical start tuple not reviewed")
    johto=(ROOT/"scripts/regions/JohtoPilot.rb").read_text(encoding="utf-8-sig")
    elm=(game/"Data/blue-mapid-johto-elm-prologue.rb").read_text(encoding="utf-8-sig")
    sinnoh=(ROOT/"scripts/regions/SinnohPilot.rb").read_text(encoding="utf-8-sig")
    verity=(ROOT/"qa/mapid_lab/sinnoh_physical_prologue_combined.rb").read_text(encoding="utf-8-sig")
    provider = """\nmodule BlueMapIDRegionalPrologue
  IDS = %s.freeze
  SPAWNS = %s.freeze

  def self.exact_world?(idx)
    idx.is_a?(Hash) && idx.size == 991 && idx.keys.sort == IDS
  end

  def self.verified_spawn(region)
    return nil unless ENV["GITHUB_ACTIONS"] == "true" &&
      ENV["GITHUB_REPOSITORY"] == "%s" &&
      ENV["GITHUB_REF"] == "%s" &&
      ENV["BLUE_MAPID_PHYSICAL_PROLOGUE_QA"] == "1" &&
      exact_world?(load_data("Data/MapInfos.rxdata"))
    SPAWNS[region]
  end
end
unless BlueJohtoElmMapIDPrologue.register(1074, {
  "JH_NPC_ELM"=>2, "JH_STARTER_CHIKORITA"=>3, "JH_STARTER_CYNDAQUIL"=>4, "JH_STARTER_TOTODILE"=>5
})
  raise "MapID QA: unable to bind exact Elm event IDs"
end
""" % (str(list(ids)), "{" + ",".join(json.dumps(k)+"=>"+str(v)+".freeze" for k,v in coords.items())+"}",
       REPO, BRANCH)
    plugin = game/"Plugins/ZZZZ Blue Story and Presentation"
    start = plain(plugin/"RegionStart.rb")
    start.write_bytes((start.read_text(encoding="utf-8-sig") + "\n" + johto + "\n" + elm + "\n" +
                       sinnoh + "\n" + verity + "\n" + provider).encode("utf-8"))
    travel=plain(plugin/"RegionTravel.rb")
    source=travel.read_text(encoding="utf-8-sig")
    legacy="index.is_a?(Hash) && index.size == 990"
    need(source.count(legacy)==5,"unexpected travel gate inventory")
    travel.write_bytes(source.replace(legacy,"BlueMapIDRegionalPrologue.exact_world?(index)").encode("utf-8"))


def compile_candidate(tmp, seven, mesa, revision):
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
         os.getenv("GITHUB_REPOSITORY")==REPO and os.getenv("GITHUB_REF")==BRANCH and
         os.getenv("GITHUB_SHA")==revision and os.getenv("BLUE_MAPID_PHYSICAL_NATIVE_AUTHORIZED")=="1",
         "only the authorized hosted test can prepare this runtime")
    need(tmp == Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) and
         tmp.drive.casefold() == ROOT.drive.casefold(), "QA temp and checkout must share a volume")
    dest=all_parents(tmp/"BlueMapIDLabDeployment")
    need(not dest.exists(), "scratch runner unexpectedly has an installation")
    game,archive,spec=preflight(tmp,seven,Path(shutil.which("git")).resolve(strict=True))
    old_ids=tuple(sorted(loads((game/"Data/MapInfos.rxdata").read_bytes())))
    overrides,report,johto_proof,hoenn_manifest,sinnoh_passive=join_proposals(game,archive,tmp,seven,spec)
    new_ids=tuple(sorted(loads(overrides["Data/MapInfos.rxdata"])))
    need(set(new_ids)==set(old_ids)|{1074} and len(new_ids)==991 and johto_proof["proposed_mapid"]==1074
         and sinnoh_passive["provider_enabled"] is False,"unexpected physical scope")
    for rel,raw in overrides.items():
        path=plain(game/rel)
        target=plain(game/"Data/blue-mapid-elm-metadata.txt") if rel==ELM_META else path
        need(target.resolve().is_relative_to(game),"prologue override escaped staging")
        with target.open("wb" if target.is_file() else "xb") as f:
            f.write(raw)
    get_verified_asset(game,hoenn_manifest)
    prepare_title(game)
    append_verified_provider(game,report,new_ids)
    runtime=finish_prepared(game,tmp,mesa=mesa,physical_ids=new_ids)
    data=runtime/"Data"
    physical_ids=[int(p.stem[3:]) for p in data.iterdir()
                  if p.suffix==".rxdata" and p.stem.startswith("Map") and p.stem[3:].isdigit()]
    verify_compiled_prologue_controls(before_ids=old_ids,game_index=(data/"MapInfos.rxdata").read_bytes(),
        physical_ids=physical_ids,metadata_bytes=(data/"map_metadata.dat").read_bytes(),
        connection_bytes=(data/"map_connections.dat").read_bytes())
    # Bind proof to the independently generated overlay, not to an already mounted map read.
    hoenn_hashes = {str(mid): sha256(overrides[f"Data/Map{mid}.rxdata"]).hexdigest()
                    for mid in (2000,2001,2004)}
    need(all(sha256((data/f"Map{mid}.rxdata").read_bytes()).hexdigest()==h
             for mid,h in hoenn_hashes.items()), "compiled Hoenn geometry drift")
    install_built(runtime,dest,deploy.version(revision))
    print("MAPID_PHYSICAL_COMPILED_CANDIDATE_READY maps=991 seams=110 live_tests=0 user_install=0",flush=True)
    return hoenn_hashes


if __name__ == "__main__":
    temp,seven,mesa=(Path(x).resolve(strict=True) for x in sys.argv[1:4])
    compile_candidate(temp,seven,mesa,sys.argv[4])
