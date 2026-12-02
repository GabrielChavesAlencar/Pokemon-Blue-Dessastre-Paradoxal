"""Read-only diagnostic of the same official Johto acquisition used by the installer lab."""
import os
from urllib.error import HTTPError, URLError

from qa.unified_campaign import johto_author_source as source


def official_open(url, body=None):
    stage = ("author_redirect" if url == source.RESOURCE else "provider_api" if url == source.API
             else "provider_file")
    try:
        response = source.open_url(url, body)
    except HTTPError as error:
        print(f"JOHTO_OFFICIAL step={stage} http={error.code}", flush=True)
        raise
    except (URLError, TimeoutError, OSError) as error:
        print(f"JOHTO_OFFICIAL step={stage} network={type(error).__name__}", flush=True)
        raise
    print(f"JOHTO_OFFICIAL step={stage} http={response.status} type={response.headers.get_content_type()}", flush=True)
    return response


def main():
    if (os.name != "nt" or os.getenv("GITHUB_ACTIONS") != "true" or
        os.getenv("GITHUB_REF") != "refs/heads/feature/mapid-windows-integrado"):
        raise SystemExit("This diagnostic runs only on an isolated GitHub Actions Windows job.")
    try:
        content = source.download(opener=official_open)
    except source.SourceError as e:
        # The source's fixed messages contain no keys or provider URLs.
        raise SystemExit(f"JOHTO_OFFICIAL_VALIDATION_FAILED {e}") from None
    except (HTTPError, URLError, TimeoutError, OSError):
        raise SystemExit("JOHTO_OFFICIAL_UNAVAILABLE; no fallback and no game files touched.") from None
    print("MAPID_JOHTO_OFFICIAL_EXACT_SOURCE_VERIFIED", len(content), source.SHA256)


if __name__ == "__main__":
    main()
