"""Prepare a *new* Android/JoiPlay copy for the validated beginning of Alola.

The current installation is read-only. No shared save, installer, release track,
or auto-updater is copied or changed. An incompatible installation is refused.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import struct
import sys
import tempfile
import zlib

ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT),str(ROOT/"scripts/regions")]
from server.ruby_marshal import RubyData,RubyObject,loads,text
from scripts.official_rules.prepare_restore import Marshal,RubyString,dump
from stage import serialize
from alola_primary_v01_opening import (
    HOME, ROUTE, HOME_SHEET, OUTSIDE_SHEET, SPRITES, SPRITE_ALIASES, get_matrix, promote
)
from alola_route01_primary import engine_bytes
from alola_route01_primary_home import wire_home
from alola_route01_primary_starter import wire_starter
from alola_primary_v01_zones import game_table

HERE=Path(__file__).resolve().parent
TITLE="Pokemon Blue - Alola QA Android v01"
SOURCES=("alola_android_preview.rb","alola_starter_event.rb","alola_starter_delivery.rb",
         "alola_starter_transaction.rb","alola_primary_v01_native_zones.rb")
KEEP_FOLDERS=("Audio","Fonts","Graphics","PBS","Plugins","Data")
ROOT_FILES=("Game.exe","Game.ini","mkxp.json","preload.rb","rgss104e.dll",
            "x64-msvcrt-ruby310.dll","zlib1.dll","soundfont.sf2","credits.txt")
MAP_IDS=(ROUTE,HOME)

def need(v,msg):
    if not v:
        raise ValueError(msg)

def digest(raw):
    return sha256(raw).hexdigest()

def read_owned(root,rel):
    f=root/rel
    need(f.is_file() and not f.is_symlink() and f.resolve().is_relative_to(root),
         "Arquivo necessário não encontrado dentro da pasta do jogo: "+str(rel))
    return f.read_bytes()

def as_map(meta,layers,slot):
    w,h=meta["size"]
    raw=[x for a in layers for x in a]
    music=RubyObject("RPG::AudioFile",{"@name":b"","@volume":80,"@pitch":100})
    m=RubyObject("RPG::Map",{
        "@bgm":music,"@bgs":music,"@events":{},"@tileset_id":slot,
        "@autoplay_bgm":False,"@autoplay_bgs":False,"@data":RubyData("Table",
          struct.pack("<5I",3,w,h,3,len(raw))+struct.pack(f"<{len(raw)}H",*raw)),
        "@height":h,"@encounter_step":30,"@width":w,"@encounter_list":[]})
    return serialize(m)

def graphic(root,kind,name):
    need(re.fullmatch(r"[A-Za-z0-9 _().-]+",name) is not None and name not in (".",".."),
         "Nome inesperado no tileset instalado")
    return read_owned(root,Path("Graphics",kind,name+".png"))

def palette(root,tiles,role,graphic_sha):
    hits=[]
    for i,t in enumerate(tiles):
        if not t or not i:
            continue
        name=text(t.attrs.get("@tileset_name"))
        if not name.endswith(role):
            continue
        f=root/Path("Graphics","Tilesets",name+".png")
        if not f.is_file():
            continue
        image=graphic(root,"Tilesets",name)
        if digest(image)==graphic_sha and t.attrs.get("@id")==i:
            hits.append((i,t,image))
    need(len(hits)==1,"Não encontrei uma única paleta Kanto compatível para "+role+
        ". Seu jogo não foi modificado.")
    return hits[0]

def startup(scripts):
    m=Marshal(scripts)
    rows=m.read()
    main=[row for row in rows if isinstance(row,list) and len(row)==3 and row[1]==b"Main"]
    need(len(main)==1 and m.i==len(scripts),"Scripts.rxdata não corresponde ao formato previsto")
    source=zlib.decompress(main[0][2]).decode("utf8")
    before="    PluginManager.runPlugins"
    later="    Game.initialize"
    gameplay="    Game.set_up_system"
    need(source.count(before)==1 and source.count(later)==1 and source.count(gameplay)==1 and source.index(before)<source.index(later)<source.index(gameplay),
         "O ponto de entrada desta versão do jogo é diferente. Não foi alterado.")
    source=source.replace(before,'    load "Data/alola_android_preview.rb"\n    BlueAlolaAndroidPreview.seal_storage!\n'+before)
    source=source.replace(later,"    BlueAlolaAndroidPreview.install!\n"+later)
    source=source.replace(gameplay,"    BlueAlolaAndroidPreview.install_encounters!\\n"+gameplay)
    main[0][2]=RubyString(zlib.compress(source.encode("utf8")))
    return b"\x04\x08"+dump(rows)

def init_title(old):
    new,count=re.subn(rb"(?im)^Title\s*=[^\r\n]*",b"Title="+TITLE.encode("ascii"),old)
    need(count==1,"Game.ini não tem um único título de jogo")
    return new

def plan(src,edition):
    cfg=read_owned(src,"Game.ini")
    idx=loads(read_owned(src,"Data/MapInfos.rxdata"))
    names={p.name.casefold() for p in (src/"Data").iterdir()}
    need(not any(i in idx or f"map{i}.rxdata" in names for i in MAP_IDS),
         "A instalação já usa o MapID 6010 ou 6027. Não foi alterada.")
    ts=loads(read_owned(src,"Data/Tilesets.rxdata"))
    hi,hs,hpng=palette(src,ts,"Interior general",HOME_SHEET)
    ri,rs,rpng=palette(src,ts,"Outside",OUTSIDE_SHEET)
    sea=text(rs.attrs["@autotile_names"][0])
    need(digest(graphic(src,"Autotiles",sea))=="abedadfe35d9d8bea6b3f46a076297c9b42ebd5a68fcc28703b13397d3478da0",
         "O autotile Sea não é o mesmo do teste em Alola")
    hmeta,_=get_matrix()
    neutral=as_map(hmeta,hmeta["layers"],hi)
    rout=engine_bytes(rs,rpng,(ri,as_map))
    h=wire_home(neutral,rout)
    h[ROUTE]=wire_starter(h[ROUTE])
    sprites={}
    payload={}
    for name,want in SPRITES.items():
        spr=graphic(src,"Characters",name)
        need(digest(spr)==want,"Sprite Kanto diferente da fonte de QA: "+name)
        sprites[name]=spr
        payload[f"Graphics/Characters/{SPRITE_ALIASES[name]}.png"]=spr
    maps=promote(h[HOME],h[ROUTE],home_sheet=hs,route_sheet=rs,home_atlas=hpng,route_atlas=rpng,
                 source_sprites=sprites,mounted_names=SPRITE_ALIASES)
    for i,label in ((ROUTE,"Rota 1 (1A e 1B)"),(HOME,"Casa inicial de Melemele")):
        idx[i]=RubyObject("RPG::MapInfo",{"@name":label.encode(),"@parent_id":0,
          "@order":max(v.attrs["@order"] for v in idx.values())+1,
          "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        payload[f"Data/Map{i}.rxdata"]=maps[i]
    payload["Data/MapInfos.rxdata"]=serialize(idx)
    payload["Data/Scripts.rxdata"]=startup(read_owned(src,"Data/Scripts.rxdata"))
    payload["Game.ini"]=init_title(cfg)
    payload["Data/alola-android-preview-v01.txt"]=(edition+"\n").encode("ascii")
    payload["Data/alola-primary-v01-6010-zones.csv"]=game_table(loads(maps[ROUTE]),rs).encode("ascii")
    for n in SOURCES:
        payload["Data/"+n]=(HERE/n).read_bytes()
    for rel in payload:
        if rel not in ("Game.ini","Data/MapInfos.rxdata","Data/Scripts.rxdata"):
            need(not (src/rel).exists() and not (src/rel).is_symlink(),"Arquivo de prévia conflita com instalação: "+rel)
    return payload

def is_personal(name):
    low=name.casefold()
    return (low.startswith(("save","lastsave","game.","game_","backup")) or
        re.match(r"(file|slot)[ _-]*[a-z0-9]+(?:\..*)?$",low) is not None or
        low.endswith((".bak",".log",".pyc")) or low in (".git","__pycache__","bluehub","alola-qa-saves"))

def copy_game(src,tmp,skip):
    for group in KEEP_FOLDERS:
        top=src/group
        if not top.exists():
            continue
        need(top.is_dir() and not top.is_symlink(),"A pasta "+group+" não pode ser um atalho")
        for dirpath,dirs,files in os.walk(top,followlinks=False):
            current=Path(dirpath)
            dirs[:]=[d for d in dirs if not is_personal(d) and not (current/d).is_symlink()]
            for name in files:
                f=current/name
                rel=f.relative_to(src)
                special_map=(group=="Data" and f.name in ("MapInfos.rxdata","Scripts.rxdata"))
                if rel.as_posix() in skip or f.is_symlink() or (is_personal(name) and not special_map):
                    continue
                if group=="Data" and f.suffix.lower() not in (".dat",".rxdata"):
                    continue
                out=tmp/rel
                out.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(f,out)
    for name in ROOT_FILES:
        f=src/name
        if f.exists() and name not in skip:
            need(not f.is_symlink() and f.is_file(),"Executável auxiliar aponta para fora da instalação")
            shutil.copyfile(f,tmp/name)

def verify_shield(src,dst):
    need(not dst.exists() and not dst.is_symlink() and not dst.is_relative_to(src) and
         not src.is_relative_to(dst),"Use uma pasta nova ao lado do jogo, nunca dentro dele.")
    need((src/"Game.exe").is_file() and (src/"Game.ini").is_file(),"Selecione a pasta que contém Game.exe e Game.ini.")

def preflight(src,dst,edition,check=False):
    verify_shield(src,dst)
    payload=plan(src,edition)
    receipt={"edition":edition,"maps":list(MAP_IDS),"scope":"Casa inicial e Rota 1A/1B; escolha de inicial e itens",
         "source_untouched":True,"private_saves_copied":False,"tested_in_joiplay":False,
         "sha256":{p:digest(v) for p,v in payload.items()}}
    if check:
        return receipt
    base=dst.parent
    need(base.is_dir(),"A pasta acima do destino não existe.")
    with tempfile.TemporaryDirectory(prefix=".alola-preview-stage-",dir=base) as tmp:
        stage=Path(tmp)/"game"
        stage.mkdir()
        copy_game(src,stage,set(payload))
        for rel,v in payload.items():
            p=stage/rel
            p.parent.mkdir(parents=True,exist_ok=True)
            with p.open("xb") as f:
                f.write(v)
            need(digest(p.read_bytes())==receipt["sha256"][rel],"O arquivo da prévia mudou durante a cópia")
        (stage/"Alola-QA-Saves").mkdir()
        (stage/"Alola-Android-QA.json").write_text(json.dumps(receipt,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
        need(not dst.exists() and not dst.is_symlink(),"O destino foi ocupado durante a cópia.")
        stage.rename(dst)
    return receipt

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--base",type=Path,required=True,help="Pasta do jogo Android que já existe, aberta só para leitura.")
    a.add_argument("--saida",type=Path,required=True,help="Pasta nova para o JoiPlay, ao lado da instalação.")
    a.add_argument("--edicao",choices=("ULTRA_SUN","ULTRA_MOON"),default="ULTRA_SUN")
    a.add_argument("--verificar",action="store_true",help="Verificar compatibilidade sem escrever nada.")
    args=a.parse_args()
    try:
        source=args.base.resolve(strict=True)
        need(not args.saida.expanduser().is_symlink(),"A saída não pode ser atalho.")
        destination=args.saida.expanduser().resolve()
        r=preflight(source,destination,args.edicao,args.verificar)
        print(json.dumps(r,ensure_ascii=False,indent=2))
        print("ALOLA_ANDROID_PREVIEW_PREFLIGHT_OK" if args.verificar else "ALOLA_ANDROID_PREVIEW_COPY_READY")
    except (OSError,ValueError,KeyError,TypeError) as e:
        a.exit(1,"Alola Android QA: "+str(e)+"\n")

if __name__=="__main__":
    main()
