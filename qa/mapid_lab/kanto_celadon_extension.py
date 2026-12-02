"""Extend the Kanto MapID table to already implemented Celadon interiors, read-only."""
import argparse
import hashlib
import json
from pathlib import Path
from kanto_remap_audit import ARCHIVE_SHA, ROOT, digest, need, stock_ids
from server.ruby_marshal import loads,text

MARKER="MAPID_KANTO_KR02D_CELADON_OWNERSHIP_AND_DOORS_OK"
EXPECTED={125:("celadon_diner","Celadon Diner",276,598),
          126:("celadon_hotel","Celadon Hotel",277,599),
          127:("celadon_house","Celadon House",278,74),
          128:("celadon_mansion","Celadon Mansion",279,75)}
DOORS={4:125,24:128,26:127,27:126,34:128}

def available(base, extension, stock):
    occupied=set(base)|set(stock)
    need(len(base)==178 and len(set(base))==178,"Catálogo inicial mudou")
    need(len(extension)==len(set(extension))==4,"Destinos adicionais repetidos")
    need(not occupied.intersection(extension) and all(
         i in (74,75,598,599) for i in extension),"Destino adicional colide com a base ou outro dono")

def destinations(m):
    for eid,e in m.attrs["@events"].items():
        for page in e.attrs["@pages"]:
            for c in page.attrs["@list"]:
                a=c.attrs
                p=a["@parameters"]
                if a["@code"]==201 and len(p)==6 and p[0]==0:
                    yield eid,p[1],p[2:4]

def run(root,archive,stock,receipt):
    need(digest(archive)==ARCHIVE_SHA,"Arquivo fonte de Celadon mudou")
    ids=stock_ids(json.loads(stock.read_text(encoding="utf-8")))
    f=ROOT/"qa/mapid_lab/kanto_remap_candidate.json"
    doc=json.loads(f.read_text(encoding="utf-8"))
    base={r["source_id"]:r["candidate_id"] for r in doc["maps"].values()}
    ext=doc["supplements"]["k06_celadon_services"]
    need(ext["status"]=="proposed-not-mounted" and len(ext["maps"])==4,"Escopo Celadon inválido")
    available(list(base.values()),[r["candidate_id"] for r in ext["maps"].values()],ids)
    need(base[5]==276 and base[114] not in ids,"Pallet e Celadon misturados")
    need(not (base.keys() & EXPECTED.keys()),"Mapa adicional já pertence ao catálogo inicial")
    idx=loads((root/"Data/MapInfos.rxdata").read_bytes())
    parsed={}
    reports=[]
    for sid,(slug,name,old,new) in EXPECTED.items():
        key=f"kanto:frlg:{slug}"
        need(ext["maps"].get(key)=={"source_id":sid,"legacy_k06_only_id":old,"candidate_id":new},
             "Identidade fixada de Celadon divergiu")
        raw=(root/"Data"/f"Map{sid:03d}.rxdata").read_bytes()
        parsed[sid]=loads(raw)
        need(parsed[sid].name=="RPG::Map" and text(idx[sid].attrs["@name"])==name,
             "Arquivo autoral ou nome de Celadon mudou")
        outgoing=[(eid,x,y) for eid,other,(x,y) in destinations(parsed[sid]) if other==114]
        need(bool(outgoing),"Sem saída comprovada para Celadon")
        reports.append({"key":key,"source_id":sid,"legacy_k06_only_id":old,
          "id":new,"hash":hashlib.sha256(raw).hexdigest(),"return_into_celadon":outgoing})
    city=loads((root/"Data/Map114.rxdata").read_bytes())
    into=[(e,t,x,y) for e,t,(x,y) in destinations(city) if t in EXPECTED]
    need({eid:sid for eid,sid,_,_ in into}==DOORS and len(into)==len(DOORS),
         "Os eventos originais de entrada dos interiores não conferem")
    with receipt.open("x",encoding="utf-8") as f:
        json.dump({"marker":MARKER,"maps":reports,"original_city_doors":into,"total_candidates":182,
                   "pallet_candidate_is_not_legacy_celadon":True,
                   "saves_or_gameplay_tested":False},f,ensure_ascii=False,sort_keys=True,indent=2)
        f.write("\n")
    print("182 Kanto identities; 4 K06 interiors, 5 authored entrances; legacy 276 Diner -> proposed 598 only in K06 profile")
    print(MARKER)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("source","archive","stock","receipt"):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    run(a.source,a.archive,a.stock,a.receipt)
