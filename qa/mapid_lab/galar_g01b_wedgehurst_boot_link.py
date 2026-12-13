"""Link exact Wedgehurst, encounter, and visual evidence into a scratch boot contract."""
from hashlib import sha256
import json,os,sys
from pathlib import Path

def digest(data):return sha256(data).hexdigest()
def need(ok,why):
    if not ok:raise ValueError(why)
def build(path_bundle,path_route,path_catalog,out):
    root=Path(__file__).resolve().parents[2]
    need(os.getenv("GITHUB_ACTIONS")=="true" and out.parent.is_dir() and not out.exists() and
         not out.resolve().is_relative_to(root),"scratch-only seal")
    raw_bundle=path_bundle.read_bytes()
    raw_route=path_route.read_bytes()
    raw_catalog=path_catalog.read_bytes()
    b,r,c=map(json.loads,(raw_bundle,raw_route,raw_catalog))
    need(c["source_map"]==digest(raw_route) and c["map"]==7011 and
        r["approved_map_base_sha256"]=="6b1aea56d138cc79dc30d2e4f5e50639ca12bc5fa1f247a45eac01e4c0144e07" and
        (c["added_rows"],c["changed_original_rows"],c["stock_land"])==(1,0,21),
        "compiled Land table is not derived from the signed opening")
    need(all(q["native"] is False and q["installer"] is False for q in (b,r,c)) and
         b["qa_center"]==7098 and b["active_load"] is False and b["dex_index"]==35 and
         b["upstream_start_not_included"]==[7000,7021],"not a detached Wedgehurst cohort")
    events=dict(b["events"])
    need(events[7011]==r["events"]==[7261,7262,7263,7264,7265] and len(r["route_1_grass"])==42 and
         len(set(tuple(pos) for pos in r["route_1_grass"]))==42,"wrong native Route 1 event/habitat witness")
    native=Path(root/"scripts/regions/GalarWedgehurstChapter.rb")
    plain=native.read_text("utf8")
    marker="  REVISIONS = {}.freeze"
    pin=b["chapter_readiness_digest"]
    need(plain.count(marker)==1 and len(pin)==64 and all(ch in "0123456789abcdef" for ch in pin) and
         "def self.install_native_observers!" in plain and "def route1_wild_ready?" in plain,
         "expected dormant native contract changed")
    patched=plain.replace(marker,"  REVISIONS = {"+json.dumps(pin)+"=>true}.freeze")
    followers=c["follows_reuse"]
    need(set(followers)=={"SKWOVET","ROOKIDEE","WOOLOO","NICKIT"} and
         all(v["path"]=="Graphics/Characters/Followers/"+k+".png" for k,v in followers.items()),
         "native sheet scope differs")
    out.mkdir()
    (out/"GalarWedgehurstChapter.rb").write_text(patched,encoding="utf8")
    boot=root/"scripts/regions/GalarWedgehurstPreviewBinding.rb"
    (out/boot.name).write_bytes(boot.read_bytes())
    (out/"wedgehurst_manifest.json").write_bytes(raw_bundle)
    (out/"receipt.json").write_text(json.dumps({
        "scope":"isolated Windows QA source, no live activation",
        "wedgehurst_manifest_sha":digest(raw_bundle),"signed_chapter_code_sha":digest(patched.encode()),
        "activation_code_sha":digest(boot.read_bytes()),"compile_receipt_sha":digest(raw_catalog),
        "route1_source_receipt_sha":digest(raw_route),"encounter_catalog_sha":c["candidate"],
        "expected_map_sha":b["maps"]["r01"]["sha256"],"follower_reuse":followers,
        "route1_grass":r["route_1_grass"],"native":False,"installer":False
    },sort_keys=True)+"\n",encoding="utf8")

if __name__=="__main__":
    build(*map(Path,sys.argv[1:]))
