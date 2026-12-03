"""Use the verified transaction to install a locally compiled MapID Lab runtime."""
from hashlib import sha256
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.mapid_windows import deployment as d


def install_built(game, root, revision):
    game=d.all_parents(Path(game)).resolve(strict=True)
    d.need(game==ROOT/".blue-work/kanto-mapid-reindexed-182" and game.is_dir(),
           "unexpected prepared runtime directory")
    d.version(revision)
    root=d.own(root)
    d.need(not game.is_relative_to(root) and not root.is_relative_to(game),
           "cannot replace a directory inside the runtime")
    incoming=d.plain(root/"incoming"/revision)
    state=d.read_state(root)
    if state and state["current"]["revision"]==revision:
        pin=state["current"]["manifest_sha256"]
    else:
        # Scope includes one exact source revision, never overwrite a preexisting
        # incoming directory or copy a customer installation. Both folders are
        # on the installer cache volume for the final EXE.
        incoming.mkdir()
        runtime=incoming/"runtime"
        os.rename(game,runtime)
        raw=d.wire(d.manifest_for(incoming,revision))
        pin=sha256(raw).hexdigest()
        with (incoming/"manifest.json").open("xb") as f:
            f.write(raw)
    outcome=d.publish(root,revision,pin)
    final=root/"versions"/revision
    d.verify(final,revision,pin)
    print("MAPID_SETUP_RUNTIME_TRANSACTION_OK",outcome,
          "revision="+revision,"runtime_sha256="+pin,flush=True)
    return final/"runtime", outcome


def hosted(tmp, revision):
    d.need(os.getenv("GITHUB_ACTIONS")=="true" and
           os.getenv("GITHUB_REF")=="refs/heads/feature/mapid-windows-integrado" and
           tmp==Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) and
           revision==os.getenv("GITHUB_SHA"),"only the isolated Windows test may use this command")
    # The hosted checkout need not be on the same volume as runner.temp on
    # future images; keep the transaction and the compiled tree together.
    container=ROOT/".blue-work"/"blue-mapid-deployment-proof"
    container.mkdir()
    path,status=install_built(ROOT/".blue-work/kanto-mapid-reindexed-182",
                              container/"BlueMapIDLabDeployment",revision)
    d.need(status=="installed" and (path/"Game.exe").is_file(),"runtime not installed")
    root=container/"BlueMapIDLabDeployment"
    state=d.read_state(root)
    again=d.publish(root,revision,state["current"]["manifest_sha256"])
    d.need(again=="unchanged","second install is not idempotent")
    print("MAPID_SETUP_ACTUAL_RUNTIME_DEPLOYED files_verified=1 repeat_unchanged=1 launched=0",flush=True)


if __name__=="__main__":
    hosted(Path(sys.argv[1]).resolve(strict=True),sys.argv[2])
