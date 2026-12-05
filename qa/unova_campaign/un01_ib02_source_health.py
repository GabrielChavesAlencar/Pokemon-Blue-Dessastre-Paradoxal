"""Check the exact official prerequisite for the integrated Unova QA copy."""
import json
import os
import socket
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from qa.unified_campaign import johto_author_source as source

def probe():
    phase="initial"
    def opener(url,body=None):
        nonlocal phase
        # Never print a public link key, provider storage URL or response body.
        phase=("author_page" if url==source.RESOURCE else
               "provider_api" if url==source.API else "provider_storage")
        return source.open_url(url,body)
    try:
        raw=source.download(opener=opener)
    except HTTPError as error:
        return {"available":False,"stage":phase,"failure":"http","status":error.code}
    except (URLError, TimeoutError, socket.timeout):
        return {"available":False,"stage":phase,"failure":"network"}
    except source.SourceError:
        return {"available":False,"stage":phase,"failure":"source_integrity_or_response"}
    return {"available":True,"stage":"verified","bytes":len(raw),"sha256":source.SHA256}

if __name__=="__main__":
    if not (os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"):
        raise RuntimeError("hosted Unova probe only")
    print("UNOVA_IB02_OFFICIAL_SOURCE_HEALTH",json.dumps(probe(),sort_keys=True),flush=True)
