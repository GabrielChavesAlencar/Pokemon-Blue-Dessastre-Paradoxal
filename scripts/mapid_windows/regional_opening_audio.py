"""Combine the two verified opening-audio proposals in a disposable MapID recipe."""
from zipfile import BadZipFile

from scripts.mapid_windows.deployment import all_parents, need, plain
from scripts.mapid_windows.johto_verified_bgm import MAPS as JOHTO_MAPS, stage as stage_johto
from scripts.mapid_windows.sinnoh_opening_bgm import (
    MAPS as SINNOH_MAPS, map_path, member_specs, proposal as propose_sinnoh, verified_followup,
)

JOHTO_PLUGIN = "Plugins/ZZZZ Blue Story and Presentation/RegionStart.rb"
JOHTO_ANCHOR = '  OPENING_BGM = {1002=>["HGSS 104 New Bark Town",85].freeze,'
SINNOH_CREDIT = "Data/blue-mapid-sinnoh-opening-audio-credits.txt"


def render_johto(source, bindings):
    need(source.count(JOHTO_ANCHOR) == 1, "Johto BGM: changed existing runtime music table")
    need(type(bindings) is dict and set(bindings) <= JOHTO_MAPS.keys(),
         "Johto BGM: unexpected regional map binding")
    for mid, binding in bindings.items():
        need(binding == (JOHTO_MAPS[mid][2], 85),
             "Johto BGM: unexpected cue or volume")
    lines = [JOHTO_ANCHOR]
    for mid in sorted(bindings.keys() - {1002}):
        track, volume = bindings[mid]
        lines.append(f'                 {mid}=>["{track}",{volume}].freeze,')
    return source.replace(JOHTO_ANCHOR, "\n".join(lines))


def inject_johto(game, scratch):
    bindings = stage_johto(game, scratch)
    if bindings:
        path = all_parents(game / JOHTO_PLUGIN)
        raw = path.read_text(encoding="utf-8")
        path.write_bytes(render_johto(raw, bindings).encode("utf-8"))
    return bindings


def stage_sinnoh(game, scratch, overrides, *, qa_followup=False):
    archive = scratch / "mapid-sinnoh-sr02" / "Sinnoh Maps.zip"
    try:
        proposed, proof = propose_sinnoh(game, archive, overlays=overrides)
    except (ValueError, OSError, BadZipFile) as exc:
        # The established geometry transaction remains valid without optional
        # BGM. The release proof still requires all requested cues to pass.
        print("MAPID_SINNOH_OPENING_BGM_STAGED maps=0/10 tracks=0/7 unavailable="
              + type(exc).__name__, flush=True)
        return None
    maps = {map_path(mid) for mid in SINNOH_MAPS}
    tracks = set(member_specs())
    need(set(proposed) == maps | tracks, "Sinnoh BGM: unexpected staged path")
    extra = verified_followup(game, proposed, overlays=overrides) if qa_followup else {}
    need(not (set(extra) & set(proposed)), "Sinnoh follow-up overlaps the opening proposal")
    bgm = all_parents(game / "Audio" / "BGM")
    credit = all_parents(game / SINNOH_CREDIT)
    need(not credit.exists() and all(not all_parents(game / rel).exists() for rel in tracks),
         "Sinnoh BGM: anticipated new output already exists")
    for rel in sorted(tracks):
        target = plain(game / rel)
        need(target.parent == bgm, "Sinnoh BGM output escaped the verified directory")
        with target.open("xb") as out:
            out.write(proposed[rel])
    with credit.open("xb") as out:
        out.write(("\n".join((proof["credits"], *proof["sources"])) + "\n").encode("utf-8"))
    overrides.update({rel: proposed[rel] for rel in maps} | extra)
    print("MAPID_SINNOH_OPENING_BGM_STAGED maps=10/10 tracks=7/7 daytime=4 nighttime=3",
          flush=True)
    return proof
