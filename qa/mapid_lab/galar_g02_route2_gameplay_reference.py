"""Validates the source reference ledger using the exact approved stock assets."""
import hashlib,json,re,sys
from pathlib import Path
FILES={"pokemon.txt":"039f1ec8e19aa0cd3328793ffeaf83a68ca9baef","pokemon_forms.txt":"b703f11f190adf4dbf0aaf63e407a736fd77425f",
       "moves.txt":"5f5f330bbbe8e886ea00e95c5c9c52fc7e9ed9d3","items.txt":"60a775df6b53c673a63b01bf662e86c27c91504e"}
def check(value,detail):
    if not value:raise ValueError(detail)
def source(folder,name):
    p=folder/name
    raw=p.read_bytes()
    check(hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==FILES[name],"wrong exact PBS "+name)
    text=raw.decode("utf-8-sig")
    starts=list(re.finditer(r"^\[([^\]]+)\][ \t]*(?:#.*)?\r?$",text,re.M))
    return {v[1]:text[v.end():starts[i+1].start() if i+1<len(starts) else None]
            for i,v in enumerate(starts)}
def rows(entries,species,forms):
    seen=set()
    for x in entries:
        k=x["species"];f=x["form"]
        check(k in species and (k,f) not in seen and 0<x["min"]<=x["max"]<=100 and 0<x["weight"]<=100,"invalid ranked encounter")
        check(f==0 or (k,f)==("ZIGZAGOON",1) and "FormName = Galarian" in forms.get("ZIGZAGOON,1",""),"wrong regional form")
        seen.add((k,f))
    check(sum(x["weight"] for x in entries)==100,"table must be conditional and total 100")
def main(base):
    root=Path(__file__).parent
    doc=json.loads((root/"galar_route02_swsh_reference.json").read_text(encoding="utf8"))
    check(doc["map_id"]==7012 and doc["native_activation"] is False and len(doc["provenance"])==2,
          "read-only reference must not install map, events or encounters")
    species,forms,moves,items=(source(base,n) for n in FILES)
    for v in doc["shared"].values():rows(v,species,forms)
    for k,only,other in (("sword","SEEDOT","LOTAD"),("shield","LOTAD","SEEDOT")):
        for v in doc["edition_specific"][k].values():
            rows(v,species,forms)
            actual={r["species"]:r["weight"] for r in v}
            check(actual.get(only)==20 and other not in actual,"edition-only species were merged or swapped")
    check(all(r["max"]<=7 for k,v in doc["shared"].items() if k.startswith("early_") for r in v) and
          all(r["min"]>=37 for k,v in doc["shared"].items() if k.startswith("late_") for r in v),"late lake pool entered first visit")
    check(all(w["species"] in species and w["regenerates"] is False for w in doc["static_wanderers"]),
          "one-time Pokémon must not enter grass rates")
    hop=doc["hop"]
    check(hop["outdoors_only"] and hop["story_allows_natural_loss"] and hop["cash_if_win"]==640 and
          [t[0] for t in hop["first_team"]]==["WOOLOO","ROOKIDEE"] and
          {s:t[0] for s,t in hop["by_player_starter"].items()}==
           {"GROOKEY":"SOBBLE","SCORBUNNY":"GROOKEY","SOBBLE":"SCORBUNNY"},
          "exact story roster or loss allowance changed")
    for roster in [t["team"] for t in doc["trainers"]]+[hop["first_team"],list(hop["by_player_starter"].values())]:
      for mon,level,ms in roster:
        check(mon in species and 0<level<100 and len(ms)<=4 and all(x in moves for x in ms),"trainer team no longer valid in stock")
    pay=doc["item_bindings"]["PAYBACK"]
    psy=doc["item_bindings"]["PSYCHOCUT"]
    check(pay["exact_stock_key"]=="TM66" and psy["exact_stock_key"] is None and
          "Move = PAYBACK" in items["TM66"] and "Move = CHARGEBEAM" in items["TM57"] and
          "Move = ROCKPOLISH" in items["TM69"] and not any("Move = PSYCHOCUT" in row for row in items.values()),
          "reserved TM numbers or move aliases collided; don't award a different move")
    check(set(doc["story_item_bindings"]).isdisjoint(items) and all(x is None for x in doc["story_item_bindings"].values()),
          "story gift keys require a generation-specific reservation")
    print("MAPID_GALAR_G02_R02_GAMEPLAY_REFERENCE_OK pools=9 trainers=3 hop_variants=3 galarian_zigzagoon=true wrong_tm_numbers_blocked=true mounted=false")
if __name__=="__main__":
    main(Path(sys.argv[1]))
