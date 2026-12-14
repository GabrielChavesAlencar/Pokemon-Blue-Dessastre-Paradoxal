"""Produce signed candidate-only activation sources; don't launch or arm a game."""
from hashlib import sha1,sha256
import json,os,sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
PINNED={
 "GalarRoute2HopCheckpoint.rb":"55d58f7ee11445c1ec7b40631db892d37f174804",
 "GalarRoute2AfterBattle.rb":"6dd9b7f7ae1ef5962e3de3861d5fe3649a92318c",
}
def dd(x):return sha256(x).hexdigest()
def gb(x):return sha1(f"blob {len(x)}\0".encode()+x).hexdigest()
def ck(ok,msg):
    if not ok:raise ValueError(msg)
def safe_pin(x):
    return isinstance(x,str) and len(x)==64 and all(v in "abcdef0123456789" for v in x)
def swap(raw,old,new):
    ck(raw.count(old)==1,"unexpected candidate source pin anchor")
    return raw.replace(old,new,1)

def build(world,out):
    tmp=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.parent.resolve()==tmp and not out.exists(),
       "fresh hosted scratch only")
    base=(world/"receipt.json").read_bytes()
    row=json.loads(base)
    ck(row["rekey_route2_for_scratch"] is True and not any(row[k] for k in
       ("r02_story_armed","native","mounted","installer","launcher_linked")),"not the verified unarmed Route 2 world")
    def exact(p):
        q=world/p; data=q.read_bytes()
        ck(q.resolve().is_relative_to(world.resolve()) and not q.is_symlink() and dd(data)==row["files"][p],
           "candidate source drift: "+p)
        return data
    scene=json.loads(exact("Runtime/route2-signed-seats.json"))
    rail=json.loads(exact("Runtime/rail-cohort-receipt.json"))
    catalog=json.loads(exact("Runtime/route2-catalog-receipt.json"))
    ck(catalog["preserved_first_hop"] and catalog["stock_changed"]==0 and scene["five_actions"] and
       scene["before_verified"] and len(scene["contacts"])==5,"invalid exact compiled prerequisites")
    story_rev=scene["story_revision"]; rail_rev=rail["journey_digest"]
    ck(safe_pin(story_rev) and safe_pin(rail_rev) and story_rev!=rail_rev,"invalid candidate pin names")
    pins={}
    result={}
    raw=exact("Runtime/GalarRoute2Story.rb")
    ck(dd(raw)==scene["story_code_sha256"] and b"BlueGalarRailEngineEnvelope.sha256" in raw and b'require "digest"' not in raw,
       "unsigned Route2 story source")
    story_clause=("  REVISION_PINS={"+json.dumps(story_rev)+"=>"+json.dumps(story_rev)+"}.freeze").encode()
    result["GalarRoute2Story.rb"]=swap(raw,b"  REVISION_PINS={}.freeze",story_clause)
    for n,b in PINNED.items():
        raw=(ROOT/"scripts/regions"/n).read_bytes()
        ck(gb(raw)==b,"imported Route 2 callback is not the reviewed exact version")
        result[n]=swap(raw,b"  PINS={}.freeze",("  PINS={"+json.dumps(story_rev)+"=>true}.freeze").encode())
    result["GalarRoute2Session.rb"]=(ROOT/"scripts/regions/GalarRoute2Session.rb").read_bytes()
    ck(b"chapter.route2_ready? == true" in result["GalarRoute2Session.rb"],"unverified Route2 source gate")
    result["GalarFirstRailJourney.rb"]=swap(exact("Runtime/GalarFirstRailJourney.rb"),b"  PINS={}.freeze",
       ("  PINS={"+json.dumps(rail_rev)+"=>"+json.dumps(rail_rev)+"}.freeze").encode())
    campaign=(ROOT/"scripts/battle_polish/Campaign.rb").read_bytes()
    ck(gb(campaign)=="c6fd16fb2ab0d920a46ff0403693cd02a768c56e","existing Campaign source differs")
    hop=b"defined?(BlueGalarFirstHopBattle) && BlueGalarFirstHopBattle.authored_opponents?(args[4])"
    r02=b"defined?(BlueGalarRoute2HopCheckpoint) && BlueGalarRoute2HopCheckpoint.authored_opponents?(args[4])"
    r03=b"defined?(BlueGalarMotostokeHopOpponent) && BlueGalarMotostokeHopOpponent.authored_opponents?(args[4])"
    bede=b"defined?(BlueGalarFirstMineBedeOpponent) && BlueGalarFirstMineBedeOpponent.authored_opponents?(args[4])"
    route3=b"defined?(BlueGalarRoute3Trainers) && BlueGalarRoute3Trainers.authored_opponents?(args[4])"
    campaign=swap(campaign,hop,b"("+hop+b") || ("+r02+b") || ("+r03+b") || ("+bede+b") || ("+route3+b")")
    line=b"      value=super\n      return value unless BlueCampaign.active?"
    cash=b"      return value if defined?(BlueGalarRoute2HopCheckpoint) && BlueGalarRoute2HopCheckpoint.authored_payout?(self)\n"
    r03_cash=b"      return value if defined?(BlueGalarMotostokeHopOpponent) && BlueGalarMotostokeHopOpponent.authored_payout?(self)\n"
    bede_cash=b"      return value if defined?(BlueGalarFirstMineBedeOpponent) && BlueGalarFirstMineBedeOpponent.authored_payout?(self)\n"
    route3_cash=b"      return value if defined?(BlueGalarRoute3Trainers) && BlueGalarRoute3Trainers.authored_payout?(self)\n"
    result["Campaign.route2-qa.rb"]=swap(campaign,line,b"      value=super\n"+cash+r03_cash+bede_cash+route3_cash+b"      return value unless BlueCampaign.active?")
    out.mkdir()
    for k,v in result.items():
        ck(b"require \"digest\"" not in v and b"require \"json\"" not in v,"foreign embedded dependency "+k)
        (out/k).write_bytes(v)
        pins[k]=dd(v)
    manifest={"world_sha256":dd(base),"route2":story_rev,"rail":rail_rev,"source_pins":pins,"armed":False,
      "native":False,"installer":False,"requires_exact_game_loader":True}
    (out/"receipt.json").write_text(json.dumps(manifest,sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G02_SCOPED_ACTIVATION_SOURCES_OK route2=4 rail=1 campaign=1 native=false armed=false")

if __name__=="__main__":
    build(*map(Path,sys.argv[1:]))
