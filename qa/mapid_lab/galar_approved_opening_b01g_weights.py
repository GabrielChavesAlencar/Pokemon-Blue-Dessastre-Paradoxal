"""Pinned reference weights for Galar Route 1: source-only, no native mount."""
import json
from pathlib import Path
import sys
from galar_approved_opening_b01d_encounters import MAP, UPSTREAM, import_pkhex

# Manually transcribed from the Route 1 section of Kaphotics' original dumps.
# These four sources are datamined tables for the same two edited releases.
PROVENANCE = {
  "sword": {"hidden_grass":"https://pasted.drakeerv.com/dghKRg8B",
            "visible_grass":"https://pasted.drakeerv.com/g1WMYbSn"},
  "shield":{"hidden_grass":"https://pasted.drakeerv.com/AMjt66me",
            "visible_grass":"https://pasted.drakeerv.com/x3XrdcHH"},
}
WEIGHTS = {
  "hidden_grass":{"SKWOVET":40,"BLIPBUG":30,"CATERPIE":15,"GRUBBIN":10,"HOOTHOOT":5},
  "visible_grass":{"SKWOVET":50,"ROOKIDEE":30,"WOOLOO":15,"NICKIT":5},
}

def merge(tables):
    if set(tables) != set(PROVENANCE):
        raise ValueError("missing or extra edition")
    result = {}
    for edition, methods in tables.items():
        if set(methods) != set(WEIGHTS):
            raise ValueError("missing or extra encounter method")
        result[edition] = {}
        for method, table in methods.items():
            chart = WEIGHTS[method]
            expected_levels = (2,5) if method == "hidden_grass" else (3,6)
            if (table["min_level"],table["max_level"]) != expected_levels:
                raise ValueError("level range mismatch")
            if any(type(w) is not int or not 1<=w<=100 for w in chart.values()) or sum(chart.values())!=100:
                raise ValueError("invalid sum or weight")
            slots=table["slots"]
            if len(slots)!=len(chart) or {s["species"] for s in slots}!=set(chart):
                raise ValueError("PKHeX species set != datamined weights")
            if any(s["form"]!=0 or s["weight"] is not None for s in slots) or table["step_rate"] is not None:
                raise ValueError("unexpected prior encounter configuration")
            result[edition][method] = {
              "source_dump":PROVENANCE[edition][method],
              "source_pkhex_blob":table["blob"],
              "level_range":list(expected_levels),
              "step_rate":None,
              "slots":[dict(s,weight=chart[s["species"]]) for s in slots],
            }
    return result

def main(snapshot,out):
    if out.exists():
        raise ValueError("proof will not overwrite an existing file")
    src = import_pkhex(snapshot)
    result=merge(src)
    assert all(sum(s["weight"] for s in r["slots"]) == 100
               and r["step_rate"] is None for e in result.values() for r in e.values())
    invalid=import_pkhex(snapshot)
    invalid["shield"]["hidden_grass"]["slots"][0]["species"]="PIKACHU"
    try:
        merge(invalid)
    except ValueError:
        pass
    else:
        raise AssertionError("foreign slot passed")
    out.write_text(json.dumps(dict(map_id=MAP,pkhex_revision=UPSTREAM,tables=result,
                       mounted=False,native=False,spawn_enabled=False),indent=2)+"\n")
    print("MAPID_GALAR_G01G_ROUTE01_WEIGHTS_OK editions=2 methods=2 sum_each=100 step_rate=unknown native=false mounted=false")

if __name__ == "__main__":
    if len(sys.argv)!=3:
        raise SystemExit("usage: runner SNAPSHOT NEW_RECEIPT")
    main(*map(Path,sys.argv[1:]))
