"""Read-only Aether MapID proposal. Reports, never edits or reserves IDs."""
from argparse import ArgumentParser
from base64 import b64decode
from copy import deepcopy
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import re
import unittest
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request, build_opener

from alola_aether_b2f_east_hall_dry import receipt as hall
from alola_aether_b2f_lab_a_dry import receipt as lab_a
from alola_aether_b2f_lab_b_dry import receipt as lab_b
from alola_aether_entrance_1f_dry import receipt as entrance
from alola_iki_stage import HERE, need
from registry import BLOCKS, KEY, parse, validate

ROOT=HERE.parents[1]
PLAN=HERE/"alola_aether_interior_id_proposal.json"
REPO="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
RPATH="qa/mapid_lab/extended_registry.json"
CPATH="qa/mapid_lab/alola_lab_candidate.json"
DPATH="docs/MAPIDS_REGISTRO_CENTRAL.md"
FIXTURES={
    "entrada_auth":(entrance,"map_id",6088,"1F","entrance_1f","19-entrance.jpg","47797949140"),
    "hallway_auth":(hall,"hallway_map_id",6090,"B2F","b2f_east_hall","19-hallway.jpg","47801476082"),
    "lab_a_auth":(lab_a,"registered_map_id",6090,"B2F","secret_lab_a","19-secretlaba.jpg","47806398044"),
    "lab_b_auth":(lab_b,"registered_map_id",6090,"B2F","secret_lab_b","19-secretlabb.jpg","47804877452"),
}
PROTECTED={6088:"aether_paradise_docks",6089:"aether_paradise_conservation",
           6090:"aether_paradise_labs",6091:"aether_paradise_mansion"}
ID_RX=re.compile(r"(?<![0-9])60(?:94|95|96|97)(?![0-9])")
KEY_RX=re.compile(r"aether_paradise_(?:entrance_1f|b2f_east_hall|secret_lab_[ab])",re.I)
MAYBE_LEDGER=re.compile(r"(?:mapid|mapinfos|mapconnections|/regions/|/maps?/|/alola/).*\.(?:md|txt|json|ya?ml|rb|py|rxdata)$",re.I)
EXACT_BLOB=re.compile(r"[a-f0-9]{40}\Z")


def digest(data):
    return sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()


def load_json(raw):
    def unique(items):
        result={}
        for k,v in items:
            need(k not in result,"duplicate JSON field")
            result[k]=v
        return result
    return json.loads(raw,object_pairs_hook=unique)


def read_local(plan):
    need(plan.get("sources",{}).keys()=={RPATH,CPATH,DPATH},"unexpected source inventory")
    data={p:(ROOT/p).read_bytes() for p in plan["sources"]}
    need({p:digest(v) for p,v in data.items()}==plan["sources"],
         "the register or ledger moved; review a fresh proposal snapshot")
    return data


def check(plan,data):
    need(set(plan)=={"schema","scope","documented_main_snapshot","sources","alola_block","do_not_reuse","entries"}
         and plan["schema"]=="blue-aether-interior-mapid-proposal-v1" and
         plan["scope"]=="extended_qa_number_space_only" and EXACT_BLOB.fullmatch(plan["documented_main_snapshot"]),
         "invalid proposal schema or scope")
    legacy=data[DPATH].decode("utf-8")
    need("| Alola | 0 alocados |" in legacy and "999 é o teto operacional" in legacy,
         "central legacy policy changed; do not infer production approval")
    central=parse(data[RPATH])
    present=validate(central)
    alola=load_json(data[CPATH])
    need(alola.keys()=={"schema","plan","maps","roles"} and isinstance(alola["maps"],list),"bad reference ledger")
    rows={r["id"]:r for r in alola["maps"]}
    led_keys={r["key"] for r in alola["maps"]}
    need(len(rows)==len(led_keys)==len(alola["maps"]) and
         all(type(n) is int and 6000<=n<=6999 and present.get(n)==r["key"] and
             r["state"]=="reference_only" for n,r in rows.items()),"Alola registry/ledger disagreement")
    need({n for n,k in present.items() if k.startswith("alola:")}==set(rows),"Alola ledger is incomplete")
    need(tuple(plan["alola_block"])==BLOCKS["alola"]==(6000,6999) and
         plan["do_not_reuse"]==sorted(PROTECTED),"protected owner block or Aether IDs changed")
    for n,k in PROTECTED.items():
        need(present.get(n)=="alola:usum:"+k and
             central["maps"][present[n]]["state"]=="reserved","existing Aether identity changed")
    free=[]
    lo,hi=BLOCKS["alola"]
    offline_claimed=set(present)|set(rows)|{int(x) for x in central["quarantine"]}
    for n in range(lo,hi+1):
        if n not in offline_claimed:
            free.append(n)
    entries=plan["entries"]
    need(isinstance(entries,list) and len(entries)==len(FIXTURES)==4 and len(free)>=4,"four detached interiors required")
    candidates=[]
    for e,(fixture,(_receipt,_id_field,parent,floor,suffix,cap,run)) in zip(entries,FIXTURES.items(),strict=True):
        need(e.keys()=={"key","label","fixture","floor","placement_reference_only","proposed_id","status",
                        "sha_kanto","capture","actions_run"} and isinstance(e["label"],str) and e["label"] and
             e["fixture"]==fixture and e["floor"]==floor and e["placement_reference_only"]==parent and
             e["capture"]=="https://www.serebii.net/pokearth/maps/alola/"+cap and
             e["actions_run"]==run and re.fullmatch(r"[a-f0-9]{64}",e["sha_kanto"]),
             "wrong independent Aether floor, visual evidence, or known source receipt")
        key,n=e["key"],e["proposed_id"]
        need(KEY.fullmatch(key) and key=="alola:usum:aether_paradise_"+suffix and
             key not in led_keys and key not in central["maps"],"interior stable key is not unassigned")
        need(type(n) is int and lo<=n<=hi and n not in offline_claimed and n not in candidates and
             n not in PROTECTED and e["status"]=="proposed_not_reserved","claimed/out-of-range/duplicate/activated proposal")
        candidates.append(n)
    need(candidates==free[:4],"not the first four clean numbers in this reviewed sparse snapshot")
    return {"protected_existing_aether_ids":PROTECTED,"alola_existing_register_rows":len(rows),
            "existing_ledger_rows_with_reconciled_owner":len(alola["maps"]),
            "all_existing_registry_records_preserved":len(present),
            "quarantined_ids_preserved":len(central["quarantine"]),
            "block_numeric_size":hi-lo+1,"candidate_ids":candidates,"registry_conflicts":[],
            "source_sha256":{p:sha256(b).hexdigest() for p,b in data.items()}}


def fixtures(plan,frlg):
    names={}
    for row in plan["entries"]:
        proc,field,*_tail=FIXTURES[row["fixture"]]
        r=proc(frlg)
        need(r.get(field,False) is None and r["events"]==r["transfers"]==r["new_ids"]==0 and
             not r["installed"] and not r["native"] and (frlg is None or r["sha256"]==row["sha_kanto"]),
             "an interior is no longer the exact closed unassigned fixture")
        names[row["fixture"]]=r["sha256"]
    return names


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError("refused unexpected redirect during same-repo evidence read")


def github(endpoint):
    need(os.environ.get("GITHUB_REPOSITORY")==REPO and os.environ.get("GITHUB_ACTIONS")=="true" and
         os.environ.get("RUNNER_OS")=="Linux" and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and
         os.environ.get("GITHUB_REF")=="refs/heads/qa/mapid-alola-aether-id-proposal",
         "live check runs only in the isolated read-only GitHub workflow")
    need(endpoint.startswith("/") and ".." not in endpoint and "#" not in endpoint,"unexpected API route")
    request=Request("https://api.github.com/repos/"+REPO+endpoint,headers={
        "Accept":"application/vnd.github+json","User-Agent":"Blue-Aether-ReadOnly-MapID-Report",
        "Authorization":"Bearer "+os.environ["GH_TOKEN"],"X-GitHub-Api-Version":"2022-11-28"})
    with build_opener(NoRedirect()).open(request,timeout=18) as response:
        raw=response.read(3_200_001)
    need(len(raw)<=3_200_000,"API response exceeds safe proof size")
    return load_json(raw)


def pages(route):
    sep="&" if "?" in route else "?"
    found=[]
    for p in range(1,9):
        records=github(route+sep+"per_page=100&page="+str(p))
        need(type(records) is list and len(records)<=100,"malformed PR page")
        found.extend(records)
        if len(records)<100:
            return found
    raise ValueError("too many API rows for complete review; fail closed")


def pr_heads(records):
    pairs={(x["number"],x["head"]["sha"]) for x in records}
    need(len(pairs)==len(records) and all(type(n) is int and n>0 and EXACT_BLOB.fullmatch(sha) for n,sha in pairs),
         "open PR list duplicated or invalid")
    return sorted(pairs)


def claim(text):
    return bool(ID_RX.search(text) or KEY_RX.search(text))


def scan_file(f,full_blob):
    path=f["filename"]
    if f["status"]=="removed":
        return False,False
    if claim(path):
        return True,False
    patch=f.get("patch") or ""
    lines=[l[1:] for l in patch.splitlines() if l.startswith("+") and not l.startswith("+++")]
    if any(claim(l) for l in lines):
        return True,False
    if not MAYBE_LEDGER.search(path) or f["additions"]==0 or len(lines)==f["additions"]:
        return False,False
    sha=f["sha"]
    need(EXACT_BLOB.fullmatch(sha),"invalid missing-patch blob ref")
    raw=full_blob(sha)
    # Binary source maps/indices require real target ownership audit later, not guessed IDs.
    need(b"\0" not in raw and not path.lower().endswith(".rxdata"),
         "unread binary PR map ownership, cannot report zero source conflicts")
    return claim(raw.decode("utf-8")),True


def live_review(plan):
    before=github("/git/ref/heads/main")["object"]["sha"]
    need(EXACT_BLOB.fullmatch(before),"main ref invalid")
    for path,sha in plan["sources"].items():
        actual=github("/contents/"+quote(path,safe="/")+"?ref="+before)
        need(actual.get("sha")==sha,"current main policy/ledger digest changed: "+path)
    open_first=pr_heads(pages("/pulls?state=open"))
    conflicts=[]
    files=0
    fallbacks=0
    blobs={}
    def full_blob(sha):
        if sha not in blobs:
            entry=github("/git/blobs/"+sha)
            need(entry.get("sha")==sha and entry["encoding"]=="base64","wrong missing-patch blob")
            raw=b64decode(entry["content"])
            need(digest(raw)==sha,"missing-patch blob bytes differ")
            blobs[sha]=raw
        return blobs[sha]
    for number,head in open_first:
        rows=pages("/pulls/"+str(number)+"/files")
        files+=len(rows)
        for f in rows:
            hit,fallback=scan_file(f,full_blob)
            fallbacks+=fallback
            if hit:
                conflicts.append([number,f["filename"]])
    need(not conflicts,"unreviewed text/file conflict in open PRs: "+json.dumps(conflicts))
    need(open_first==pr_heads(pages("/pulls?state=open")) and before==github("/git/ref/heads/main")["object"]["sha"],
         "main or open PR snapshot changed during read; recheck before proposing")
    return {"live_main_snapshot":before,"open_prs_checked":len(open_first),"open_pr_files_checked":files,
            "untruncated_blob_fallback_reads":fallbacks,"open_pr_conflicts":conflicts}


class ProposalTests(unittest.TestCase):
    def setUp(self):
        self.plan=load_json(PLAN.read_bytes())
        self.data=read_local(self.plan)

    def test_read_only_candidates_and_preserve_every_record(self):
        before=deepcopy((self.plan,self.data))
        out=check(self.plan,self.data)
        self.assertEqual(out["candidate_ids"],[6094,6095,6096,6097])
        self.assertEqual(out["alola_existing_register_rows"],94)
        self.assertEqual(out["all_existing_registry_records_preserved"],952)
        self.assertEqual((self.plan,self.data),before)

    def test_refuse_existing_and_duplicate_or_foreign_mapids(self):
        for n in (6088,6089,6090,6091,6095,6000,7000,999,True):
            p=deepcopy(self.plan)
            p["entries"][0]["proposed_id"]=n
            with self.subTest(n=n),self.assertRaisesRegex(ValueError,"claimed"):
                check(p,self.data)

    def test_refuse_full_registry_or_quarantined_candidate(self):
        reg=parse(self.data[RPATH])
        reg["quarantine"]["6094"]="fixture:held"
        changed={**self.data,RPATH:json.dumps(reg).encode()}
        with self.assertRaisesRegex(ValueError,"claimed"):
            check(self.plan,changed)

    def test_refuse_claiming_this_plan_is_reserved(self):
        self.plan["entries"][0]["status"]="reserved"
        with self.assertRaisesRegex(ValueError,"activated"):
            check(self.plan,self.data)

    def test_current_registry_bytes_and_distinct_fixtures(self):
        self.assertEqual(len(set(fixtures(self.plan,None).values())),4)
        self.plan["sources"][CPATH]="f"*40
        with self.assertRaisesRegex(ValueError,"moved"):
            read_local(self.plan)

    def test_scan_pr_positive_or_truncated_mapid_evidence(self):
        row={"filename":"data/regions/alola.json","status":"added","additions":3,"sha":"f"*40}
        self.assertEqual(scan_file(row,lambda _:b'{"id": 6096}'),(True,True))
        self.assertEqual(scan_file(row,lambda _:b'{"id": 1074}'),(False,True))
        self.assertEqual(scan_file({**row,"patch":"+Map6094.rxdata"},lambda _:b""),(True,False))
        self.assertEqual(scan_file({**row,"filename":"Game/Data/Map6097.rxdata"},lambda _:b""),(True,False))
        self.assertEqual(scan_file({**row,"status":"removed","patch":"-6094"},lambda _:b""),(False,False))


if __name__=="__main__":
    a=ArgumentParser(description=__doc__)
    a.add_argument("--frlg",type=Path)
    a.add_argument("--github-live",action="store_true")
    a.add_argument("--self-test",action="store_true")
    args=a.parse_args()
    if args.self_test and not unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(ProposalTests)).wasSuccessful():
        raise SystemExit(1)
    plan=load_json(PLAN.read_bytes())
    data=read_local(plan)
    out=check(plan,data)
    out["interior_fingerprints"]=fixtures(plan,args.frlg)
    if args.github_live:
        out.update(live_review(plan))
    else:
        out["live_open_pr_inventory_checked"]=False
    need(read_local(plan)==data,"a registry byte changed")
    out.update({"actual_reservations":0,"allocated_ids":0,"registry_writes":0,
                "game_activity":False,"target_installer_examined":False,"native":False,
                "status":"proposal_not_reserved","change_ready":False})
    print("MAPID_ALOLA_AETHER_ID_PROPOSAL_CONFLICT_REPORT "+json.dumps(out,sort_keys=True))
