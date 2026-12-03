"""Use the verified transaction to install a locally compiled MapID Lab runtime."""
from hashlib import sha256
import os
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.mapid_windows import deployment as d


def retain_interrupted_staging(incoming):
    if not d.plain(incoming).exists():
        return
    d.need(incoming.is_dir(), "unexpected existing staging")
    entries = {path.name: d.plain(path) for path in incoming.iterdir()}
    d.need(set(entries) <= {"runtime", "manifest.json"} and
           ("runtime" not in entries or entries["runtime"].is_dir()) and
           ("manifest.json" not in entries or
            ("runtime" in entries and entries["manifest.json"].is_file())),
           "unexpected existing staging")
    retained = Path(tempfile.mkdtemp(prefix="retained-", dir=incoming.parent))
    os.rename(incoming, retained / "staging")


def install_built(game, root, revision):
    game = d.all_parents(Path(game).absolute())
    d.need(game == ROOT / ".blue-work/kanto-mapid-reindexed-182",
           "unexpected prepared runtime directory")
    d.version(revision)
    root = d.own(root)
    d.need(not game.is_relative_to(root) and not root.is_relative_to(game),
           "cannot replace a directory inside the runtime")
    final = root / "versions" / revision
    with d.lock(root):
        state = d.read_state(root)
        if state and state["current"]["revision"] == revision:
            pin = state["current"]["manifest_sha256"]
        else:
            # Bind the pin to the fresh verified recipe before changing staging.
            raw = d.wire(d.manifest_for_runtime(game, revision))
            pin = sha256(raw).hexdigest()
            if not d.plain(final).exists():
                incoming = root / "incoming" / revision
                retain_interrupted_staging(incoming)
                incoming.mkdir()
                os.rename(game, incoming / "runtime")
                with (incoming / "manifest.json").open("xb") as f:
                    f.write(raw)
        outcome = d.publish_locked(root, revision, pin)
        d.verify(final, revision, pin)
    print("MAPID_SETUP_RUNTIME_TRANSACTION_OK", outcome,
          "revision=" + revision, "runtime_sha256=" + pin, flush=True)
    return final / "runtime", outcome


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
