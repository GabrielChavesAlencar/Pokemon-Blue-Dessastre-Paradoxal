"""Classify one official source request on Windows, without persisting data."""
import json
import os
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from qa.unified_campaign import johto_author_source as source


def main():
    if not (os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            ROOT==Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True)):
        raise RuntimeError("isolated Windows source diagnosis only")
    stage="initial"

    def official(url,body=None):
        nonlocal stage
        stage=("author_page" if url==source.RESOURCE else
               "provider_api" if url==source.API else "provider_storage")
        return source.open_url(url,body)

    try:
        data=source.download(opener=official)
    except HTTPError as err:
        result={"available":False,"stage":stage,"failure":"http","status":err.code}
    except (URLError, TimeoutError, ConnectionError) as err:
        reason=err.reason if isinstance(err,URLError) else err
        result={"available":False,"stage":stage,"failure":"network","kind":type(reason).__name__}
        for key in ("errno","winerror"):
            value=getattr(reason,key,None)
            if isinstance(value,int):
                result[key]=value
    except source.SourceError:
        result={"available":False,"stage":stage,"failure":"source_integrity_or_response"}
    else:
        result={"available":True,"stage":"verified","bytes":len(data),"sha256":source.SHA256}
    # No URLs, headers, response bodies, keys, saves or downloadable artifacts.
    print("UNOVA_IB02_WINDOWS_SOURCE_DIAGNOSIS",json.dumps(result,sort_keys=True),flush=True)


if __name__=="__main__":
    main()
