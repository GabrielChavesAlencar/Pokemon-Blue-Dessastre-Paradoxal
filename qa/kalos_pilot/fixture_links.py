"""Apply the overlay only to a fresh runtime proof copy, never a user's game."""
from pathlib import Path
from kalos_opening_overlay import stage_overlay, PROBE_IDS


def write_links(game: Path, drafts: Path):
    if game.name!="KalosOnlyNativeLoad-links" or game.parent!=drafts.parent or drafts.name!="kalos-native-drafts":
        raise ValueError("No pilot overlay application outside the disposable proof copy")
    output=drafts.parent/"kalos-unpublished-overlay"
    before=stage_overlay(game,drafts,output,Path(__file__).with_name("ids.json"))
    dat=game/"Data"
    index=dat/"MapInfos.rxdata"
    staged=dat/"kalos-private-mapinfos.tmp"
    created=[]
    try:
        for num in sorted(PROBE_IDS.values()):
            name=f"Map{num}.rxdata"
            path=dat/name
            with path.open("xb") as out:
                created.append(path)
                out.write((output/name).read_bytes())
        with staged.open("xb") as out:
            created.append(staged)
            out.write((output/"MapInfos.rxdata").read_bytes())
        if index.read_bytes()!=before:
            raise RuntimeError("Base index changed during proof preparation")
        staged.replace(index)
    except Exception:
        for p in created:
            p.unlink(missing_ok=True)
        raise
    (drafts/"transfer-fixture.csv").write_bytes((output/"transfer-fixture.csv").read_bytes())
    print("KALOS_PILOT_DRAFT_OVERLAY_OK:3;old_entries_preserved;unpublished",flush=True)
