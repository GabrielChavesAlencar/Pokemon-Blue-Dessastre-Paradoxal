"""Verified Johto field audio for the owned MapID Windows build.

Staging is recipe-scratch only. Audio is either already in pinned Decades
or acquired directly from the loop pack's fixed HTTPS origin and hash cache.
"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import errno
from hashlib import sha256
from http.client import IncompleteRead, RemoteDisconnected
import json
from pathlib import Path
import socket
import ssl
from time import monotonic, sleep
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request, build_opener

from scripts.mapid_windows.deployment import all_parents, atomic, lock, need
from server.ruby_marshal import loads, text

ROOT = Path(__file__).resolve().parents[2]
SOURCE = "https://www.enls.eu/prelooped/downloads/HGSS/"
SOURCE_CREDIT = "ENLS's Pre-Looped Music Library: https://www.enls.eu/prelooped/"
SOURCE_COMPOSITION = "Original HeartGold / SoulSilver music: Pokémon / Nintendo / Game Freak / Creatures."
DECADES_REV = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
DECADES_CREDIT = "Existing Decades game input: https://github.com/HazyCrazy/Pokemon-Decades/tree/" + DECADES_REV
ROUTE38 = "HGSS 166 Route 38"
# filename stem -> (bytes, sha256, ENLS direct source versus existing Decades file)
TRACKS = {
    "HGSS 104 New Bark Town": (4_365_447, "e3e353226501cb896b804f5046c7226bbdb8dab3cba5f99ddcadcbd7f668fca9", True),
    "HGSS 107 Elms Lab": (3_258_931, "42dd5c3707d0e98de47b3e36b54ea14444115fc545f4b67ae58665a3513b4ed6", True),
    "HGSS 109 Route 29": (4_200_917, "0e7095ba3cad0640bbdddc0ae816477c1513c7b9add3903822b0849922593dc0", True),
    "HGSS 113 Cherrygrove City": (4_313_876, "020989b00831c3519353e9f9b62c354c8e82a12484d4d955d6d5b8e47305cbaf", True),
    ROUTE38: (774_849, "d01a65ea791f11d4bc21bdf274bdc678da82fa9357970fd8a92c48986528ff9d", False),
}
# Real authored map -> (low source numeric ID, exact index title, earlier Blue cue).
# No authored source number for the separately verified Elm Lab addition.
MAPS = {
    1002: (79, "New Bark Town", "HGSS 104 New Bark Town"),
    1003: (80, "Cherrygrove City", "HGSS 113 Cherrygrove City"),
    1026: (104, "Route 29", "HGSS 109 Route 29"),
    1039: (118, "Route 38", ROUTE38),
    1040: (119, "Route 39", ROUTE38),
    1074: (None, "Elm Laboratory", "HGSS 107 Elms Lab"),
}
CREDITS = "Data/blue-mapid-johto-field-audio-credits.txt"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def matches(raw, row):
    size, checksum, _ = row
    return len(raw) == size and raw[:4] == b"OggS" and sha256(raw).hexdigest() == checksum


RETRY_HTTP = frozenset({408, 425, 429, 500, 502, 503, 504})
NETWORK_TRANSIENT = frozenset({
    errno.ECONNABORTED, errno.ECONNREFUSED, errno.ECONNRESET, errno.EHOSTUNREACH,
    errno.ENETDOWN, errno.ENETRESET, errno.ENETUNREACH, errno.ETIMEDOUT,
    10050, 10051, 10052, 10053, 10054, 10060, 10061, 10065,
})
ATTEMPTS = 3
SOCKET_TIMEOUT = 15
CACHE_MARKER = b"blue-mapid-lab-setup-cache-v1"


@dataclass(frozen=True)
class Download:
    raw: bytes | None
    reason: str
    attempts: int


def http_status(code):
    if type(code) is not int or not 100 <= code <= 599:
        return "http_invalid_status", False
    if 300 <= code <= 399:
        return "redirect_refused", False
    return f"http_{code}", code in RETRY_HTTP


def network_status(error):
    if isinstance(error, URLError):
        return network_status(error.reason)
    if isinstance(error, ssl.SSLCertVerificationError):
        return "tls_certificate", False
    if isinstance(error, ssl.SSLEOFError):
        return "tls_connection_closed", True
    if isinstance(error, ssl.SSLError):
        return "tls_failure", False
    if isinstance(error, (TimeoutError, socket.timeout)):
        return "timeout", True
    if isinstance(error, socket.gaierror):
        transient = error.errno in (getattr(socket, "EAI_AGAIN", -3), 11002)
        return ("dns_temporary" if transient else "dns_failed"), transient
    if isinstance(error, (IncompleteRead, RemoteDisconnected)):
        return "connection_closed", True
    if isinstance(error, OSError) and (getattr(error, "errno", None) in NETWORK_TRANSIENT or
                                      getattr(error, "winerror", None) in NETWORK_TRANSIENT):
        return "connection_interrupted", True
    return "network_failure", False


def request_once(endpoint, row):
    size, checksum, _ = row
    try:
        req = Request(endpoint, headers={"User-Agent": "Blue-MapID-Lab", "Accept-Encoding": "identity"})
        deadline = monotonic() + SOCKET_TIMEOUT
        with build_opener(NoRedirect).open(req, timeout=SOCKET_TIMEOUT) as stream:
            if stream.status != 200:
                reason, retry = http_status(stream.status)
                return None, reason, retry
            if stream.geturl() != endpoint:
                return None, "origin_mismatch", False
            body = bytearray()
            while len(body) <= size:
                if monotonic() >= deadline:
                    return None, "timeout", True
                chunk = stream.read1(min(256 * 1024, size + 1 - len(body)))
                if not chunk:
                    break
                body.extend(chunk)
            raw = bytes(body)
    except HTTPError as exc:
        code = exc.code
        exc.close()
        return (None, *http_status(code))
    except (OSError, URLError, IncompleteRead) as exc:
        return (None, *network_status(exc))
    if not raw.startswith(b"OggS"):
        return None, "not_ogg", False
    if len(raw) != size:
        return None, "size_mismatch", False
    if sha256(raw).hexdigest() != checksum:
        return None, "sha256_mismatch", False
    return raw, "verified", False


def retrieve_status(name, row):
    if not row[2]:
        return Download(None, "not_remote", 0)
    endpoint = SOURCE + quote(name + ".ogg", safe="")
    for attempt in range(1, ATTEMPTS + 1):
        raw, reason, retry = request_once(endpoint, row)
        if not retry or attempt == ATTEMPTS:
            return Download(raw, reason, attempt)
        sleep(attempt)  # bounded 1 s + 2 s; never retry integrity or authorization failures
    raise AssertionError("unreachable bounded source retry")


def retrieve(name, row):
    """Compatibility for detached optional later cue batches."""
    return retrieve_status(name, row).raw


def cache_folder(scratch):
    scratch = all_parents(Path(scratch)).resolve(strict=True)
    area = all_parents(ROOT.parent).resolve(strict=True)
    owner = all_parents(area.parent / ".blue-mapid-setup-owner")
    need(scratch == area / "scratch" and scratch.is_dir() and ROOT == area / "project" and
         area.name.startswith("recipe-") and area.parent.name == "BlueMapIDLabSetupCache" and
         owner.is_file() and owner.read_bytes() == CACHE_MARKER,
         "Johto áudio: cache portátil não pertence ao instalador")
    cache = all_parents(area.parent / "source-archives" / "johto-opening-bgm-v1")
    cache.mkdir(parents=True, exist_ok=True)
    return all_parents(cache)


def report_track(name, origin, outcome):
    # Never log URLs, raw exceptions, proxy configuration, redirect locations or headers.
    print("MAPID_JOHTO_BGM_SOURCE", f"track={name[5:8]} from={origin} "
          f"status={outcome.reason} attempts={outcome.attempts}", flush=True)


def from_cache(cache, name):
    row = TRACKS[name]
    try:
        path = all_parents(cache / (row[1] + ".ogg"))
    except (ValueError, OSError):
        return Download(None, "cache_unsafe", 0), "cache"
    if path.exists():
        try:
            raw = path.read_bytes() if path.is_file() and path.stat().st_size == row[0] else None
            result = (Download(raw, "verified", 0) if raw is not None and matches(raw, row)
                      else Download(None, "cache_conflict", 0))
        except OSError:
            result = Download(None, "cache_unavailable", 0)
        return result, "cache"
    result = retrieve_status(name, row)
    if result.raw is not None:
        try:
            atomic(path, result.raw)
        except OSError:
            result = Download(None, "cache_write_failed", result.attempts)
    return result, "official"


def preflight(scratch):
    """Check/cache all four required ENLS recordings before heavy build work."""
    names = sorted(name for name, row in TRACKS.items() if row[2])
    try:
        cache = cache_folder(scratch)
        with lock(cache), ThreadPoolExecutor(max_workers=4) as pool:
            outcomes = tuple(pool.map(lambda name: from_cache(cache, name), names))
    except (ValueError, OSError):
        raise ValueError("Johto áudio: cache oficial inválido, indisponível ou ocupado; "
                         "instalação anterior preservada") from None
    rows = {}
    for name, (outcome, origin) in zip(names, outcomes):
        report_track(name, origin, outcome)
        rows[name] = outcome
    failures = [f"{name[5:8]}:{rows[name].reason}" for name in names if rows[name].raw is None]
    need(not failures, "Johto áudio: faltam fontes verificadas (" + ", ".join(failures) +
         "); instalação anterior preservada")
    print("MAPID_JOHTO_BGM_PREFLIGHT_OK tracks=4/4", flush=True)
    return {name: rows[name].raw for name in names}

def acquire(game, name, row):
    path = all_parents(game / "Audio" / "BGM" / (name + ".ogg"))
    if path.exists():
        # Preserve existing bytes even if unverifiable; not a repair utility.
        return path.is_file() and path.stat().st_size == row[0] and matches(path.read_bytes(), row)
    raw = retrieve(name, row)
    if raw is None:
        return False
    with path.open("xb") as out:
        out.write(raw)
    return True


def eligible(mid, catalog, index, world):
    source_id, title, _ = MAPS[mid]
    item = index.get(mid)
    need(item and item.name == "RPG::MapInfo" and text(item.attrs.get("@name")) == "BlueLab_johto_" + title,
         "staged Johto audio map ownership changed")
    rows = [row for row in catalog["maps"] if row["id"] == mid or
            source_id is not None and row["source_id"] == source_id]
    if source_id is None:
        need(not rows and item.attrs.get("@parent_id") == 1002, "wrong Elm Laboratory identity")
    else:
        need(len(rows) == 1 and (rows[0]["source_id"], rows[0]["id"], rows[0]["title"]) ==
             (source_id, mid, title), "Johto source projection differs")
    need(world.name == "RPG::Map", "not a Johto terrain")
    cue = world.attrs.get("@bgm")
    return (world.attrs.get("@autoplay_bgm") is False and cue and
            cue.name == "RPG::AudioFile" and not text(cue.attrs.get("@name")))


def stage(game, scratch):
    """Return map_id -> (exact BGM basename, volume); caller owns runtime wiring."""
    game, scratch = (all_parents(Path(p)).resolve(strict=True) for p in (game, scratch))
    need(game == ROOT / ".blue-work/kanto-mapid-reindexed-182" and
         scratch == ROOT.parent / "scratch" and ROOT.parent.name.startswith("recipe-"),
         "Johto audio staging must stay in the isolated Windows recipe")
    return stage_verified_audio(game, lambda: preflight(scratch))


def stage_android_ci_audio(game, scratch):
    """Source-only audio acquisition in the specifically owned Linux checkout."""
    import os
    import sys
    game, scratch = (all_parents(Path(p)).resolve(strict=True) for p in (game, scratch))
    runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(sys.platform == "linux" and os.getenv("GITHUB_ACTIONS") == "true" and
         os.getenv("GITHUB_REPOSITORY") == "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF") == "refs/heads/qa/mapid-android-integrated-parity" and
         ROOT == Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True) and
         game == ROOT / ".blue-work/kanto-mapid-reindexed-182" and scratch.parent == runner and
         scratch.name.startswith("android-kanto-stage-"), "Johto áudio: use only the isolated Android build")

    def acquire_originals():
        names = sorted(name for name, row in TRACKS.items() if row[2])
        with ThreadPoolExecutor(max_workers=4) as pool:
            outcomes = tuple(pool.map(lambda name: retrieve_status(name, TRACKS[name]), names))
        for name, outcome in zip(names, outcomes):
            report_track(name, "official-linux", outcome)
            need(outcome.raw is not None, "Johto audio: original source unavailable for " + name[5:8])
        return {name: outcome.raw for name, outcome in zip(names, outcomes)}

    return stage_verified_audio(game, acquire_originals)


def stage_verified_audio(game, acquire_originals):
    catalog = json.loads((ROOT / "qa/mapid_lab/johto_lab_candidate.json").read_text(encoding="utf-8"))
    index = loads(all_parents(game / "Data/MapInfos.rxdata").read_bytes())
    planned = {mid: row[2] for mid, row in MAPS.items()
               if eligible(mid, catalog, index, loads(all_parents(game / f"Data/Map{mid:03d}.rxdata").read_bytes()))}
    need(planned.keys() == MAPS.keys(), "Johto áudio: mapa esperado contém som nativo ou não está pronto")
    remote = acquire_originals()
    if set(remote) != {name for name, row in TRACKS.items() if row[2]}:
        raise ValueError("Johto áudio: fontes obrigatórias incompletas")
    credit_file = all_parents(game / CREDITS)
    need(not credit_file.exists(), "Johto áudio: comprovante anterior não pode ser sobrescrito")
    pending = {}
    for name, row in TRACKS.items():
        path = all_parents(game / "Audio" / "BGM" / (name + ".ogg"))
        if path.exists():
            raw = path.read_bytes() if path.is_file() and path.stat().st_size == row[0] else None
            ok = raw is not None and matches(raw, row)
            report_track(name, "stage" if row[2] else "decades",
                         Download(None, "verified" if ok else "stage_conflict", 0))
            need(ok, "Johto áudio: faixa preexistente diferente (" + name[5:8] + ")")
        elif not row[2]:
            report_track(name, "decades", Download(None, "missing", 0))
            raise ValueError("Johto áudio: faixa da base Decades ausente")
        else:
            need(matches(remote[name], row), "Johto áudio: fonte verificada difere na montagem")
            pending[path] = remote[name]
    # Preflight, all map identities, every target and the exact Decades asset
    # were checked before the first write to the staged game. Caller can only
    # activate a complete result and never touches the installed version.
    for path, raw in pending.items():
        with path.open("xb") as out:
            out.write(raw)
    credits = [SOURCE_COMPOSITION, SOURCE_CREDIT, DECADES_CREDIT] + [
        f"{mid}: {name}" for mid, name in sorted(planned.items())
    ]
    with credit_file.open("xb") as out:
        out.write(("\n".join(credits) + "\n").encode("utf-8"))
    print("MAPID_JOHTO_VERIFIED_FIELD_BGM_STAGED "
          "maps=6/75 tracks=5/5 new_bark=1 elm=1 route29=1 cherrygrove=1", flush=True)
    return {mid: (name, 85) for mid, name in planned.items()}


if __name__ == "__main__":
    import sys
    need(len(sys.argv) == 3 and sys.argv[1] == "--preflight",
         "use: python -B -m scripts.mapid_windows.johto_verified_bgm --preflight SCRATCH")
    preflight(sys.argv[2])
