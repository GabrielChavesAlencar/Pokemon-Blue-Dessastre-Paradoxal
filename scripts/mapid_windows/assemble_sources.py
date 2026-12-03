"""Shared no-credential MapID assembly entry point used by the portable setup.

The optional revision publishes a fully compiled runtime into the owned Lab folder.
"""
from pathlib import Path
from hashlib import sha256
import os
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.mapid_windows.acquire_inputs import acquire_inputs, need
from scripts.mapid_windows.deployment import all_parents
from scripts.mapid_windows.stage_checkout import stage_recipe


def hosted_renderer(scratch, seven):
    value=os.getenv("BLUE_MAPID_SETUP_HOSTED_MESA")
    if not value:
        return None
    need(os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("GITHUB_REF") in ("refs/heads/feature/mapid-windows-integrado", "refs/heads/qa/mapid-win183-native", "refs/heads/qa/mapid-hoenn-start-metadata", "refs/heads/qa/mapid-kanto-native-start", "refs/heads/qa/mapid-decades-9000"),
         "Software renderer override is only for this hosted Lab workflow.")
    src=all_parents(Path(value)).resolve(strict=True)
    need(src==Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)/"blue-mapid-verified-mesa.7z" and
         src.stat().st_size<600_000_000,"unexpected hosted renderer source")
    digest=sha256()
    with src.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024*1024),b""):
            digest.update(chunk)
    need(digest.hexdigest()=="da0f71d9181b672c1918f3c342f11118c687f6059a46b16502845160733cc388",
         "hosted renderer digest mismatch")
    out=scratch/"verified-ci-mesa"
    out.mkdir()
    members=["x64/"+part for part in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll")]
    subprocess.run([str(seven),"x",str(src),f"-o{out}",*members,"-y","-bd"],check=True,timeout=120)
    return out


def main(scratch, seven, git, revision=None):
    area=all_parents(ROOT.parent).resolve(strict=True)
    need(ROOT==area/"project" and area.name.startswith("recipe-"),"Área do executável inesperada.")
    need(scratch==area/"scratch" and seven==area/"x64/7za.exe" and git==area/"git/cmd/git.exe",
         "A montagem só aceita as ferramentas da preparação isolada.")
    acquire_inputs(scratch,seven,git)
    stage_recipe(scratch,seven,portable=True)
    if revision is not None:
        from scripts.mapid_windows.deployment import version
        from scripts.mapid_windows.runtime_prepare import prepare
        from scripts.mapid_windows.install_prepared import install_built
        version(revision)
        mesa=hosted_renderer(scratch,seven)
        runtime=prepare(scratch,mesa=mesa)
        install_built(runtime,area.parent.parent/"BlueMapIDLabDeployment",revision)


if __name__=="__main__":
    need(len(sys.argv) in (4,5),"invalid installer build arguments")
    main(*(Path(p).resolve(strict=True) for p in sys.argv[1:4]),
         revision=sys.argv[4] if len(sys.argv)==5 else None)
