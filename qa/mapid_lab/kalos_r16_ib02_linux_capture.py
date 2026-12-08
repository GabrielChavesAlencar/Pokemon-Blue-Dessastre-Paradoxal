"""Build an authentic original IB02 seed in a fresh hosted Linux bench.

The unmodified Windows recipe's producer (integrated_gate_b.stage_verified)
commits the actual 990-map seed and receipt. Only author inputs are portable:
the official Linux transport for Sinnoh and the exact unchanged classifier.
No compiler, executable, handset, distribution, install, or save is touched.
"""
import ast
from hashlib import sha1, sha256
import importlib.util
import json
import os
from pathlib import Path
from shutil import which
import subprocess
import sys
from time import sleep
from urllib.error import HTTPError, URLError

from kalos_r16_ib02_gen9_cache import (
    RESTORE_BLOB, bsd_tar_for_frozen_restore, stage_cache,
)


REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
BRANCH = "refs/heads/qa/kalos-r16-ib02-linux-preverified-cache"
RECIPE = "e3fa70479170882505b0291ce56771c4293085cc"
STOCK = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
KALOS = "20205a1ef79766b783b72add9989741ad46c3888"
JOHTO = "0ec75515960c8ce8a5b415afb6698ceb3ad141448f0196f8659c3bcf6e436db2"
PORTABLE_TRANSPORT = "8a58df982ed2b241237c0cd7519d7ff5b202c731"
PORTABLE_CLASSIFIER = "d011bdd6a020509df6ca463063c67656673ec478"
CHECKED = {
    "scripts/official_rules/restore.py": RESTORE_BLOB,
    "scripts/install_game.py": "d811923e0283debfd0d0f1a9721a879dc5af37d4",
    "scripts/regions/ensure_source.py": "865283b23a2db618c457015768cf3573168e7bb1",
    "scripts/regions/sinnoh_source_download.py": "269cb2d2c038ff3b7d4092f53b8ab74d7d8b6be5",
    "qa/mapid_lab/sinnoh_lab_provenance.py": "8c7631343eb8afd6ca3dd6895e5df2c2714a0f67",
    "qa/mapid_lab/sinnoh_lab_author_stage.py": "c710fc2f62522837d6dcfbd6c89152dacc720895",
    "qa/mapid_lab/sinnoh_lab_authored_stage.py": "326ff1405c7d99fe49eb0fc865aa21a81ec4e34f",
    "qa/mapid_lab/hoenn_lab_generated_stage.py": "967bad0d2a70a7c6f2e3182e108991cabcca1509",
    "qa/mapid_lab/kanto_reindexed_build.py": "0c9a241f07110a138174e38ee67703bd5798b051",
    "qa/mapid_lab/kanto_reindexed_k06.py": "324c125245d8c7ce8a9385ac699753628fe44906",
    "qa/mapid_lab/johto_lab_compose.py": "2d5ebfbadb2259749aafac62c70a9325460dc327",
    "qa/mapid_lab/johto_lab_connections.py": "f0cba5135321a4f9046669f7a665f06022a511e4",
    "qa/mapid_lab/integrated_gate_a.py": "7f03345aa466f6a47999bc31c75e0e20f67067f5",
    "qa/mapid_lab/integrated_gate_b.py": "32e5fdd28667c2acb002d054eb8ec5f7558e862b",
    "qa/mapid_lab/integrated_gate_b_regions.py": "f9a7449d318ebbdb82d42cd461e4be1c311756b5",
    "qa/mapid_lab/kalos_lab_windows_terrains.py": "bdc3e53b9b8f0252a2ab143128fb57359aa70f8c",
    "qa/mapid_lab/kalos_lab_candidate.json": "d226d569e872c33b6655b2b41bec30efa45ccd21",
}


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def sh(args, *, cwd=None, timeout=500, capture=False):
    return subprocess.run([str(x) for x in args],cwd=cwd,timeout=timeout,check=True,
                          stdout=subprocess.PIPE if capture else None,
                          text=True if capture else None).stdout


def git_identity(path, revision):
    got=sh(["git","--no-replace-objects","-C",path,"rev-parse","--verify","HEAD"],capture=True)
    need(got.strip()==revision,"unexpected detached source identity")


def pinned(path, pin):
    need(path.is_file() and not path.is_symlink(),"source file absent or redirected")
    raw=path.read_bytes()
    need(sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==pin,"source hash differs: "+path.name)
    return raw


def one_func(raw, name):
    nodes=[n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name==name]
    need(len(nodes)==1,"classifier function boundary changed: "+name)
    return nodes[0]


def match_classifier(old, portable):
    """The portable whole-file download may differ; classifier has to be identical."""
    native=one_func(old,"run")
    first=ast.parse('require(archive.stat().st_size == 89_235_961,"unexpected original archive size")').body[0]
    start=[i for i,n in enumerate(native.body) if ast.dump(n)==ast.dump(first)]
    need(len(start)==1,"unique original classifier boundary absent")
    pure=one_func(portable,"classify_verified_archive")
    need(ast.get_docstring(pure) is not None and
         [ast.dump(x) for x in native.body[start[0]:]]==[ast.dump(x) for x in pure.body[1:]],
         "portable Sinnoh classifier changed original source semantics")
    return pure


def load_transport(path):
    pinned(path,PORTABLE_TRANSPORT)
    mod=importlib.util.module_from_spec(spec:=importlib.util.spec_from_file_location("detached_sinnoh_transport",path))
    spec.loader.exec_module(mod)
    return mod


def noncache_source(child):
    return child.resolve(strict=True)==child and not child.is_symlink()


def main(tmp, transport_path, classifier_path):
    need(sys.platform=="linux" and __debug__ and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("GITHUB_REPOSITORY")==REPO and os.getenv("GITHUB_REF")==BRANCH,
         "exact disposable hosted Linux branch only")
    qa=Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True)
    recipe=qa/"frozen-ib02-recipe"
    temporary=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(noncache_source(recipe) and noncache_source(tmp) and tmp.parent==temporary and
         tmp.name.startswith("kalos-ib02-source-"),"isolated source bench or recipe checkout absent")
    need(transport_path.parent==classifier_path.parent==tmp/"adapters","adapter source outside bench")
    git_identity(recipe,RECIPE)
    git_identity(qa,os.environ["GITHUB_SHA"])
    for f, pin in CHECKED.items():
        pinned(recipe/f,pin)
    need(all(not os.path.lexists(recipe/name) for name in ("game",".blue-work","kalos-provenance")) and
         all(not os.path.lexists(tmp/name) for name in ("blue-mapid-ib02-stage","blue-mapid-ib02.json")),
         "refuse existing game or source stage")
    sys.path[:0]=[str(recipe/"qa/mapid_lab"),str(recipe/"scripts/regions"),str(recipe)]
    os.chdir(recipe)

    print("KALOS_IB02_CAPTURE_STEP genuine_sources_start native=false",flush=True)
    from scripts.install_game import BASE_COMMIT, install
    from kanto_reindexed_build import stage_verified as kanto
    from kanto_reindexed_k06 import stage_verified as celadon
    from qa.unified_campaign import johto_author_source as johto
    from johto_lab_census import main as census
    from johto_lab_projection import main as project
    from johto_lab_compose import main as stage_johto
    from johto_lab_connections import main as connect_johto
    from integrated_gate_a import stage_verified as gate_a
    from hoenn_lab_generated_stage import run as hoenn
    import sinnoh_lab_provenance as sprov
    from sinnoh_lab_author_stage import compose as sinnoh_original
    from sinnoh_lab_authored_stage import construct as sinnoh_authored, MARKER as SINNOH_MARKER
    from integrated_gate_b import stage_verified as ib02
    need(BASE_COMMIT==STOCK and johto.SHA256==JOHTO,"upstream pack pin drift")
    seven=Path(which("7z") or which("7zz") or "/missing-7z").resolve(strict=True)
    need(which("openssl") and which("bsdtar"),"missing original portable tools")

    # Original Kanto and Decades acquisitions in the frozen source checkout.
    stock=recipe/"game"
    stage_cache(recipe,tmp)
    with bsd_tar_for_frozen_restore(tmp):
        install(recipe,stock,skip_kanto=True,install_windows_editor=False,isolated_region="kanto")
    git_identity(stock,STOCK)
    sh([sys.executable,recipe/"scripts/regions/ensure_source.py"],timeout=900)
    work=recipe/".blue-work"
    frlg=work/"frlg-source/Essentials FRLG"
    k178,k182=work/"kanto-mapid-reindexed-178",work/"kanto-mapid-reindexed-182"
    kr1,kr2=tmp/"blue-mapid-kr04a-kanto.json",tmp/"blue-mapid-kr04c-kanto.json"
    kanto(stock,frlg,k178,kr1)
    celadon(frlg,k178,k182,kr1,kr2)

    # Acquire the original Johto donor and verify only its reviewed members.
    cache=tmp/"blue-mapid-johto-cache"
    cache.mkdir(mode=0o700)
    def fetch_johto():
        for at,delay in enumerate((0,2,6),1):
            sleep(delay)
            try:
                return johto.download()
            except HTTPError as exc:
                if exc.code not in {408,429,500,502,503,504} or at==3:
                    raise
            except (URLError,TimeoutError):
                if at==3:
                    raise
            except johto.SourceError as exc:
                if str(exc)!="A página do autor não devolveu um download direto." or at==3:
                    raise
    archive=johto.acquire(cache,fetch=fetch_johto)
    with archive.open("rb") as stream:
        import hashlib
        need(hashlib.file_digest(stream,"sha256").hexdigest()==JOHTO,"Johto original pack differs")
    extracted=tmp/"blue-mapid-inert-johto"
    pack="Remastered Kanto Johto Map Pack"
    names=["MapInfos",*(f"Map{i:03d}" for i in range(79,153))]
    sh([seven,"x",archive,f"-o{extracted}",*(f"{pack}/Data/{n}.rxdata" for n in names),"-y","-bd"],
       timeout=120)
    c,p=tmp/"blue-mapid-jr03.json",tmp/"blue-mapid-jr04.json"
    stage,received=tmp/"blue-mapid-jr05-stage",tmp/"blue-mapid-jr05.json"
    census(extracted/pack,archive,c)
    project(c,p)
    stage_johto(seven,archive,extracted/pack,p,stage,received)
    connect_johto(seven,archive,extracted/pack,stage,received,
                  tmp/"blue-mapid-jr06a-connections.txt",tmp/"blue-mapid-jr06a.json")
    gate_a(tmp)
    hoenn(tmp/"blue-mapid-hr06-stage",tmp/"blue-mapid-hr06-stage.json")

    # Transport is Linux-only, not a substitute for the pinned Sinnoh donor
    # or the exact Windows classifier body after its verified acquisition.
    old=pinned(recipe/"qa/mapid_lab/sinnoh_lab_provenance.py",CHECKED["qa/mapid_lab/sinnoh_lab_provenance.py"])
    classifier=match_classifier(old,pinned(classifier_path,PORTABLE_CLASSIFIER))
    namespace=vars(sprov).copy()
    exec(compile(ast.Module(body=[classifier],type_ignores=[]),"<matching donor classifier>","exec"),namespace)
    sinnoh=tmp/"mapid-sinnoh-sr02"
    sinnoh.mkdir()
    maps=sinnoh/sprov.PACKS["maps"][0]
    portable=load_transport(transport_path)
    portable.test_vector()
    with maps.open("xb") as out:
        portable.retry_linux(out)
    doc=sinnoh/"provenance.json"
    namespace["classify_verified_archive"](maps,doc)
    provenance=json.loads(doc.read_bytes())
    prior=sinnoh_original(maps,provenance,sinnoh/"terrain")
    sr=sinnoh_authored(sinnoh,provenance,prior)
    need(sr["marker"]==SINNOH_MARKER and sr["original_staged"]==128 and len(sr["authored_staged"])==16
         and not sr["campaign_events_imported"],"Sinnoh source join was not terrain-only")
    with (tmp/"blue-mapid-sr05-stage.json").open("x",encoding="utf-8") as f:
        json.dump(sr,f,indent=2,sort_keys=True)

    kalos=recipe/"kalos-provenance"
    kalos.mkdir()
    sh(["git","-C",kalos,"init","-q"],timeout=35)
    sh(["git","-C",kalos,"fetch","--depth=1","--no-tags","https://github.com/"+REPO+".git",KALOS],timeout=320)
    sh(["git","-C",kalos,"checkout","--detach",KALOS],timeout=120)
    git_identity(kalos,KALOS)

    # Exact frozen producer, not an approximation or patch, emits the
    # authoritative IB02-stage bytes and receipt for this same job.
    ib02(tmp,kalos)
    ownership=tmp/"blue-mapid-ib02.json"
    need(noncache_source(ownership) and ownership.is_file(),"original producer emitted no receipt")
    receipt_sha=sha256(ownership.read_bytes()).hexdigest()
    env={k:v for k,v in os.environ.items() if not any(t in k.upper() for t in ("TOKEN","SECRET"))
         and k not in {"PYTHONPATH","PYTHONHOME"}}
    # Separate original-QA checkout and process: the verifier only reads.
    p=subprocess.run([sys.executable,"-B","-m","qa.mapid_lab.kalos_r16_ib02_readonly_attestation",
                      str(tmp),"--receipt-sha256",receipt_sha],cwd=qa,env=env,
                     check=True,timeout=100,capture_output=True,text=True)
    result=json.loads(p.stdout)
    need(result["marker"]=="KALOS_R16_IB02_READ_ONLY_ATTESTATION_OK" and
         result["receipt_sha256"]==receipt_sha and result["files_written"]==0 and
         result["admitted_for_replacement"] is False and result["protected_boundaries"]==[5094,5124],
         "independent read-only attestation failed")
    print("KALOS_R16_IB02_SAME_RUN_HASH_ONLY " + json.dumps(
        dict(result,recipe_commit=RECIPE,native=False,compiler=False,download_artifact=False),
        sort_keys=True),flush=True)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
