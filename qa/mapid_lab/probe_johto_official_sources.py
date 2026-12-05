"""Read-only gate for the two independent official Johto source chains.

Run before either installer on a disposable hosted runner. It uses the
same current official author-archive and exact ENLS downloaders, verifies
their existing pins, writes no cache/files, and never prints provider URLs,
headers, exceptions or archive contents. It does not launch or install.
"""
from concurrent.futures import ThreadPoolExecutor
import re
from subprocess import SubprocessError
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit

from qa.unified_campaign import johto_author_source as archive
from scripts.mapid_windows import johto_verified_bgm as audio

ARCHIVE_SIZE = 8_330_075
ARCHIVE_SHA256 = "0ec75515960c8ce8a5b415afb6698ceb3ad141448f0196f8659c3bcf6e436db2"
ENLS_NUMBERS = {"104", "107", "109", "113"}


def archive_status():
    if (archive.SIZE, archive.SHA256) != (ARCHIVE_SIZE, ARCHIVE_SHA256):
        return "pin", "unexpected_pin"
    phase = "author_page"

    def opened(endpoint, body=None):
        nonlocal phase
        if endpoint == archive.RESOURCE and body is None:
            phase = "author_page"
        elif endpoint == archive.API and body is not None:
            phase = "provider_api"
        elif (phase == "provider_api" and body is None and urlsplit(endpoint).scheme == "https" and
              re.fullmatch(r"gfs[0-9]+n[0-9]+\.userstorage\.mega\.co\.nz", urlsplit(endpoint).netloc)):
            phase = "provider_payload"
        else:
            raise archive.SourceError("unexpected official archive phase")
        return archive.open_url(endpoint, body)

    def transformed(encrypted, key, nonce):
        nonlocal phase
        phase = "decrypt"
        raw = archive.decrypt(encrypted, key, nonce)
        phase = "archive_integrity"
        return raw

    try:
        raw = archive.download(opener=opened, transform=transformed)
        phase = "archive_integrity"
        archive.verify(raw)
    except HTTPError as exc:
        code = exc.code
        exc.close()
        return phase, audio.http_status(code)[0]
    except archive.SourceError:
        return phase, "pin_mismatch" if phase == "archive_integrity" else "official_contract"
    except SubprocessError:
        return phase, "decrypt_failure"
    except (OSError, URLError) as exc:
        return phase, audio.network_status(exc)[0]
    except Exception:
        return phase, "probe_internal_failure"
    return "archive_integrity", "verified"


def audio_status():
    required = sorted(name for name, row in audio.TRACKS.items() if row[2])
    if len(required) != 4 or {name[5:8] for name in required} != ENLS_NUMBERS:
        return ()
    def fetch(name):
        try:
            return name, audio.retrieve_status(name, audio.TRACKS[name])
        except Exception:
            return name, audio.Download(None, "probe_internal_failure", 0)
    with ThreadPoolExecutor(max_workers=4) as workers:
        return tuple(workers.map(fetch, required))


def main():
    with ThreadPoolExecutor(max_workers=2) as workers:
        geometry = workers.submit(archive_status)
        tracks = workers.submit(audio_status)
        phase, reason = geometry.result()
        results = tracks.result()
    print("MAPID_JOHTO_ARCHIVE_PROBE", f"phase={phase} status={reason}", flush=True)
    for name, outcome in results:
        audio.report_track(name, "official", outcome)
    verified = sum(outcome.raw is not None for _, outcome in results)
    passed = reason == "verified" and verified == 4
    print("MAPID_JOHTO_OFFICIAL_SOURCES_PROBE",
          f"archive={int(reason == 'verified')} bgm={verified}/4 ready={int(passed)}", flush=True)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
