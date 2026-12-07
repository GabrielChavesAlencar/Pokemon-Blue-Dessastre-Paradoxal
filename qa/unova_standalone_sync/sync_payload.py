"""Dry-run-only source sync unless a new, explicit output file is requested."""
import argparse
import ast
import base64
from bisect import bisect_left, bisect_right
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re


BAT="RUN_UNOVA_MAPIDS.bat"
DRIFT={"scripts/regions/install_hoenn.py","scripts/regions/sinnoh_shared.py"}
BUNDLE=re.compile(rb'^BUNDLE_B64 = \(\r\n((?:    "[A-Za-z0-9+/=]+"\r\n)+)\)',re.M)
LINES=re.compile(rb'    "([A-Za-z0-9+/=]+)"\r\n')
DELIM=b"::BEGIN_UNOVA_PAYLOAD\r\n"


def need(ok,why):
    if not ok:
        raise ValueError(why)


def unique(pairs):
    out={}
    for k,v in pairs:
        need(k not in out,"duplicate embedded key")
        out[k]=v
    return out


def decode(chunks):
    return base64.b64decode(b"".join(chunks),validate=True).decode("utf-8")


def spans(text):
    """Get top-level string-value spans without reformatting unrelated JSON."""
    d=json.JSONDecoder()
    i=0
    def look():
        nonlocal i
        while i<len(text) and text[i] in " \r\n\t":
            i+=1
        need(i<len(text),"unexpected end of payload")
        return text[i]
    need(look()=="{","missing payload object")
    i+=1
    found={}
    while True:
        look()
        key,i=d.raw_decode(text,i)
        need(type(key) is str and key not in found and look()==":","bad or duplicate bundle key")
        i+=1
        look()
        start=i
        value,i=d.raw_decode(text,i)
        need(type(value) is str,"non-text embedded payload")
        found[key]=(start,i)
        delimiter=look()
        i+=1
        if delimiter=="}":
            break
        need(delimiter==",","invalid JSON delimiter")
    need(not text[i:].strip(),"trailing embedded payload")
    return found


def replace_entry(chunks,path,source):
    raw=decode(chunks)
    start,end=spans(raw)[path]
    a,b=(len(raw[:i].encode("utf-8")) for i in (start,end))
    replacement=json.dumps(source,ensure_ascii=False).encode("utf-8")
    # Local JSON whitespace keeps the following base64 bytes aligned.
    replacement+=b" "*((b-a-len(replacement))%3)
    cuts=[0]
    for c in chunks:
        need(len(c)%4==0,"noncanonical base64 split")
        cuts.append(cuts[-1]+len(c))
    lo=bisect_right(cuts,(a//3)*4)-1
    hi=bisect_left(cuts,((b+2)//3)*4)
    need(0<=lo<hi<=len(chunks),"out-of-scope replacement")
    at=cuts[lo]//4*3
    window=base64.b64decode(b"".join(chunks[lo:hi]),validate=True)
    encoded=base64.b64encode(window[:a-at]+replacement+window[b-at:])
    return chunks[:lo]+[encoded[i:i+100] for i in range(0,len(encoded),100)]+chunks[hi:]


def sha(raw):
    return sha256(raw).hexdigest()


def synchronize(root):
    root=root.resolve(strict=True)
    bat_path=root/BAT
    need(bat_path.is_file() and not bat_path.is_symlink(),"missing regular source BAT")
    before=bat_path.read_bytes()
    match=list(BUNDLE.finditer(before))
    need(len(match)==1 and before.count(DELIM)==1 and b"\n" not in before.replace(b"\r\n",b""),
         "unexpected standalone loader, bundle or CRLF layout")
    match=match[0]
    chunks=LINES.findall(match[1])
    old=json.loads(decode(chunks),object_pairs_hook=unique)
    need(len(old)==32 and DRIFT<=old.keys(),"standalone dependency set differs")
    live={}
    for key in old:
        rel=PurePosixPath(key)
        need(str(rel)==key and not rel.is_absolute() and ".." not in rel.parts and
             rel.suffix in (".py",".json"),"unexpected non-source embedded member")
        file=root/rel
        need(file.resolve(strict=True)==file and file.is_file() and not file.is_symlink(),
             "missing or redirected source member")
        live[key]=file.read_text(encoding="utf-8")
    changed=sorted(k for k,v in old.items() if live[k]!=v)
    need(set(changed)<=DRIFT,"only the two audited Hoenn/Sinnoh leaves can be changed")
    for key in changed:
        chunks=replace_entry(chunks,key,live[key])
    after_json=json.loads(decode(chunks),object_pairs_hook=unique)
    need(list(after_json)==list(old) and after_json==live and
         [k for k in old if after_json[k]!=old[k]]==[k for k in old if k in changed],
         "sync changed a non-target member or did not use exact source bytes")
    payload=b'BUNDLE_B64 = (\r\n'+b"".join(b'    "'+c+b'"\r\n' for c in chunks)+b")"
    after=before[:match.start()]+payload+before[match.end():]
    _,tail=after.split(DELIM,1)
    ast.parse(tail.decode("utf-8"))
    return after,{"scope":"source-only-standalone-unova-sync","before_bat_sha256":sha(before),
                  "after_bat_sha256":sha(after),"entries":len(old),"changed":changed,
                  "unchanged_entries":len(old)-len(changed),"loader_and_runtime_tail_unchanged":True,
                  "source_sha256":{k:sha(live[k].encode("utf-8")) for k in changed},
                  "native":False,"release_created":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-root",type=Path,required=True)
    p.add_argument("--output",type=Path,help="optional new candidate; existing files are never overwritten")
    args=p.parse_args()
    after,report=synchronize(args.source_root)
    if args.output:
        with args.output.open("xb") as out:
            out.write(after)
    print("UNOVA_STANDALONE_SCOPED_SYNC",json.dumps({**report,"dry_run":args.output is None},sort_keys=True))


if __name__=="__main__":
    main()
