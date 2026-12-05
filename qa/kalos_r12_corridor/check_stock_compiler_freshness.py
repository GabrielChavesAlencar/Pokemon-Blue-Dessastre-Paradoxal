"""Static + synthetic mtime boundary; no game executable, runtime, or manifest."""
import argparse
from hashlib import sha1,sha256
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import zlib

from server.ruby_marshal import loads

RECIPE="373fccf77f6ee08d6aec00f288531dec65a9e0f5"
STOCK="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
STOCK_SCRIPTS="0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35"


def need(ok,message):
    if not ok:
        raise ValueError(message)


def head(path):
    return subprocess.check_output(["git","-C",str(path),"rev-parse","HEAD"],text=True).strip()


def mtime_case_threshold(pbs,data,comparator):
    need(comparator==">=","unexpected embedded compiler rule")
    return max(int(p.stat().st_mtime) for p in pbs)>=max(int(p.stat().st_mtime) for p in data)


def embedded(stock):
    raw=(stock/"Data/Scripts.rxdata").read_bytes()
    need(sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==STOCK_SCRIPTS,"wrong stock script blob")
    rows=loads(raw)
    need(type(rows) is list and len(rows)<1000,"unknown scripts archive")
    scripts=[]
    for row in rows:
        need(type(row) is list and len(row)==3 and isinstance(row[2],bytes),"unexpected stock script row")
        if row[2]:
            scripts.append(zlib.decompress(row[2]).decode("utf8",errors="replace"))
    checks=[s for s in scripts if "latestTextTime" in s and "latestDataTime" in s and "compile_all(mustCompile)" in s]
    need(len(checks)==1,"could not find one stock compiler freshness rule")
    source=checks[0]
    comparisons=re.findall(r"latestTextTime\s*(>=|>)\s*latestDataTime",source)
    need(comparisons==[">="] and len(re.findall(r"\.mtime\.to_i",source))>=2,
         "pinned stock compiler uses a different freshness rule")
    p=[s for s in scripts if "Data/PluginScripts.rxdata" in s and "def self.compilePlugins" in s]
    need(len(p)==1 and "meta.delete(:dir)" in p[0] and "File.mtime" in p[0] and
         "Marshal.dump(scripts, f)" in p[0],"could not verify stock plugin cache contract")
    return comparisons[0]


def check_recipe(recipe):
    launch=(recipe/"scripts/launch_game.py").read_text(encoding="utf8")
    prepare=(recipe/"scripts/mapid_windows/runtime_prepare.py").read_text(encoding="utf8")
    deploy=(recipe/"scripts/mapid_windows/deployment.py").read_text(encoding="utf8")
    setup=(recipe/"scripts/mapid_windows/BlueMapIDLabSetup.cs").read_text(encoding="utf-8-sig")
    prefix=next(line for line in launch.splitlines() if 'prefix="if File.file?' in line)
    need("$DEBUG = true" in prefix and "File.delete" in prefix and "$full_compile" not in prefix,
         "recipe bootstrap now forces compiler differently")
    need('scripts.write_bytes(prior)' in prepare and 'File.binwrite("{RECEIPT}"' in prepare and
         "PluginManager.runPlugins" in prepare and "Compiler.main" in prepare and
         "plain(game/rel).unlink()" in prepare,"compiler checkpoint/cleanup contract changed")
    need('{"size":path.stat().st_size,"sha256":digest(path)}' in deploy and 'sort_keys=True' in deploy,
         "manifest has a different coverage/canonical order")
    need('key.StartsWith("PYTHON",StringComparison.OrdinalIgnoreCase)' in setup and
         'env["PYTHONHASHSEED"]' not in setup,"portable process hash seed handling changed")


def prove(comparator):
    with TemporaryDirectory(prefix="kalos-compiler-mtime-qc-") as tmp:
        a,b=Path(tmp)/"same-pbs",Path(tmp)/"same-data"
        a.write_bytes(b"unchanged PBS bytes")
        b.write_bytes(b"unchanged compiled bytes")
        digest=lambda:[sha256(p.read_bytes()).hexdigest() for p in (a,b)]
        initial=digest()
        for pa,pb,expected in ((1_700_000_001,1_700_000_002,False),
                               (1_700_000_002,1_700_000_002,True),
                               (1_700_000_003,1_700_000_002,True)):
            os.utime(a,(pa,pa))
            os.utime(b,(pb,pb))
            need(digest()==initial and mtime_case_threshold([a],[b],comparator) is expected,
                 "fixture not discriminating freshness with unchanged bytes")


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("recipe",type=Path)
    ap.add_argument("stock",type=Path)
    args=ap.parse_args()
    need(head(args.recipe)==RECIPE and head(args.stock)==STOCK,"unexpected input Git revision")
    check_recipe(args.recipe)
    prove(embedded(args.stock))
    print("KALOS_991_STOCK_COMPILER_FRESHNESS_FORENSIC_OK stock_exact=1 mtime_cases=3 payload_equal=1 "
          "recipe_requests_debug_only=1 manifest_mtime=0 executed_engine=0 cause_proven=0")


if __name__=="__main__":
    main()
