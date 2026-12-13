"""Verify that the unified Unova QA catalog preserves each approved source Git blob."""
from hashlib import sha1
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
CAT=ROOT/"docs/unova/REDESENHOS_APROVADOS_202612.json"
spec=json.loads(CAT.read_text(encoding="utf8"))
rows=spec["drawings"]
assert len(rows)==spec["approved_drawings"]==78 and spec["runtime_mounted_by_this_import"]==0
assert len({r["branch"] for r in rows})==len(rows)
assert {x["branch"].split("-r")[-1][:2] for x in rows if
        x["branch"].split("-r")[-1][:2].isdigit()} == {f"{i:02d}" for i in range(1,19)}
seen={}
for row in rows:
    assert row["status"]=="visual_source_only_not_mounted" and row["origin_source_runs"]
    for e in [row["geometry"],row["validator"],*row["related"]]:
        p=e["path"]
        raw=(ROOT/p).read_bytes()
        assert p.startswith("qa/mapid_lab/unova") and not p.endswith(".rxdata"),p
        assert sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==e["blob"],p
        if p.endswith(".json"):
            assert isinstance(json.loads(raw),dict),p
        seen[p]=e["blob"]
assert len(seen)==161
print("UNOVA_APPROVED_VISUAL_IMPORT_OK drawings=78 routes=18 source_files=161 runtime_mounted=0")
