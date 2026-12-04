"""Inspect the authentic compiled stock Decades table. No Ruby is executed."""
import hashlib
import json
from pathlib import Path
import sys

from paldea_a04s_los_platos_mart_audit import CAT,need,plan
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from server.ruby_marshal import RubyObject,loads,text

BLOB="a95f40c9ae7e7b6616d2b2de181946a4f46fa42c"
SIZE=284663
EXPECTED_CLASS="GameData::Item"


def compiled_stock(catalog,raw):
    need(len(raw)==SIZE and hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==BLOB,
         "the delivered Decades items.dat differs")
    rows=catalog["stock"]
    plan(rows)
    records=loads(raw)
    need(isinstance(records,dict),"compiled data is not a GameData items table")
    out=[]
    for expected in rows:
        token=expected["id"]
        row=records.get(token) or records.get(token.encode("ascii"))
        need(isinstance(row,RubyObject) and row.name==EXPECTED_CLASS and text(row.attrs.get("@id"))==token,
             "missing or mismatched compiled stock identity: "+token)
        a=row.attrs
        f=a.get("@flags")
        need(isinstance(f,list) and type(a.get("@price")) is int and type(a.get("@pocket")) is int and
             type(a.get("@consumable")) is bool and type(a.get("@field_use")) is int and type(a.get("@battle_use")) is int,
             "wrong compiled item property types: "+token)
        flags=[text(x) for x in f]
        name=text(a.get("@real_name"))
        out.append(dict(id=token,compiled_name=name,compiled_price=a["@price"],pocket=a["@pocket"],
                    field_use=a["@field_use"],battle_use=a["@battle_use"],key_item=
                    any(t.casefold()=="keyitem" for t in flags),consumable=a["@consumable"],
                    matches_source_label=name==expected["name"],matches_source_price=a["@price"]==expected["cost"]))
    need(len(out)==25,"not all requested stock product symbols were inspected")
    return dict(marker="MAPID_PALDEA_A04T_AUTHENTIC_COMPILED_STOCK_READ_ONLY",
        git_blob=BLOB,compiled_ids=len(out),key_or_nonconsumable=[x["id"] for x in out if x["key_item"] or not x["consumable"]],
        different_names=[x["id"] for x in out if not x["matches_source_label"]],
        different_prices=[x["id"] for x in out if not x["matches_source_price"]],
        selected_items=out,native_blue_installed_load=False,mart_enabled=False,
        source_files_written=0,transfers=0,purchases=0)


if __name__=="__main__":
    raw=Path(sys.argv[1]).read_bytes()
    wanted=json.loads(CAT.read_text(encoding="utf8"))
    print(json.dumps(compiled_stock(wanted,raw),ensure_ascii=False))
