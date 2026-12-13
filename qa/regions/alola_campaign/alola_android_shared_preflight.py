"""Read-only Alola MapID collision and baseline audit for an Android game copy.

This does not package/merge data, touch the attached device, or open any save.
Run it only against a disposable copy pulled from the authorized Android setup.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import re
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from server.ruby_marshal import loads

MAP=re.compile(r"map([0-9]{3,5})\.rxdata",re.I)
REQUIRED=("MapInfos.rxdata","Scripts.rxdata","Tilesets.rxdata")
OPTIONAL=("PluginScripts.rxdata","map_metadata.dat","metadata.dat","encounters.dat","trainers.dat")
REGISTRY=ROOT/"qa/mapid_lab/extended_registry.json"

def reject(msg):
    raise ValueError(msg)

def plain_file(folder,p):
    if p.is_symlink() or not p.is_file() or p.resolve().parent!=folder:
        reject("Arquivo não regular no inventário: "+p.name)
    return p

def digest(p):
    with p.open("rb") as f:
        h=sha256()
        for b in iter(lambda:f.read(1<<20),b""):
            h.update(b)
    return h.hexdigest()

def audit(root,ids,registry):
    data=root/"Data"
    if data.is_symlink() or not data.is_dir() or data.resolve().parent!=root:
        reject("Data não é uma pasta regular da cópia Android.")
    names={}
    maps={}
    allowed={name.casefold() for name in REQUIRED+OPTIONAL}
    for p in sorted(data.iterdir()):
        key=p.name.casefold()
        match=MAP.fullmatch(p.name)
        if not match and key not in allowed:
            continue
        if key in names:
            reject("Dois nomes equivalentes existem em Data: "+p.name)
        names[key]=plain_file(data,p)
        if match:
            n=int(match[1])
            if n in maps:
                reject(f"Dois arquivos disputam o MapID {n}.")
            maps[n]=p
    for name in REQUIRED:
        if name.casefold() not in names:
            reject("Arquivo compartilhado ausente: "+name)
    index=loads(names["mapinfos.rxdata"].read_bytes())
    if not isinstance(index,dict) or any(type(i) is not int or i<=0 for i in index):
        reject("Formato ou chaves inesperadas no MapInfos.rxdata.")
    if not ids or len(ids)!=len(set(ids)):
        reject("Informe uma lista única de MapIDs que se pretende acrescentar.")
    owners=registry["maps"]
    out={}
    for i in sorted(ids):
        if type(i) is not int or not 6000<=i<=6999:
            reject(f"ID {i} fora de Alola; nenhuma mudança prevista.")
        matches=[(k,v) for k,v in owners.items() if v.get("id")==i]
        if len(matches)!=1 or matches[0][1].get("owner")!="alola" or not matches[0][0].startswith("alola:"):
            reject(f"Não há dono único de Alola no registro central para {i}.")
        in_index=i in index
        on_disk=i in maps
        if in_index or on_disk:
            reject(f"Colisão no MapID {i} (índice={in_index}, arquivo={on_disk}). Nada alterado.")
        out[str(i)]=matches[0][0]
    blobs={p.name:digest(p) for p in names.values()}
    receipt={"base_sha256":sha256(json.dumps(blobs,sort_keys=True,separators=(",",":")).encode()).hexdigest(),
             "inventory_sha256":blobs,
             "map_count_on_disk":len(maps),"map_count_in_index":len(index),
             "alola_existing":sorted(i for i in set(index)|set(maps) if 6000<=i<=6999),
             "galar_existing":sorted(i for i in set(index)|set(maps) if 7000<=i<=7999),
             "planned_new_maps":out,
             "scope":"somente auditoria; sem pacote, backup, instalação ou teste no motor"}
    return receipt

def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--copia-android",required=True,type=Path)
    p.add_argument("--ids",nargs="+",type=int,required=True)
    p.add_argument("--comparar-recibo",type=Path,help="Recibo anterior local. Diferenças interrompem o plano.")
    opts=p.parse_args()
    try:
        reg=json.loads(REGISTRY.read_text(encoding="utf8"))
        receipt=audit(opts.copia_android.resolve(strict=True),opts.ids,reg)
        if opts.comparar_recibo:
            old=json.loads(opts.comparar_recibo.read_text(encoding="utf8"))
            if old["base_sha256"]!=receipt["base_sha256"] or old["planned_new_maps"]!=receipt["planned_new_maps"]:
                reject("A base ou os IDs planejados mudaram. Refaça a mesclagem sobre a base atual.")
        print(json.dumps(receipt,indent=2,ensure_ascii=False))
    except (ValueError,OSError,KeyError,TypeError) as e:
        p.exit(1,f"Alola QA: {e}\n")
if __name__=="__main__":
    main()
