"""Exact Johto Map130 soundtrack candidate; no integration or audio redistribution."""
from hashlib import sha256
from errno import ENETUNREACH
from tempfile import TemporaryDirectory
import json
from pathlib import Path
import shutil
import subprocess
import sys
from time import sleep
from urllib.error import URLError

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from qa.mapid_lab.johto_cue_sequence_families import relevant_headers, need
from qa.mapid_lab.johto_cue_coverage import checked as checked_coverage
from qa.unified_campaign import johto_author_geometry as geo, johto_author_source as author
from server.ruby_marshal import loads, text

TARGET = "1051"
NAME = "HGSS 128 Union Cave"
ORIGIN = "https://www.enls.eu/prelooped/downloads/HGSS/HGSS%20128%20Union%20Cave.ogg"
SIZE = 4_720_155
SHA = "c7b3514cd9fd876a81989f3178d0209c74586747d6952b9da8d08b72420a99c7"
SOURCE_MAP = "Data/Map130.rxdata"
MAP_SHA = "cb18430b7b5314c78682e6bfa79e8f87af837f9012b6a6172a051b118f043db7"


def exactly_author_download():
    for i in range(3):
        try:
            return author.download()
        except (TimeoutError, URLError) as exc:
            if not isinstance(exc, TimeoutError) and not isinstance(exc.reason, TimeoutError):
                raise
            if i == 2:
                raise
            sleep(2 ** i)


def read_exact_audio(tmp):
    for i in range(3):
        try:
            with author.open_url(ORIGIN) as stream:
                need(stream.status == 200 and stream.geturl() == ORIGIN,
                     "unexpected audio source response")
                raw = stream.read(SIZE + 1)
            break
        except (TimeoutError, URLError) as exc:
            if isinstance(exc, URLError) and getattr(exc.reason, "errno", None) == ENETUNREACH:
                # IPv6 routing can hide an IPv4 timeout in urllib's combined lookup.
                # Same HTTPS origin, no redirects, no alternate file and exact digest below.
                with TemporaryDirectory(prefix="enls-", dir=tmp) as scratch:
                    part = Path(scratch) / "track.ogg"
                    p = subprocess.run(["curl", "--ipv4", "--proto", "=https", "--fail", "--silent",
                                        "--show-error", "--connect-timeout", "12", "--max-time", "30",
                                        "--max-filesize", str(SIZE), "--output", str(part),
                                        "--write-out", "%{http_code}", ORIGIN],
                                       check=True, capture_output=True, timeout=35)
                    need(p.stdout == b"200", "same-origin IPv4 request did not return HTTP 200")
                    raw = part.read_bytes()
                break
            if not isinstance(exc, TimeoutError) and not isinstance(exc.reason, TimeoutError):
                raise
            if i == 2:
                raise
            sleep(2 ** i)
    need(len(raw) == SIZE and raw.startswith(b"OggS") and sha256(raw).hexdigest() == SHA
         and b"\x01vorbis" in raw[:8192], "existing recording changes; no alternate track allowed")
    subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-f", "ogg", "-i", "pipe:0",
                    "-map", "0:a:0", "-f", "null", "-"], input=raw, check=True, timeout=30)


def proof(tmp, headers, sequences):
    plan = json.loads((HERE / "johto_cue_coverage_plan.json").read_bytes())
    donor = json.loads((HERE / "johto_cue_identity_census.json").read_bytes())
    witness = relevant_headers(headers.read_bytes(), sequences.read_bytes(), plan, donor)
    need(witness["candidate_mortar_identity"] ==
         {"id": 1051, "sequence": 1073, "exact_floor_claimed": False, "prior_track_reference": NAME},
         "original soundtrack evidence no longer supports a floor-invariant cue")
    maps = plan["maps"]
    need(maps[TARGET]["status"] == "pending_identity" and maps[TARGET]["source_id"] == 130 and
         maps["1032"]["track"] == NAME and plan["tracks"][NAME] == {"size": SIZE, "sha256": SHA},
         "original source pins or target review status changed")
    names = ("Data/MapInfos.rxdata", SOURCE_MAP)
    reviewed = geo.reviewed()
    selection = {n: reviewed[n] for n in names}
    need(selection[SOURCE_MAP][1] == MAP_SHA and donor["rows"]["130"]["sha256"] == MAP_SHA,
         "author map hash changed")
    archive = author.acquire(tmp, exactly_author_download)
    extracted = geo.sevenzip_reader(Path(shutil.which("7z")).resolve(strict=True), archive,
                                    [geo.ROOT + "/" + n for n in names])
    parts = geo.checked_stream(extracted, selection)
    infos = loads(parts[names[0]])
    room = loads(parts[SOURCE_MAP])
    need(room.name == "RPG::Map" and room.attrs["@width"] == 90 and room.attrs["@height"] == 98 and
         room.attrs["@tileset_id"] == 22 and room.attrs["@events"] == {} and
         room.attrs["@autoplay_bgm"] is False and not text(room.attrs["@bgm"].attrs["@name"]) and
         text(infos[130].attrs["@name"]) == "Mt. Mortar B2F" and
         infos[130].attrs["@parent_id"] == 127 and text(infos[127].attrs["@name"]) == "Route 42",
         "author's exact map identification or native audio state changed")
    read_exact_audio(tmp)
    old = checked_coverage()
    baseline = old["opening_refs"] + old["additional_cue_refs"]
    need(baseline == 47, "unexpected coverage baseline; do not misreport the delta")
    return {"qa_reference": 1051, "source_map": 130, "source_map_sha256": MAP_SHA,
            "recording_sha256": SHA, "recording_bytes": SIZE,
            "shared_original_day_night_sequence": 1073, "exact_hgss_floor_claimed": False,
            "existing_recording": NAME, "candidate_bindings_delta": 1,
            "qa_binding_only": {TARGET: {"track": NAME, "source_id": 130,
                                     "basis": "same_original_sequence_all_mortar_floors"}},
            "candidate_coverage": [baseline + 1, len(maps)],
            "native_author_bgm_silent": True, "playback_tested": False,
            "map_files_changed": 0, "installer_changed": False, "audio_published": False}


if __name__ == "__main__":
    temp, headers, sequences = (Path(p).resolve(strict=True) for p in sys.argv[1:])
    print("JOHTO_MORTAR_B2F_CUE_SOURCE_VERIFIED " +
          json.dumps(proof(temp, headers, sequences), sort_keys=True), flush=True)
