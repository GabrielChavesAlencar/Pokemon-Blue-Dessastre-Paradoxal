"""Export ONLY authored Blue preview location data from a pinned checkout.

Usage from the repository root: python site/scripts/export-kalos-location-preview.py
The source commit must already exist locally. No game files or graphics are read.
"""
import ast
import json
from pathlib import Path
import re
import subprocess

REV = "0af3d78126e0a2adb08498410592ebb2d92fd80b"
ROOT = Path(__file__).resolve().parents[2]

def source(path):
    return subprocess.check_output(["git", "show", f"{REV}:{path}"], cwd=ROOT, text=True)

def vars_of(path):
    values = {}
    for stmt in ast.parse(source(path)).body:
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            try:
                # Map keys such as ICE_AREA may be an already-defined constant.
                expr = ast.parse(ast.unparse(stmt.value), mode="eval")
                class Replace(ast.NodeTransformer):
                    def visit_Name(self, node):
                        val = values.get(node.id)
                        return ast.copy_location(ast.Constant(val), node) if isinstance(val, str) else node
                values[stmt.targets[0].id] = ast.literal_eval(Replace().visit(expr).body)
            except (ValueError, TypeError):
                pass
    return values

def main():
    atlas = source("docs/KALOS_KD05_ATLAS_VISUAL_E_TILES_KANTO.md")
    areas = {}
    def add(key, name):
        return areas.setdefault(key, {"id": key.lower(), "name": name, "methods": []})
    for key, name in re.findall(r"^\| (C\d\d) \| ([^|]+) \|", atlas, re.M):
        add(key, name)
    for i in range(1, 23):
        add(f"R{i:02}", f"Rota {i}")
    for key, name in {
        "QUARTO":"Quarto em Vaniville", "TERREO":"Casa em Vaniville",
        "FLORESTA":"Floresta de Santalune","CONNECTING":"Caverna Conexão",
        "GLITTERING":"Caverna Cintilante","REFLECTION":"Caverna Reflexo",
        "FROST_ENTRADA":"Frost Cavern · entrada","FROST_INTERIOR":"Frost Cavern · interior",
        "LOST_HOTEL_NORTE":"Lost Hotel · norte","LOST_HOTEL_SUL":"Lost Hotel · sul",
        "VITORIA_ENTRADA":"Victory Road · entrada","VITORIA_GALERIA_ALTA":"Victory Road · galeria alta",
        "VILA_POKEMON":"Vila Pokémon","R12_OESTE":"Rota 12 · oeste","R12_LESTE":"Rota 12 · leste",
    }.items():
        add(key, name)
    files = {}
    def from_file(stem, constant, method, aliases=None, single=None):
        path = f"scripts/regions/kalos_{stem}.py"
        if path not in files:
            files[path] = vars_of(path)
        value = files[path][constant]
        entries = {single: value} if single else value
        for group, rows in entries.items():
            key = (aliases or {}).get(group, group)
            row = areas[key]
            slots = [[name, lo, hi, weight] for weight, name, lo, hi in rows]
            if sum(s[3] for s in slots) != 100 or not all(0 < s[1] <= s[2] <= 100 for s in slots):
                raise ValueError(f"Invalid authored table: {path}:{group}")
            row["methods"].append({"label": method, "slots": slots})
            row.setdefault("sources", []).append(path)
    for stem, const in [("opening_battle_data","ENCOUNTERS"),("geosenge","GRASS"),
                        ("autumn_routes","LAND"),("pokemon_village","LAND"),("final_routes","LAND")]:
        from_file(stem, const, "Grama")
    for stem, const, method, key in [
        ("couriway","LAND","Grama","R18"),("snowbelle_approach","LAND","Grama","R19"),
        ("connecting","CAVE_TABLE","Caverna","CONNECTING"),("glittering","CAVE","Caverna","GLITTERING"),
        ("reflection","CAVE_TABLE","Caverna","REFLECTION"),("pokemon_village","WATER","Surf","VILA_POKEMON"),
        ("route12_surf","WATER","Surf","R12_OESTE"),("route12_surf","GOOD_ROD","Vara boa","R12_OESTE"),
        ("coumarine_coast","GRASS","Grama","R12_LESTE"),("laverre_trail","GRASS","Grama","R14"),
        ("laverre_trail","SURF","Surf","R14"),
    ]:
        from_file(stem,const,method,single=key)
    for stem in ["lost_hotel","victory_road"]:
        from_file(stem,"CAVE","Caverna")
    path = "scripts/regions/kalos_frost_cavern.py"
    frost = vars_of(path)
    from_file("frost_cavern","CAVE","Caverna",aliases={frost["ICE_AREA"]:"FROST_INTERIOR"})
    original = json.loads(source("data/regions/kalos/opening-original-layouts.json"))
    for key in ("QUARTO","TERREO","VANIVILLE"):
        obj = original[key]
        # A simple diagram of author-owned block/walk/exit geometry. Never export tile IDs.
        if obj["expected_walls"]:
            grid = obj["expected_walls"]
        else:
            grid = [["#" if tile[0] in (808,809) else "H" if tile[1]>=1900 else
                     "." if 400<=tile[0]<=410 else "G" for tile in row]
                    for row in obj["local_tile_slots"]]
            for link in obj["links"].values():
                x,y=link["trigger"]
                grid[y][x]="D"
        areas["C01" if key=="VANIVILLE" else key]["diagram"] = ["".join(row) for row in grid]
    assert len(areas) >= 50 and sum(bool(a["methods"]) for a in areas.values()) >= 20
    dest = ROOT / "site/public/data/kalos-locations-preview.json"
    dest.write_text(json.dumps({"schema":1,"revision":REV,"areas":list(areas.values())},
                               ensure_ascii=False,separators=(",",":"))+"\n", encoding="utf8")

if __name__ == "__main__":
    main()
