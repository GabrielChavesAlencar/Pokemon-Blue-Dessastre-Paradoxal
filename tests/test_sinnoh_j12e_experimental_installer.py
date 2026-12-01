"""Sinnoh J12E: experimental installer contract and adversarial regression suite.

Runs without any user game, Game.exe launch, save reads or credentials.
"""
from __future__ import annotations
import copy
from pathlib import Path
import json
import os
import shutil
import subprocess
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
import zlib

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/"scripts/regions")]
import install_sinnoh_experimental_windows as exp
import generate_sinnoh_original_j10a as five
import generate_sinnoh_four_exteriors_j11b as four
import prepare_sinnoh_nine_original_j11c as j11c
from audit_sinnoh_rxdata import read_marshal
from audit_sinnoh_twinleaf_events import MAPS
from server.ruby_marshal import RubyObject, RubyData
from stage import serialize

class J12EInstallerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.infos={2:RubyObject("RPG::MapInfo",{
            "@name":b"EXISTING_REGION_UNTOUCHED",
            "@parent_id":0,"@order":2,"@expanded":False,
            "@scroll_x":0,"@scroll_y":0})}
        cls.tiles=[None,j11c.proposal("J10A_INTERIORS","f"*64,1)]
        cls.ids=list(range(442,451))
        cls.mapping=dict(zip(MAPS,cls.ids))
        cls.empty,cls.meta=j11c.mock_or_private_native_overlay(
            cls.infos,cls.tiles,cls.ids,occupied={2},protected=set(),
            synthetic_fixture=True)
        cls.ready,cls.events,cls.start=exp.compile_events(cls.empty,cls.mapping)
    @unittest.skipUnless(shutil.which("ruby"),"Requires Ruby runtime")
    def test_f02_forest_only_fills_void_respects_maps_and_disposes(self):
        script=(exp.ROOT/"scripts/regions/SinnohForestEdge.rb").read_text("utf-8").replace("__F02_MAP_IDS__","[442,443]")
        fixture=r'''
module BlueSinnohExperimental
  def self.private_copy?; $private; end
end
Map=Struct.new(:map_id)
Tile=Struct.new(:tile_id)
class Bitmap
  attr_reader :disposed
  def initialize(path); raise "wrong art" unless path.end_with?("SNQA_ForestEdge.png"); end
  def disposed?; !!@disposed; end
  def dispose; @disposed=true; end
end
class Rect
  attr_reader :args
  def set(*args); @args=args; end
end
class Sprite
  attr_accessor :bitmap,:z,:zoom_x,:zoom_y,:x,:y,:tone,:color,:visible
  attr_reader :src_rect
  def initialize(viewport); @src_rect=Rect.new; end
  def disposed?; !!@disposed; end
  def dispose; @disposed=true; end
end
class TilemapRenderer
  DISPLAY_TILE_WIDTH=32;DISPLAY_TILE_HEIGHT=32;ZOOM_X=1;ZOOM_Y=1
  attr_reader :tiles
  def initialize
    @viewport=Object.new
    @tiles=[[[Tile.new(0),Tile.new(0),Tile.new(0)],
             [Tile.new(400),Tile.new(0),Tile.new(0)]],
            [[Tile.new(0),Tile.new(49),Tile.new(0)],
             [Tile.new(0),Tile.new(0),Tile.new(0)]]]
    @pixel_offset_x=5;@pixel_offset_y=7
    @tile_offset_x=1;@tile_offset_y=2
    @tone=:night;@color=:flash
  end
  def update; :native_result; end
  def dispose; @native_disposed=true; end
end
load ARGV[0]
$private=false;$game_map=Map.new(442)
BlueSinnohForestEdge.install!
raise "global hook" if TilemapRenderer.ancestors.include?(BlueSinnohForestEdge::Renderer)
$private=true
BlueSinnohForestEdge.install!
BlueSinnohForestEdge.install!
r=TilemapRenderer.new
raise "native update return" unless r.update==:native_result
sprites=r.instance_variable_get(:@blue_sinnoh_forest_sprites)
raise "painted real tiles" unless sprites.keys.sort==[[0,0],[1,1]]
s=sprites[[0,0]]
raise "wrong position" unless [s.x,s.y,s.z,s.src_rect.args]==[-5,-7,-1000,[32,0,32,32]]
raise "wrong tone" unless s.tone==:night && s.color==:flash
r.tiles[0][0][0].tile_id=401
r.update
raise "seam overwritten" if s.visible
r.tiles[0][0][0].tile_id=0
r.update
raise "lost background" unless s.visible && sprites[[0,0]].equal?(s)
$game_map.map_id=999
r.update
raise "foreign map affected" if sprites.values.any?(&:visible)
$game_map.map_id=443
r.update
raise "connected map lost" unless s.visible
$private=false
r.update
raise "outside QA affected" if sprites.values.any?(&:visible)
bitmap=s.bitmap
r.dispose
raise "resource leak" unless bitmap.disposed? && s.disposed? && sprites.empty?
raise "native dispose skipped" unless r.instance_variable_get(:@native_disposed)
'''
        with tempfile.TemporaryDirectory() as tmp:
            rb=Path(tmp)/"edge.rb";rb.write_text(script,encoding="utf-8")
            result=subprocess.run([shutil.which("ruby"),"-e",fixture,str(rb)],capture_output=True,text=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_f01_catalog_has_all_cities_routes_and_no_unverified_ids(self):
        rows=exp.qa_teleport.catalog()
        self.assertEqual(len({r["symbol"] for r in rows}),len(rows))
        self.assertEqual(sum(r["category"]=="Cidades e vilarejos" for r in rows),14)
        self.assertEqual({r["symbol"] for r in rows if r["category"]=="Rotas"},
                         {"SINNOH_ROUTE_"+str(i) for i in range(201,231)})
        self.assertTrue(all("map_id" not in r for r in rows))

    @unittest.skipUnless(shutil.which("ruby"),"Requires Ruby runtime")
    def test_f01_teleport_menu_is_private_and_preserves_story(self):
        rows=[["SINNOH_ROUTE_201","Route 201","Rotas",[442,2,3]],
              ["SINNOH_ROUTE_202","Route 202","Rotas",[443,4,5]],
              ["SINNOH_ROUTE_203","Route 203","Rotas",None]]
        script=r'''
module BlueSinnohExperimental
  def self.private_copy?; $private; end
end
module BlueKantoTitle
  def self.sinnoh_experimental_maps_ready?; $ready; end
end
module MenuHandlers
  def self.add(*args); $registered=args; end
end
Map=Struct.new(:map_id) do
  def autoplay; end
  def refresh; end
end
Global=Struct.new(:blue_regions)
Temp=Struct.new(:in_menu,:player_new_map_id,:player_new_x,:player_new_y,:player_new_direction)
class Game_Event
  attr_reader :map_id,:trigger,:name,:calls
  def initialize(id,trigger,name); @map_id=id;@trigger=trigger;@name=name;@calls=0; end
  def check_event_trigger_auto; @calls+=1; end
end
class Scene
  def transfer_player; $game_map.map_id=$game_temp.player_new_map_id; end
end
class Menu
  attr_reader :closed
  def pbHideMenu; end
  def pbRefresh; end
  def pbShowMenu; end
  def pbEndScene; @closed=true; end
end
def _INTL(s,*args); s; end
def pbMessage(*args); args.length>1 ? $choices.shift : nil; end
def pbConfirmMessage(*args); $confirm; end
def pbFadeOutIn; yield; end
def pbDismountBike; end
load ARGV[0]
$private=false;$ready=true;$player=Object.new;$game_player=Object.new
$game_map=Map.new(442);$PokemonGlobal=Global.new({"current"=>"SINNOH","flags"=>{"starter"=>false}})
$game_temp=Temp.new(true);$scene=Scene.new;$confirm=true
BlueSinnohQATeleport.install!
raise "outside QA registered" if $registered
$private=true
BlueSinnohQATeleport.install!
raise "missing menu" unless $registered[1]==:blue_sinnoh_qa_teleport
before=Marshal.dump($PokemonGlobal.blue_regions)
$choices=[1,2]
raise "pending teleport allowed" if BlueSinnohQATeleport.open(Menu.new)
$choices=[1,1];$confirm=false
raise "cancel failed" if BlueSinnohQATeleport.open(Menu.new)
$choices=[1,1];$confirm=true;$ready=false
raise "hash gate bypass" if BlueSinnohQATeleport.open(Menu.new)
$choices=[1,1];$ready=true
raise "transfer failed" unless BlueSinnohQATeleport.open(Menu.new)
raise "wrong target" unless $game_map.map_id==443 && $game_temp.player_new_x==4 && $game_temp.player_new_y==5
raise "story changed" unless before==Marshal.dump($PokemonGlobal.blue_regions)
event=Game_Event.new(443,3,"SN_DEX_SCENE")
event.check_event_trigger_auto
raise "autorun fired" unless event.calls==0
ordinary=Game_Event.new(443,2,"SN_DEX_SCENE")
ordinary.check_event_trigger_auto
raise "ordinary event suppressed" unless ordinary.calls==1
$game_map.map_id=442
BlueSinnohQATeleport.clear_arrival_if_left
event.check_event_trigger_auto
raise "autorun remained suppressed" unless event.calls==1
$PokemonGlobal.blue_regions["current"]="KANTO"
raise "foreign region exposed" if BlueSinnohQATeleport.available?
'''
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)
            (path/"Data").mkdir()
            (path/"Data/Map443.rxdata").write_bytes(b"fixture")
            rb=path/"teleport.rb";rb.write_bytes(exp.qa_teleport.plugin(rows))
            proc=subprocess.run([shutil.which("ruby"),"-e",script,str(rb)],cwd=path,capture_output=True,text=True,timeout=30)
        self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)

    def test_visual_upgrade_all_nine_and_metadata(self):
        visual=exp.visual
        out=visual.upgrade(self.ready,self.mapping,self.meta["tileset_ids"],self.events,self.start)
        ts=read_marshal(out["Data/Tilesets.rxdata"],"VISUAL_TEST")
        old=read_marshal(self.ready["Data/Tilesets.rxdata"],"OLD_TEST")
        self.assertEqual(serialize(ts[1]),serialize(old[1]))
        self.assertEqual(out["Data/MapInfos.rxdata"],self.ready["Data/MapInfos.rxdata"])
        for sym,mid in self.mapping.items():
            rel="Data/Map%03d.rxdata"%mid
            a=read_marshal(out[rel],"VISUAL_MAP_TEST").attrs
            b=read_marshal(self.ready[rel],"ORIGINAL_MAP_TEST").attrs
            self.assertEqual((a["@width"],a["@height"]),(b["@width"],b["@height"]))
            self.assertEqual(set(a["@events"]),set(b["@events"]))
            self.assertNotEqual(a["@data"].data,b["@data"].data)
            group="J11B_EXTERIORS" if sym in visual.OUTSIDE else "J10A_INTERIORS"
            self.assertEqual(a["@tileset_id"],self.meta["tileset_ids"][group])
            tile=ts[a["@tileset_id"]].attrs
            for table in ("@passages","@priorities","@terrain_tags"):
                self.assertEqual(struct.unpack_from("<5I",tile[table].data),(1,448,1,1,448))
            ids=struct.unpack_from("<"+str(a["@width"]*a["@height"]*3)+"H",a["@data"].data,20)
            self.assertTrue(all(t==0 or 48<=t<192 or 384<=t<448 for t in ids))
        self.assertEqual(struct.unpack_from(">II",out["Graphics/Autotiles/SNQA_WaterV2.png"],16),(288,128))
        for kind in ("Path","Grass"):
            self.assertEqual(struct.unpack_from(">II",out["Graphics/Autotiles/SNQA_"+kind+"V2.png"],16),(96,128))
        for symbol in ("SINNOH_ROUTE_201","SINNOH_ROUTE_202"):
            a=read_marshal(out["Data/Map%03d.rxdata"%self.mapping[symbol]],"ROUTE_VISUAL").attrs
            ids=struct.unpack_from("<"+str(a["@width"]*a["@height"]*3)+"H",a["@data"].data,20)
            self.assertTrue(any(96<=t<144 for t in ids))
            self.assertTrue(any(144<=t<192 for t in ids))
            ts_data=ts[a["@tileset_id"]].attrs
            self.assertEqual(ts_data["@autotile_names"][:3],[b"SNQA_WaterV2",b"SNQA_PathV2",b"SNQA_GrassV2"])
            p=struct.unpack_from("<448H",ts_data["@passages"].data,20)
            tags=struct.unpack_from("<448H",ts_data["@terrain_tags"].data,20)
            self.assertTrue(all(p[t]==0 and tags[t]==0 for t in range(96,192)))
        for group,(_,name) in j11c.GRAPHIC.items():
            self.assertEqual(struct.unpack_from(">II",out["Graphics/Tilesets/"+name+".png"],16),(256,256))
        sprites=[out["Graphics/Characters/SNQA_"+n+".png"] for n in ("MOTHER","BARRY","ROWAN")]
        self.assertEqual(len(set(sprites)),3)
        self.assertEqual(set(e["sprite"] for e in self.events if e["kind"]=="handler"),
                         {"SNQA_MOTHER","SNQA_BARRY","SNQA_ROWAN"})

    def test_ground_autotile_all_47_topologies(self):
        shape=exp.visual.autotile_shape
        self.assertEqual({shape(s,c) for s in range(16) for c in range(16)},set(range(47)))
        self.assertEqual(shape(0,0),0)
        self.assertEqual(shape(0,15),15)
        self.assertEqual(shape(15,15),46)
        self.assertEqual(shape(10,15),32)
        self.assertEqual(shape(5,15),33)
        with self.assertRaises(ValueError):shape(16,0)

    def test_visual_reciprocal_portals_land_near_other_end(self):
        for e in self.events:
            if e["kind"]!="warp":continue
            other=next(x for x in self.events if x["kind"]=="warp" and
                       x["map"]==e["destination"] and x["destination"]==e["map"])
            reach=exp.component(exp.all_scenes()[e["destination"]])
            used={tuple(x["position"]) for x in self.events if x["map"]==e["destination"]}
            self.assertEqual(tuple(e["arrival"]),exp.choose_point(reach,tuple(other["position"]),used))

    def test_visual_variants_keep_semantics_and_water_animation(self):
        visual=exp.visual
        self.assertEqual(visual.parent(35),16)
        self.assertEqual(visual.parent(48),6)
        self.assertNotEqual(visual.atlas(False),visual.atlas(True))
        self.assertEqual(visual.atlas(True),visual.atlas(True))
        self.assertEqual(visual.remap_cells([402,0,0],1,1,True),[48,0,0])
        with self.assertRaises(ValueError):visual.remap_cells([999,0,0],1,1,True)

    def test_private_map_source_contract_and_platinum_player(self):
        pv=exp.private_visual
        self.assertEqual(len(pv.DONOR),5)
        self.assertEqual({v[0] for v in pv.DONOR.values()},{191,192,193,194,196})
        self.assertEqual(set(pv.SPRITES),{"MOTHER","BARRY","ROWAN"})
        self.assertIn("pbChangePlayer(9)",exp.experiment_plugin([442,10,8],"abc123abc123",True).decode())
        self.assertNotIn("pbChangePlayer(9)",exp.experiment_plugin([442,10,8],"abc123abc123").decode())
        dual=exp.experiment_plugin([442,10,8],"abc123abc123",True,True).decode()
        self.assertIn('["Lucas", "Dawn"]',dual)
        self.assertIn("pbChangePlayer(choice == 1 ? 10 : 9)",dual)
        self.assertIn("pbChangePlayer(10)",exp.experiment_plugin([442,10,8],"abc123abc123",False,True).decode())

    def test_private_map_component_rejects_blocked_seed_and_disconnected_tiles(self):
        pv=exp.private_visual
        p=[0]*386;p[385]=15
        cells=[384,385,384,384,385,384]+[0]*12
        self.assertEqual(pv.connected(cells,3,2,p,(0,0)),{(0,0),(0,1)})
        with self.assertRaisesRegex(ValueError,"DONOR_SEED_BLOCKED"):
            pv.connected(cells,3,2,p,(1,0))

    def test_private_compact_atlas_keeps_exact_source_pixels_and_indices(self):
        pv=exp.private_visual
        rows=[bytes([10,20,30,255])*32+bytes([40,50,60,255])*32+bytes(768) for _ in range(32)]
        with patch.object(pv,"rgba_rows",return_value=iter(rows)):
            blob,remap=pv.compact_atlas(b"synthetic",{384,385})
        self.assertEqual(remap,{384:384,385:385})
        self.assertEqual(pv.dims(blob),(256,32))
        off=8;payload=b""
        while off<len(blob):
            n=struct.unpack_from(">I",blob,off)[0]
            if blob[off+4:off+8]==b"IDAT":payload+=blob[off+8:off+8+n]
            off+=n+12
        raw=zlib.decompress(payload)
        self.assertEqual(raw[1:257],rows[0][:256])
        with self.assertRaises(ValueError):pv.compact_atlas(b"",{383})

    def test_private_full_import_rebuilds_nine_maps_and_all_events(self):
        # Synthetic donor: same structural shape, no downloaded assets in CI.
        pv=exp.private_visual
        tables=[None]*26
        for tid,name in ((24,b"outdoors"),(25,b"indoors")):
            ts=copy.deepcopy(self.tiles[1]);ts.attrs.update({
                "@id":tid,"@name":name,"@tileset_name":name,
                "@autotile_names":[b"A"]*7 if tid==24 else [b""]*7})
            for key in ("@passages","@priorities","@terrain_tags"):
                ts.attrs[key]=j11c.table1([0]*7880)
            tables[tid]=ts
        infos={}
        members={}
        for symbol,(mid,name,(w,h)) in pv.DONOR.items():
            infos[mid]=RubyObject("RPG::MapInfo",{"@name":name})
            original=read_marshal(self.empty["Data/Map%03d.rxdata"%self.mapping[symbol]],"SYNTHETIC_DONOR")
            original.attrs.update({"@width":w,"@height":h,"@tileset_id":24,
                "@data":RubyData("Table",struct.pack("<5I",3,w,h,3,w*h*3)+
                       struct.pack("<%dH"%(w*h*3),*([384]*(w*h)+[0]*(2*w*h))))})
            members[pv.MAP_ROOT+"Data/Map%03d.rxdata"%mid]=serialize(original)
        members[pv.MAP_ROOT+"Data/MapInfos.rxdata"]=serialize(infos)
        members[pv.MAP_ROOT+"Data/Tilesets.rxdata"]=serialize(tables)
        fake_png=exp.visual.png(32,32,bytes(32*32*4))
        for name in ("Tilesets/outdoors.png","Tilesets/indoors.png","Autotiles/A.png"):
            members[pv.MAP_ROOT+"Graphics/"+name]=fake_png
        def compact(raw,ids):
            remap={t:384+i for i,t in enumerate(sorted(ids))}
            h=((len(ids)+7)//8)*32
            return exp.visual.png(256,h,bytes(256*h*4)),remap
        old=exp.visual.upgrade(self.ready,self.mapping,self.meta["tileset_ids"],self.events,self.start)
        with patch.object(pv,"verified_archive"),patch.object(pv,"member",side_effect=lambda z,n,*a:members[n]),patch.object(pv,"compact_atlas",side_effect=compact):
            maps,components,report=pv.apply_maps(old,self.mapping,"synthetic")
        self.assertEqual(set(report),set(self.mapping))
        self.assertEqual(set(components),set(self.mapping))
        self.assertEqual(maps["Data/MapInfos.rxdata"],old["Data/MapInfos.rxdata"])
        for symbol in pv.INTERIOR_SIZES:
            self.assertIsNone(report[symbol]["source_id"])
            self.assertTrue(report[symbol]["authored_layout"])
        maps,events,start=exp.compile_events(maps,self.mapping,components,{**pv.ANCHORS,**pv.INTERIOR_ANCHORS})
        self.assertEqual(len(events),24)
        self.assertEqual(sum(e["kind"]=="warp" for e in events),16)
        self.assertEqual({e["key"] for e in events},{e["key"] for e in self.events})
        self.assertIn(start,components["SINNOH_PLAYER_BEDROOM"])
        for e in events:
            self.assertIn(tuple(e["position"]),components[e["map"]])
            if e["kind"]=="warp":self.assertIn(tuple(e["arrival"]),components[e["destination"]])
        for symbol,mid in self.mapping.items():
            m=read_marshal(maps["Data/Map%03d.rxdata"%mid],"FINAL_PRIVATE")
            self.assertEqual(len(m.attrs["@events"]),sum(e["map"]==symbol for e in events))
        old_tiles=read_marshal(old["Data/Tilesets.rxdata"],"OLD_PRIVATE")
        new_tiles=read_marshal(maps["Data/Tilesets.rxdata"],"NEW_PRIVATE")
        self.assertEqual(new_tiles[:len(old_tiles)],old_tiles)
        self.assertEqual(len(new_tiles),len(old_tiles)+2)


    def test_private_connections_and_audio_preserve_pilot_and_base(self):
        pv=exp.private_visual
        # Only synthetic tracks and edges; no third-party media in CI.
        base_rows=[[2,b"N",0,3,b"S",0]]
        old_pbs=b"# original region\n2,N,0,3,S,0\n"
        old_meta=b"[002]\nName = Original\n"
        (self.base/"Data/map_connections.dat").write_bytes(serialize(base_rows))
        (self.base/"PBS/map_connections.txt").write_bytes(old_pbs)
        (self.base/"PBS/map_metadata.txt").write_bytes(old_meta)
        components={}
        for symbol,(_,_,(w,h)) in pv.DONOR.items():
            components[symbol]={(x,y) for x in range(w) for y in range(h)}
        donor_rows=b"194,North,2,193,South,0\n193,East,0,192,West,4\n192,North,0,191,South,6\n191,North,0,106,South,27\n"
        fake_audio=b"OggS"+b"\x01vorbis"+bytes(64)
        def get_member(z,name,*args):
            if name.endswith("map_connections.txt"):return donor_rows
            if name.endswith(".ogg"):return fake_audio
            self.fail(name)
        with patch.object(pv,"verified_archive"),patch.object(pv,"member",side_effect=get_member):
            out,report=pv.bind_audio_and_connections(self.ready,self.mapping,components,"fixture",self.base)
        self.assertEqual(len(report["connections"]),3)
        self.assertEqual(len(report["retired_warp_keys"]),6)
        self.assertEqual(len(report["audio_files"]),7)
        self.assertEqual(set(report["map_music"]),set(self.mapping))
        compiled=read_marshal(out["Data/map_connections.dat"],"FIXTURE_CONNECTIONS")
        self.assertEqual(compiled[0],base_rows[0])
        self.assertEqual(len(compiled),4)
        self.assertTrue(all(row[0] in self.ids and row[3] in self.ids for row in compiled[1:]))
        self.assertTrue(out["PBS/map_connections.txt"].startswith(old_pbs))
        self.assertTrue(out["PBS/map_metadata.txt"].startswith(old_meta))
        self.assertEqual((self.base/"Data/map_connections.dat").read_bytes(),serialize(base_rows))
        self.assertEqual((self.base/"PBS/map_connections.txt").read_bytes(),old_pbs)
        self.assertEqual((self.base/"PBS/map_metadata.txt").read_bytes(),old_meta)
        self.assertEqual(out["Data/MapInfos.rxdata"],self.ready["Data/MapInfos.rxdata"])
        for rel in report["audio_files"]:self.assertEqual(out[rel],fake_audio)
        still_active=0
        for symbol,mid in self.mapping.items():
            path="Data/Map%03d.rxdata"%mid
            old=read_marshal(self.ready[path],"OLD").attrs
            new=read_marshal(out[path],"NEW").attrs
            self.assertEqual(new["@data"],old["@data"])
            self.assertTrue(new["@autoplay_bgm"])
            self.assertEqual(new["@bgm"].attrs["@name"],("SNQA_"+pv.MAP_MUSIC[symbol]).encode())
            self.assertEqual(set(new["@events"]),set(old["@events"]))
            for eid,event in new["@events"].items():
                if event.attrs["@name"].decode() in report["retired_warp_keys"]:
                    self.assertEqual([c.attrs["@code"] for c in event.attrs["@pages"][0].attrs["@list"]],[0])
                else:
                    self.assertEqual(event,old["@events"][eid])
                    still_active+=sum(c.attrs["@code"]==201 for c in event.attrs["@pages"][0].attrs["@list"])
        self.assertEqual(still_active,10)

    @unittest.skipUnless(os.environ.get("BLUE_SINNOH_PRIVATE_SOURCE"),"Requires explicitly supplied private archives")
    def test_live_private_continuity_and_audio(self):
        pv=exp.private_visual
        path=Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"])
        (self.base/"Data/map_connections.dat").write_bytes(serialize([]))
        (self.base/"PBS/map_connections.txt").write_bytes(b"# Synthetic isolated baseline\n")
        (self.base/"PBS/map_metadata.txt").write_bytes(b"[002]\nName = Synthetic\n")
        maps=exp.visual.upgrade(self.ready,self.mapping,self.meta["tileset_ids"],self.events,self.start)
        maps,components,_=pv.apply_maps(maps,self.mapping,path)
        maps,events,start=exp.compile_events(maps,self.mapping,components,{**pv.ANCHORS,**pv.INTERIOR_ANCHORS})
        out,report=pv.bind_audio_and_connections(maps,self.mapping,components,path,self.base)
        self.assertEqual([p["reachable_seam_tiles"] for p in report["connections"]],[8,5,6])
        self.assertEqual(len(events),24)
        self.assertEqual(len(report["audio_files"]),7)
        with pv.verified_archive(path,"maps") as z:
            for key,(name,night) in pv.AUDIO.items():
                for suffix in ("","_n") if night else ("",):
                    self.assertEqual(out["Audio/BGM/SNQA_"+key+suffix+".ogg"],
                       pv.member(z,pv.MAP_ROOT+"Audio/BGM/"+name+suffix+".ogg"))
        self.assertEqual(len(read_marshal(out["Data/map_connections.dat"],"LIVE_CONNECTIONS")),3)
        print("SINNOH_REAL_SOURCE_3_SEAMS_7_BGM_9_MAPS_OK",flush=True)

    @unittest.skipUnless(os.environ.get("BLUE_SINNOH_PRIVATE_SOURCE"),"Requires explicitly supplied private archives")
    def test_live_private_continuity_and_audio_lakefront_story(self):
        pv=exp.private_visual
        source=Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"])
        mapping={**self.mapping,pv.LAKEFRONT:451}
        (self.base/"Data/map_connections.dat").write_bytes(serialize([]))
        (self.base/"PBS/map_connections.txt").write_bytes(b"# Synthetic isolated baseline\n")
        (self.base/"PBS/map_metadata.txt").write_bytes(b"[002]\nName = Synthetic\n")
        maps=exp.visual.upgrade(self.ready,self.mapping,self.meta["tileset_ids"],self.events,self.start)
        maps,components,imported=pv.apply_maps(maps,mapping,source)
        self.assertEqual(len(imported),10)
        self.assertEqual(imported[pv.LAKEFRONT]["source_id"],195)
        self.assertEqual(len(components[pv.LAKEFRONT]),103)
        maps,events,start=exp.compile_events(maps,mapping,components,{**pv.ANCHORS,**pv.INTERIOR_ANCHORS})
        out,report=pv.bind_audio_and_connections(maps,mapping,components,source,self.base)
        self.assertEqual([p["reachable_seam_tiles"] for p in report["connections"]],[8,5,6,4,0,0])
        self.assertEqual(len(report["audio_files"]),7)
        out,story=pv.extend_lake_story(out,mapping,components)
        self.assertEqual(story["portal_pairs"],2)
        self.assertEqual(story["autoruns"],5)
        self.assertEqual(len(read_marshal(out["Data/map_connections.dat"],"LIVE_CONNECTIONS")),4)
        masks=pv.movement_masks(out,mapping)
        pv.verify_starter_corridor(masks,mapping)
        self.assertEqual(masks[mapping["SINNOH_LAKE_VERITY"]][42][44:46],"..")
        self.assertEqual(masks[mapping["SINNOH_LAKE_VERITY"]][44][44:46],"##")
        self.assertTrue(any("g" in row for row in masks[mapping["SINNOH_ROUTE_201"]]))
        print("SINNOH_REAL_GRASSLESS_STARTER_CORRIDOR_AND_4_NATIVE_SEAMS_OK",flush=True)
        infos=read_marshal(out["Data/MapInfos.rxdata"],"LIVE_INFOS")
        self.assertEqual(infos[451].attrs["@name"],b"Verity Lakefront")
        count=0;autoruns=[]
        for sym,mid in mapping.items():
            m=read_marshal(out["Data/Map%03d.rxdata"%mid],"LIVE_MAP")
            es=m.attrs["@events"];count+=len(es)
            for event in es.values():
                xy=(event.attrs["@x"],event.attrs["@y"])
                self.assertIn(xy,components[sym])
                pages=event.attrs["@pages"]
                if event.attrs["@name"]==b"SN_BEDROOM_TO_1F":
                    ops=pages[0].attrs["@list"]
                    self.assertEqual([c.attrs["@code"] for c in ops],[111,201,0,412,0])
                    self.assertIn(b"BlueSinnohPilot.setup_profile",ops[0].attrs["@parameters"][1])
                if pages[0].attrs["@trigger"]==3:
                    self.assertEqual(len(pages),2)
                    self.assertTrue(pages[1].attrs["@condition"].attrs["@self_switch_valid"])
                    autoruns.append(event.attrs["@name"])
                    if event.attrs["@name"]==b"SN_PROFILE_SETUP" and shutil.which("ruby"):
                        script=pages[0].attrs["@list"][0].attrs["@parameters"][0].decode("ascii")
                        run=subprocess.run([shutil.which("ruby"),"-c"],input=script,text=True,capture_output=True,timeout=15)
                        self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            if sym==pv.LAKEFRONT:
                self.assertEqual({(e.attrs["@x"],e.attrs["@y"]) for e in es.values()},{(10,2),(11,2)})
                for e in es.values():
                    ops=e.attrs["@pages"][0].attrs["@list"]
                    self.assertEqual(ops[0].attrs["@code"],111)
                    self.assertEqual(ops[1].attrs["@parameters"][1],mapping["SINNOH_LAKE_VERITY"])
        self.assertEqual(count,32)
        self.assertEqual(len(autoruns),5)
        self.assertIn(b"SN_PROFILE_SETUP",autoruns)
        lake=read_marshal(out["Data/Map%03d.rxdata"%mapping["SINNOH_LAKE_VERITY"]],"LIVE_BALLS")
        balls=[e for e in lake.attrs["@events"].values() if e.attrs["@name"].startswith(b"SN_BALL_")]
        self.assertEqual(len(balls),3)
        for e in balls:
            pages=e.attrs["@pages"]
            self.assertEqual(len(pages),2)
            self.assertEqual(pages[1].attrs["@condition"].attrs["@self_switch_ch"],b"B")
            self.assertEqual(pages[1].attrs["@graphic"].attrs["@character_name"],b"")
            self.assertTrue(pages[1].attrs["@through"])
        lab=read_marshal(out["Data/Map%03d.rxdata"%mapping["SINNOH_PROFESSOR_ROWAN_LABORATORY"]],"LIVE_LAB")
        handlers=[c.attrs["@parameters"][0] for e in lab.attrs["@events"].values() for p in e.attrs["@pages"] for c in p.attrs["@list"] if c.attrs["@code"]==355]
        self.assertEqual(handlers.count(b"BlueSinnohPilot.lab_reward"),2)
        print("SINNOH_REAL_STARTER_PAGES_AND_LAB_HANDLERS_OK",flush=True)
        # Exercise the new coverage layer after preserving all old checks.
        (self.base/"PBS/encounters.txt").write_bytes(b"[002]\nLand,21\n    100,PIDGEY,5\n")
        roster={m for methods in pv.LAND_ROSTER.values() for rows in methods.values() for _,m,_,_ in rows}
        roster.update(m for rows in pv.WATER_ROSTER.values() for _,m,_,_ in rows)
        roster.update(t[3] for t in pv.ROUTE202_TRAINERS)
        with patch("pbs.catalogue",side_effect=lambda base,kind: roster if kind=="pokemon" else {"YOUNGSTER","LASS"}):
            pbs,coverage=pv.coverage_encounters(self.base,mapping,masks)
            trainers=pv.route202_trainer_pbs(self.base)
        self.assertEqual(len(coverage),10)
        self.assertTrue(pbs.startswith(b"[002]\n"))
        self.assertEqual({sym for sym,v in coverage.items() if "Land" in v["methods"]},set(pv.LAND_ROSTER))
        self.assertTrue(all(v["grass_cells"]==0 or "Land" in v["methods"] for v in coverage.values()))
        self.assertIn(b"[YOUNGSTER,Tristan,202]",trainers)
        self.assertIn(b"[LASS,Natalie,202]",trainers)
        self.assertIn(b"[YOUNGSTER,Logan,202]",trainers)
        self.assertIn(b"Pokemon = BURMY,5",trainers)
        expanded,positions=pv.route202_trainer_events(out,mapping,components)
        self.assertEqual(len(positions),3)
        self.assertEqual(len({tuple(t["position"]) for t in positions}),3)
        route=read_marshal(expanded["Data/Map%03d.rxdata"%mapping["SINNOH_ROUTE_202"]],"LIVE_TRAINERS")
        self.assertEqual(len(route.attrs["@events"]),4)
        for t in positions:
            self.assertIn(tuple(t["position"]),components["SINNOH_ROUTE_202"])
            page=route.attrs["@events"][t["event_id"]].attrs["@pages"][0].attrs
            self.assertEqual(page["@trigger"],2)
            self.assertIn(t["key"].encode(),page["@list"][0].attrs["@parameters"][0])
        self.assertEqual(sum(len(read_marshal(expanded["Data/Map%03d.rxdata"%mid],"COVERAGE_MAP").attrs["@events"]) for mid in mapping.values()),35)
        print("SINNOH_REAL_10_MAP_COVERAGE_3_TRAINERS_35_EVENTS_OK",flush=True)
        entries=exp.qa_teleport.build(expanded,mapping,components)
        self.assertEqual(sum(row[3] is not None for row in entries),10)
        self.assertEqual(sum(row[2]=="Rotas" for row in entries),30)
        self.assertEqual(sum(row[2]=="Cidades e vilarejos" for row in entries),14)
        for sym,label,category,dest in entries:
            if dest is None:
                self.assertNotIn(sym,mapping)
                continue
            mid,x,y=dest
            self.assertEqual(mid,mapping[sym])
            self.assertIn((x,y),components[sym])
            world=read_marshal(expanded["Data/Map%03d.rxdata"%mid],"TELEPORT_MAP")
            self.assertFalse(any((x,y)==(e.attrs["@x"],e.attrs["@y"]) for e in world.attrs["@events"].values()))
        if shutil.which("ruby"):
            proc=subprocess.run([shutil.which("ruby"),"-c"],input=exp.qa_teleport.plugin(entries),capture_output=True,timeout=30)
            self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
        print("SINNOH_REAL_10_SAFE_QA_TELEPORT_DESTINATIONS_OK",flush=True)
        before=dict(expanded)
        tex,code,forest=exp.forest_edge.build(expanded,mapping)
        self.assertEqual(before,expanded)
        self.assertEqual(forest["map_ids"],sorted(mapping[sym] for sym in pv.donor_maps(mapping)))
        self.assertEqual(len(forest["map_ids"]),6)
        self.assertFalse(forest["geometry_changed"])
        self.assertEqual(exp.qa_teleport.build(expanded,mapping,components),entries)
        self.assertEqual(pv.movement_masks(expanded,mapping),masks)
        width,height,rgba=exp.forest_edge.atlas_pixels(
            pv.png(256,64,b"\xff"*(256*64*4)))
        self.assertEqual((width,height),(256,64))
        self.assertEqual(pv.dims(tex),(64,64))
        self.assertIn(forest["art"],("local_repeated_green_blocked_donor_patch","original_tree_fallback"))
        # Validate the generated texture is opaque, and syntax of runtime hook.
        import zlib,struct
        pos=8;parts=[]
        while pos+12<=len(tex):
            n=struct.unpack_from(">I",tex,pos)[0]
            if tex[pos+4:pos+8]==b"IDAT":parts.append(tex[pos+8:pos+8+n])
            pos+=n+12
        scan=zlib.decompress(b"".join(parts))
        self.assertEqual(len(scan),64*(64*4+1))
        self.assertTrue(all(scan[y*257+4+x*4]==255 for y in range(64) for x in range(64)))
        if shutil.which("ruby"):
            result=subprocess.run([shutil.which("ruby"),"-c"],input=code,capture_output=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        print("SINNOH_REAL_6_FOREST_EDGES_10_MAPS_35_EVENTS_UNCHANGED_OK",flush=True)
        print("SINNOH_F02_TEXTURE_SOURCE "+forest["art"],flush=True)
        # F04 is append-only: compare all ten original maps, their tile
        # tables, movement masks, connections, and 22 safe destinations.
        city=exp.city_expansion
        all_maps,all_ids,all_components,city_report=city.append(expanded,mapping,components,source,{2})
        self.assertEqual(len(all_ids),22)
        self.assertEqual(len(city_report),12)
        self.assertTrue(all(all_ids[k]==v for k,v in mapping.items()))
        for mid in mapping.values():
            rel="Data/Map%03d.rxdata"%mid
            self.assertEqual(all_maps[rel],expanded[rel])
        self.assertEqual(all_maps["Data/map_connections.dat"],expanded["Data/map_connections.dat"])
        old_tiles=read_marshal(expanded["Data/Tilesets.rxdata"],"OLD_TILES")
        new_tiles=read_marshal(all_maps["Data/Tilesets.rxdata"],"NEW_TILES")
        self.assertEqual(serialize(new_tiles[:len(old_tiles)]),serialize(old_tiles))
        self.assertEqual(len(new_tiles)-len(old_tiles),12)
        all_entries=exp.qa_teleport.build(all_maps,all_ids,all_components)
        self.assertEqual(sum(r[3] is not None for r in all_entries),22)
        self.assertEqual(sum(r[3] is not None and r[2]=="Cidades e vilarejos" for r in all_entries),14)
        previous={r[0]:r[3] for r in entries if r[3] is not None}
        self.assertEqual({r[0]:r[3] for r in all_entries if r[0] in previous},previous)
        self.assertEqual(sum(len(read_marshal(all_maps["Data/Map%03d.rxdata"%mid],"F04_MAP").attrs["@events"]) for mid in all_ids.values()),35)
        all_masks=pv.movement_masks(all_maps,all_ids,extra_symbols=city.CITIES)
        self.assertEqual({mid:all_masks[mid] for mid in masks},masks)
        self.assertEqual(len(all_masks),18)
        for row in all_entries:
            if row[0] in city.CITIES:
                mid,x,y=row[3]
                self.assertEqual(all_masks[mid][y][x],".")
                self.assertEqual(row[3],city_report[row[0]]["safe_spawn"])
        _,all_forest,all_forest_report=exp.forest_edge.build(all_maps,all_ids,extra_symbols=city.CITIES)
        self.assertEqual(len(all_forest_report["map_ids"]),18)
        if shutil.which("ruby"):
            for script in (all_forest,exp.qa_teleport.plugin(all_entries),pv.movement_plugin(all_masks,all_ids["SINNOH_ROUTE_202"])):
                run=subprocess.run([shutil.which("ruby"),"-c"],input=script,capture_output=True,timeout=30)
                self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        print("SINNOH_REAL_F04_14_CITIES_22_TELEPORTS_35_EVENTS_18_EXTERIORS_OK",flush=True)
        routes=exp.route_expansion
        full_maps,full_ids,full_components,route_report=routes.append(all_maps,all_ids,all_components,source,{2})
        self.assertEqual(len(full_ids),56)
        self.assertEqual(len(route_report),34)
        self.assertEqual({k:full_ids[k] for k in all_ids},all_ids)
        for mid in all_ids.values():
            rel="Data/Map%03d.rxdata"%mid
            self.assertEqual(full_maps[rel],all_maps[rel])
        self.assertEqual(full_maps["Data/map_connections.dat"],all_maps["Data/map_connections.dat"])
        self.assertEqual(full_maps["PBS/map_connections.txt"],all_maps["PBS/map_connections.txt"])
        full_tiles=read_marshal(full_maps["Data/Tilesets.rxdata"],"F05_TILES")
        self.assertEqual(serialize(full_tiles[:len(new_tiles)]),serialize(new_tiles))
        self.assertEqual(len(full_tiles)-len(new_tiles),34)
        full_entries=exp.qa_teleport.build(full_maps,full_ids,full_components)
        self.assertEqual(len(full_entries),139)
        self.assertEqual(sum(r[3] is not None for r in full_entries),56)
        self.assertEqual(sum(r[3] is not None and r[2]=="Rotas" for r in full_entries),36)
        previous={r[0]:r[3] for r in all_entries if r[3] is not None}
        self.assertEqual({r[0]:r[3] for r in full_entries if r[0] in previous},previous)
        self.assertEqual(sum(len(read_marshal(full_maps["Data/Map%03d.rxdata"%mid],"F05_MAP").attrs["@events"]) for mid in full_ids.values()),35)
        full_masks=pv.movement_masks(full_maps,full_ids,extra_symbols=city.CITIES|routes.ROUTES)
        self.assertEqual({mid:full_masks[mid] for mid in all_masks},all_masks)
        self.assertEqual(len(full_masks),52)
        for row in full_entries:
            if row[0] in routes.ROUTES:
                mid,x,y=row[3]
                self.assertEqual(full_masks[mid][y][x],".")
                self.assertEqual(row[3],route_report[row[0]]["safe_spawn"])
        _,full_forest,full_forest_report=exp.forest_edge.build(full_maps,full_ids,extra_symbols=city.CITIES|routes.ROUTES)
        self.assertEqual(len(full_forest_report["map_ids"]),52)
        if shutil.which("ruby"):
            for script in (full_forest,exp.qa_teleport.plugin(full_entries),pv.movement_plugin(full_masks,full_ids["SINNOH_ROUTE_202"])):
                run=subprocess.run([shutil.which("ruby"),"-c"],input=script,capture_output=True,timeout=30)
                self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        print("SINNOH_REAL_F05_30_ROUTES_56_TELEPORTS_35_EVENTS_52_EXTERIORS_OK",flush=True)
        natural=exp.natural_expansion
        f06_maps,f06_ids,f06_components,natural_report=natural.append(full_maps,full_ids,full_components,source,{2})
        self.assertEqual(len(f06_ids),91)
        self.assertEqual(len(natural_report),35)
        self.assertEqual({k:f06_ids[k] for k in full_ids},full_ids)
        for mid in full_ids.values():
            rel="Data/Map%03d.rxdata"%mid
            self.assertEqual(f06_maps[rel],full_maps[rel])
        self.assertEqual(f06_maps["Data/map_connections.dat"],full_maps["Data/map_connections.dat"])
        self.assertEqual(f06_maps["PBS/map_connections.txt"],full_maps["PBS/map_connections.txt"])
        f06_tiles=read_marshal(f06_maps["Data/Tilesets.rxdata"],"F06_TILES")
        self.assertEqual(serialize(f06_tiles[:len(full_tiles)]),serialize(full_tiles))
        self.assertEqual(len(f06_tiles)-len(full_tiles),35)
        entries=exp.qa_teleport.build(f06_maps,f06_ids,f06_components)
        self.assertEqual(len(entries),152)
        self.assertEqual(sum(r[3] is not None for r in entries),91)
        self.assertEqual({r[0]:r[3] for r in entries if r[0] in full_ids},{r[0]:r[3] for r in full_entries if r[3] is not None})
        self.assertEqual(sum(len(read_marshal(f06_maps["Data/Map%03d.rxdata"%mid],"F06_MAP").attrs["@events"]) for mid in f06_ids.values()),35)
        masks=pv.movement_masks(f06_maps,f06_ids,extra_symbols=city.CITIES|routes.ROUTES|natural.NATURAL)
        self.assertEqual({mid:masks[mid] for mid in full_masks},full_masks)
        for row in entries:
            if row[0] in natural.NATURAL:
                mid,x,y=row[3]
                self.assertEqual(masks[mid][y][x],".")
                self.assertEqual(row[3],natural_report[row[0]]["safe_spawn"])
        _,forest,forest_report=exp.forest_edge.build(f06_maps,f06_ids,extra_symbols=city.CITIES|routes.ROUTES|natural.OUTDOORS)
        self.assertEqual(len(forest_report["map_ids"]),64)
        self.assertFalse({f06_ids[sym] for sym in natural.NATURAL-natural.OUTDOORS}&set(forest_report["map_ids"]))
        if shutil.which("ruby"):
            for script in (forest,exp.qa_teleport.plugin(entries),pv.movement_plugin(masks,f06_ids["SINNOH_ROUTE_202"])):
                run=subprocess.run([shutil.which("ruby"),"-c"],input=script,capture_output=True,timeout=30)
                self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        print("SINNOH_REAL_F06_35_NATURAL_MAPS_91_TELEPORTS_35_EVENTS_64_EXTERIORS_OK",flush=True)
        interior=exp.interior_expansion
        f07_maps,f07_ids,f07_components,interior_report=interior.append(f06_maps,f06_ids,f06_components,source,{2})
        self.assertEqual(len(f07_ids),127)
        self.assertEqual(len(interior_report),36)
        self.assertEqual({k:f07_ids[k] for k in f06_ids},f06_ids)
        for mid in f06_ids.values():
            rel="Data/Map%03d.rxdata"%mid
            self.assertEqual(f07_maps[rel],f06_maps[rel])
        for rel in ("Data/map_connections.dat","PBS/map_connections.txt"):
            self.assertEqual(f07_maps[rel],f06_maps[rel])
        f07_tiles=read_marshal(f07_maps["Data/Tilesets.rxdata"],"F07_TILES")
        self.assertEqual(serialize(f07_tiles[:len(f06_tiles)]),serialize(f06_tiles))
        self.assertEqual(len(f07_tiles)-len(f06_tiles),36)
        f07_entries=exp.qa_teleport.build(f07_maps,f07_ids,f07_components)
        self.assertEqual(len(f07_entries),188)
        self.assertEqual(sum(r[3] is not None for r in f07_entries),127)
        self.assertEqual({r[0]:r[3] for r in f07_entries if r[0] in f06_ids},{r[0]:r[3] for r in entries if r[3] is not None})
        self.assertEqual(sum(len(read_marshal(f07_maps["Data/Map%03d.rxdata"%mid],"F07_MAP").attrs["@events"]) for mid in f07_ids.values()),35)
        f07_masks=pv.movement_masks(f07_maps,f07_ids,extra_symbols=city.CITIES|routes.ROUTES|natural.NATURAL|interior.INTERIORS)
        self.assertEqual({mid:f07_masks[mid] for mid in masks},masks)
        for row in f07_entries:
            if row[0] in interior.INTERIORS:
                mid,x,y=row[3]
                self.assertEqual(f07_masks[mid][y][x],".")
                report=interior_report[row[0]]
                self.assertEqual(row[3],report["safe_spawn"])
                self.assertEqual(report["source_tileset_id"],25)
                self.assertFalse(report["outdoor"])
                self.assertFalse(any(f07_tiles[report["target_tileset_id"]].attrs["@autotile_names"]))
        _,f07_forest,f07_forest_report=exp.forest_edge.build(f07_maps,f07_ids,extra_symbols=city.CITIES|routes.ROUTES|natural.OUTDOORS)
        self.assertEqual(f07_forest_report["map_ids"],forest_report["map_ids"])
        self.assertFalse({f07_ids[sym] for sym in interior.INTERIORS}&set(f07_forest_report["map_ids"]))
        if shutil.which("ruby"):
            for script in (f07_forest,exp.qa_teleport.plugin(f07_entries),pv.movement_plugin(f07_masks,f07_ids["SINNOH_ROUTE_202"])):
                run=subprocess.run([shutil.which("ruby"),"-c"],input=script,capture_output=True,timeout=30)
                self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        print("SINNOH_REAL_F07_36_INTERIORS_127_TELEPORTS_35_EVENTS_64_EXTERIORS_OK",flush=True)
        connection=exp.connection_expansion
        f08_maps,cr=connection.append(f07_maps,f07_ids,f07_components,source)
        self.assertEqual((cr["directed_candidates"],cr["reciprocal_candidates"]),(145,69))
        self.assertGreater(len(cr["portals"])+len(cr["seams"]),0)
        self.assertTrue({(79,77),(84,104),(91,90),(110,96),(151,150),(157,159),(214,206)}<={tuple(r["source_ids"]) for r in cr["seams"]})
        self.assertEqual(cr["portal_directed_accepted"]+cr["portal_directed_pending"],145)
        for portal in cr["portals"]:
            mid,x,y=portal["from"];dst,dx,dy=portal["to"]
            self.assertEqual(f07_masks[mid][y][x],".")
            self.assertEqual(f07_masks[dst][dy][dx],".")
            if portal["approach_witness"] is not None:
                self.assertEqual(connection.distance(portal["from"][1:],portal["original_from"][1:]),1)
                self.assertEqual(portal["trigger"],0)
                witnesses=[p for p in cr["portals"] if p["source_id"]==portal["target_source_id"]
                    and p["source_event_id"]==portal["approach_witness"] and p["target_source_id"]==portal["source_id"]]
                self.assertEqual(len(witnesses),1)
                self.assertEqual(witnesses[0]["to"],portal["from"])
            if any(p["to"]==portal["from"] for p in cr["portals"]):
                self.assertEqual(portal["trigger"],0)
        self.assertEqual(f08_maps["Data/Tilesets.rxdata"],f07_maps["Data/Tilesets.rxdata"])
        self.assertEqual(f08_maps["Data/MapInfos.rxdata"],f07_maps["Data/MapInfos.rxdata"])
        self.assertEqual(exp.qa_teleport.build(f08_maps,f07_ids,f07_components),f07_entries)
        self.assertEqual(pv.movement_masks(f08_maps,f07_ids,extra_symbols=city.CITIES|routes.ROUTES|natural.NATURAL|interior.INTERIORS),f07_masks)
        for sym,mid in f07_ids.items():
            rel="Data/Map%03d.rxdata"%mid
            old=read_marshal(f07_maps[rel],"F08_OLD");new=read_marshal(f08_maps[rel],"F08_NEW")
            if sym in city.OLD:self.assertEqual(f08_maps[rel],f07_maps[rel])
            previous=old.attrs.pop("@events");current=new.attrs.pop("@events")
            self.assertEqual(serialize(old,connection.EVENT_CLASSES),serialize(new,connection.EVENT_CLASSES))
            for eid,event in previous.items():
                self.assertEqual(serialize(event,connection.EVENT_CLASSES),serialize(current[eid],connection.EVENT_CLASSES))
        self.assertTrue(f08_maps["PBS/map_connections.txt"].startswith(f07_maps["PBS/map_connections.txt"]))
        print("SINNOH_REAL_F08_145_DIRECTED_69_RECIPROCAL_CANDIDATES_127_MAPS_SAFE_SUBSET_OK",flush=True)
        baseline=json.loads((connection.ROOT/"data/regions/sinnoh-f08-approved-portals.json").read_text("utf-8"))
        def signature(portal):
            return {"source_id":portal["source_id"],"source_event_id":portal["source_event_id"],
                "target_source_id":portal["target_source_id"],"from_xy":portal["from"][1:],
                "to_xy":portal["to"][1:],"trigger":portal["trigger"],"event_id":portal["event_id"]}
        self.assertEqual([signature(p) for p in cr["portals"]],baseline["portals"])
        f08b_maps,br=connection.append(f07_maps,f07_ids,f07_components,source,refine=True)
        self.assertEqual([signature(p) for p in br["portals"][:49]],baseline["portals"])
        self.assertEqual(br["baseline_portals"],49)
        self.assertEqual(br["seams"],cr["seams"])
        self.assertEqual(exp.qa_teleport.build(f08b_maps,f07_ids,f07_components),f07_entries)
        self.assertEqual(pv.movement_masks(f08b_maps,f07_ids,extra_symbols=city.CITIES|routes.ROUTES|natural.NATURAL|interior.INTERIORS),f07_masks)
        for mid in f07_ids.values():
            rel="Data/Map%03d.rxdata"%mid
            old=read_marshal(f08_maps[rel],"F08B_OLD");new=read_marshal(f08b_maps[rel],"F08B_NEW")
            before=old.attrs.pop("@events");after=new.attrs.pop("@events")
            self.assertEqual(serialize(old,connection.EVENT_CLASSES),serialize(new,connection.EVENT_CLASSES))
            for eid,event in before.items():
                self.assertEqual(serialize(event,connection.EVENT_CLASSES),serialize(after[eid],connection.EVENT_CLASSES))
        for portal in br["portals"][49:]:
            mid,x,y=portal["from"];dst,dx,dy=portal["to"]
            self.assertEqual(f07_masks[mid][y][x],".")
            self.assertEqual(f07_masks[dst][dy][dx],".")
            self.assertEqual(portal["trigger"],0)
            if portal["approach_mode"]=="diagonal":
                self.assertEqual(connection.distance(portal["from"][1:],portal["original_from"][1:]),1)
        print("SINNOH_REAL_F08B_49_BASELINE_PORTALS_7_SEAMS_127_MAPS_PRESERVED_OK",flush=True)
        f08c=exp.f08c_expansion
        f08c_maps,f08c_ids,f08c_components,extra=f08c.append(f08b_maps,f07_ids,f07_components,source,{2},br)
        self.assertEqual(len(f08c_ids),131)
        self.assertEqual({k:f08c_ids[k] for k in f07_ids},f07_ids)
        self.assertEqual(set(extra["maps"]),f08c.EXTERIORS)
        self.assertEqual(f08c_maps["Data/map_connections.dat"],f08b_maps["Data/map_connections.dat"])
        self.assertEqual(f08c_maps["PBS/map_connections.txt"],f08b_maps["PBS/map_connections.txt"])
        entries=exp.qa_teleport.build(f08c_maps,f08c_ids,f08c_components)
        self.assertEqual(len(entries),len(f07_entries))
        self.assertEqual(len({r[0] for r in entries}),len(entries))
        self.assertEqual([r[:3] for r in entries],[r[:3] for r in f07_entries])
        self.assertEqual({r[0]:r for r in entries if r[0] not in f08c.EXTERIORS},
                         {r[0]:r for r in f07_entries if r[0] not in f08c.EXTERIORS})
        for sym in f08c.EXTERIORS:
            previous=next(r for r in f07_entries if r[0]==sym)
            current=next(r for r in entries if r[0]==sym)
            self.assertIsNone(previous[3])
            self.assertEqual(current[3],extra["maps"][sym]["safe_spawn"])
        self.assertGreaterEqual(extra["new_portals"],10)
        self.assertTrue({(163,168),(168,163),(163,171),(171,163),(166,169),(169,166),(166,172),(172,166),(166,188),(188,166)}
                        <={(p["source_id"],p["target_source_id"]) for p in extra["portals"]})
        masks=pv.movement_masks(f08c_maps,f08c_ids,extra_symbols=city.CITIES|routes.ROUTES|natural.NATURAL|interior.INTERIORS|f08c.EXTERIORS)
        self.assertEqual({mid:masks[mid] for mid in f07_masks},f07_masks)
        for mid in f07_ids.values():
            rel="Data/Map%03d.rxdata"%mid
            old=read_marshal(f08b_maps[rel],"F08C_OLD");new=read_marshal(f08c_maps[rel],"F08C_NEW")
            before=old.attrs.pop("@events");after=new.attrs.pop("@events")
            self.assertEqual(serialize(old,connection.EVENT_CLASSES),serialize(new,connection.EVENT_CLASSES))
            for eid,event in before.items():
                self.assertEqual(serialize(event,connection.EVENT_CLASSES),serialize(after[eid],connection.EVENT_CLASSES))
        for portal in extra["portals"]:
            mid,x,y=portal["from"];dst,dx,dy=portal["to"]
            self.assertEqual(masks[mid][y][x],".")
            self.assertEqual(masks[dst][dy][dx],".")
            self.assertEqual(portal["trigger"],0)
        print("SINNOH_REAL_F08C_4_EXTERIORS_131_MAPS_63_BASELINE_PORTALS_7_SEAMS_PRESERVED_OK",flush=True)
        f09=exp.f09_encounters
        refs=f09.reviewed()
        # Species fixture is explicit; actual installer validates local PBS.
        allowed={m for sym in f09.BALANCE for m in refs[sym]["reference_species"]}
        encounter_raw,encounter_report,stats=f09.build(pbs,coverage,f08c_ids,masks,allowed)
        self.assertEqual(stats["maps_audited"],131)
        self.assertTrue(encounter_raw.startswith(pbs))
        self.assertGreater(stats["new_tables"],0)
        self.assertEqual({s:encounter_report[s] for s in coverage},coverage)
        self.assertFalse(stats["original_weights_verified"])
        self.assertFalse(stats["native_verified"])
        for sym,row in stats["areas"].items():
            if row["status"]=="AUTHORED_QA_TABLE":
                self.assertIn(("[%03d] # %s"%(f08c_ids[sym],sym)).encode("ascii"),encounter_raw)
                self.assertTrue(row["grass_cells"]>0 or row["methods"]==["Cave"])
        stats["donor_encounter_inventory"]=f09.source_inventory(source)
        print("SINNOH_F09_ENCOUNTER_REPORT "+json.dumps(stats,sort_keys=True),flush=True)
        print("SINNOH_REAL_F09A_131_MAPS_ENCOUNTER_COVERAGE_QA_BASELINE_PRESERVED_OK",flush=True)
        f09b=exp.f09b_original
        donor=f09b.read_source(source)
        sections,_=f09b.parse(donor)
        # Fixture species only: actual installer validates the local catalog.
        donor_species={m for section in sections.values() for table in section["methods"].values() for _,m,_,_ in table["slots"]}
        expanded_pbs,expanded_coverage,original_stats=f09b.build(encounter_raw,encounter_report,f08c_ids,masks,donor,donor_species)
        self.assertEqual(original_stats["maps_audited"],131)
        self.assertEqual(original_stats["original_file_sha256"],f09b.SHA256)
        self.assertTrue(all(set(row["methods"])<=set(expanded_coverage[s]["methods"]) for s,row in encounter_report.items()))
        self.assertTrue(all(m not in f09b.AQUATIC for r in original_stats["accepted"] for m in [r["method"]]))
        old_sections,_=f09b.parse(encounter_raw);new_sections,_=f09b.parse(expanded_pbs)
        for key,row in old_sections.items():
            for method,table in row["methods"].items():
                self.assertEqual(new_sections[key]["methods"][method],table)
        original_stats["species_validation"]="SYNTHETIC_DONOR_SPECIES_FIXTURE_NOT_LOCAL_DATABASE"
        print("SINNOH_F09B_ORIGINAL_REPORT "+json.dumps(original_stats,sort_keys=True),flush=True)
        print("SINNOH_REAL_F09B_131_MAPS_ORIGINAL_PBS_AUDITED_BASELINE_PRESERVED_OK",flush=True)
        f09c=exp.f09c_refinement
        self.assertEqual(len(original_stats["accepted"]),99)
        final_pbs,final_coverage,refined=f09c.build(expanded_pbs,expanded_coverage,f08c_ids,masks,donor,donor_species,original_stats)
        self.assertEqual(refined["baseline_original_methods"],99)
        self.assertEqual(len(refined["weight_totals"]),21)
        self.assertTrue(all(set(row["methods"])<=set(final_coverage[s]["methods"]) for s,row in expanded_coverage.items()))
        self.assertFalse(refined["water_access_verified"])
        aquatic={r["symbol"] for r in original_stats["rejected"] if r["reason"]=="water_access_pending"}
        refined["aquatic_terrain_evidence"]=f09c.terrain_summary(f08c_maps,f08c_ids,masks,aquatic)
        refined["species_validation"]="SYNTHETIC_DONOR_SPECIES_FIXTURE_NOT_LOCAL_DATABASE"
        print("SINNOH_F09C_REFINEMENT_REPORT "+json.dumps(refined,sort_keys=True),flush=True)
        print("SINNOH_REAL_F09C_131_MAPS_99_ORIGINAL_METHODS_21_WEIGHT_CANDIDATES_AUDITED_OK",flush=True)
        f09d=exp.f09d_relative
        relative_pbs,relative_coverage,relative_stats,expected=f09d.build(final_pbs,final_coverage,f08c_ids,masks,donor,donor_species,refined)
        self.assertEqual(relative_stats["candidate_methods"],20)
        self.assertEqual(len(relative_stats["accepted"])+len(relative_stats["rejected"]),20)
        self.assertTrue(all(set(row["methods"])<=set(relative_coverage[s]["methods"]) for s,row in final_coverage.items()))
        self.assertFalse(relative_stats["water_access_verified"])
        old_sections,_=f09b.parse(final_pbs);new_sections,_=f09b.parse(relative_pbs)
        for key,row in old_sections.items():
            for method,table in row["methods"].items():
                self.assertEqual(new_sections[key]["methods"][method],table)
        for mid,methods in expected.items():
            for method,slots in methods.items():
                self.assertEqual(new_sections[(mid,0)]["methods"][method]["slots"],[tuple(s) for s in slots])
        relative_stats["species_validation"]="SYNTHETIC_DONOR_SPECIES_FIXTURE_NOT_LOCAL_DATABASE"
        print("SINNOH_F09D_RELATIVE_REPORT "+json.dumps(relative_stats,sort_keys=True),flush=True)
        print("SINNOH_REAL_F09D_131_MAPS_100_BASELINE_METHODS_20_RELATIVE_CANDIDATES_AUDITED_OK",flush=True)
        # F10A: read-only source event inventory, no donor text or script output.
        import sinnoh_f10a_inventory as f10a
        before=dict(f08c_maps)
        before_ids=dict(f08c_ids)
        report=f10a.audit(f08c_maps,f08c_ids,masks,f08c_components,source)
        self.assertEqual(report["maps_audited"],131)
        self.assertEqual(report["source_maps_audited"],127)
        self.assertEqual(len(report["without_direct_source_event_mapping"]),4)
        self.assertEqual(report["new_trainers"],0)
        self.assertEqual(report["new_npcs"],0)
        self.assertFalse(report["native_verified"])
        self.assertEqual(f08c_maps,before)
        self.assertEqual(f08c_ids,before_ids)
        self.assertEqual(relative_stats["new_methods"],20)
        self.assertEqual(relative_stats["time_fallback_gaps"],[])
        summary={k:v for k,v in report.items() if k not in ("queue","maps")}
        print("SINNOH_F10A_EVENT_REPORT "+json.dumps(summary,sort_keys=True),flush=True)
        for row in report["maps"]:
            print("SINNOH_F10A_MAP "+json.dumps(row,sort_keys=True),flush=True)
        for row in report["queue"]:
            print("SINNOH_F10A_CANDIDATE "+json.dumps(row,sort_keys=True),flush=True)
        print("SINNOH_REAL_F10A_131_MAPS_127_SOURCE_EVENT_MAPS_AUDITED_BASELINE_PRESERVED_OK",flush=True)
        import sinnoh_f10b_trainers as f10b
        types={t for group in f10b.ALIASES.values() for t in group}
        species={mon for group in f10b.REFERENCES.values() for kind,team in group.values() for mon,level in team}
        baseline={**f08c_maps,"PBS/encounters.txt":relative_pbs}
        ow=os.environ.get("BLUE_SINNOH_PRIVATE_OVERWORLDS")
        prepared,battles,plugin=f10b.build(baseline,f08c_ids,masks,f08c_components,source,types,species,set(),overworlds=Path(ow) if ow else None,revision=2)
        self.assertEqual(battles["all_source_trainer_candidates"],12)
        self.assertEqual(len(battles["all_trainer_diagnostics"]),12)
        self.assertEqual(battles["overworld_archive_checked"],bool(ow))
        self.assertEqual(len({(r["source_id"],r["source_event_id"]) for r in battles["all_trainer_diagnostics"]}),12)
        for row in battles["accepted"]:
            self.assertIn(row["sprite_provenance"],("EXACT_DONOR_OR_LOCAL_SHEET","CLASS_EQUIVALENT_DPPt_OVERWORLD"))
        self.assertEqual(battles["pinned_candidates"],5)
        self.assertEqual(len(battles["accepted"])+len(battles["rejected"]),5)
        self.assertFalse(battles["native_verified"])
        self.assertFalse(battles["water_enabled"])
        changed={r["map_id"] for r in battles["accepted"]}
        for path,raw in baseline.items():
            if path not in {"Data/Map%03d.rxdata"%mid for mid in changed}:
                self.assertEqual(prepared[path],raw)
        for mid in changed:
            path="Data/Map%03d.rxdata"%mid
            old=read_marshal(baseline[path],"F10B_OLD");new=read_marshal(prepared[path],"F10B_NEW")
            before=old.attrs.pop("@events");after=new.attrs.pop("@events")
            self.assertEqual(serialize(old,connection.EVENT_CLASSES),serialize(new,connection.EVENT_CLASSES))
            for eid,event in before.items():
                self.assertEqual(serialize(event,connection.EVENT_CLASSES),serialize(after[eid],connection.EVENT_CLASSES))
            self.assertEqual(len(after)-len(before),sum(r["map_id"]==mid for r in battles["accepted"]))
        self.assertEqual(exp.qa_teleport.build(prepared,f08c_ids,f08c_components),entries)
        self.assertIn(b"BlueSinnohF10B",plugin)
        battles["species_and_types_validation"]="REFERENCE_FIXTURE_NOT_LOCAL_DATABASE"
        print("SINNOH_F10B_TRAINER_REPORT "+json.dumps(battles,sort_keys=True),flush=True)
        print("SINNOH_REAL_F10B_131_MAPS_5_CANDIDATES_AUDITED_BASELINE_PRESERVED_OK",flush=True)
        if ow:
            print("SINNOH_F10B2_ASSET_REPORT "+json.dumps(battles,sort_keys=True),flush=True)
            print("SINNOH_REAL_F10B2_131_MAPS_12_IDENTITIES_5_PLACEMENTS_ASSETS_AUDITED_OK",flush=True)
            expanded,report3,plugin3=f10b.build(baseline,f08c_ids,masks,f08c_components,source,types,species,set(),overworlds=Path(ow),revision=3)
            self.assertEqual(report3["all_source_trainer_candidates"],12)
            old_by_key={row["key"]:row for row in battles["accepted"]}
            new_by_key={row["key"]:row for row in report3["accepted"]}
            self.assertTrue(set(old_by_key)<=set(new_by_key))
            self.assertIn("F10B_42_31",new_by_key)
            self.assertIn("F10B_79_34",new_by_key)
            self.assertGreaterEqual(report3["new_trainers"],2)
            for key,row in old_by_key.items():
                new=new_by_key[key]
                for field in ("event_id","map_id","position","type","name","version","team","sprite_sha256"):
                    self.assertEqual(row[field],new[field])
            for path,raw in prepared.items():
                if path=="PBS/trainers_sinnoh_f10b.txt":continue
                if path.startswith("Data/Map") and path.endswith(".rxdata") and path!="Data/MapInfos.rxdata":
                    old=read_marshal(raw,"F10B2_OLD");new=read_marshal(expanded[path],"F10B3_NEW")
                    before=old.attrs.pop("@events");after=new.attrs.pop("@events")
                    self.assertEqual(serialize(old,connection.EVENT_CLASSES),serialize(new,connection.EVENT_CLASSES))
                    for eid,event in before.items():
                        self.assertEqual(serialize(event,connection.EVENT_CLASSES),serialize(after[eid],connection.EVENT_CLASSES))
                else:self.assertEqual(expanded[path],raw)
            self.assertEqual(exp.qa_teleport.build(expanded,f08c_ids,f08c_components),entries)
            self.assertFalse(report3["native_verified"])
            self.assertFalse(report3["water_enabled"])
            self.assertIn(b"BlueSinnohF10B",plugin3)
            self.assertEqual({q["reason"] for q in report3["rejected"] if q["source_id"]==42 and q["source_event_id"] in (29,30)},{"double_battle_pending"})
            report3["species_and_types_validation"]="REFERENCE_FIXTURE_NOT_LOCAL_DATABASE"
            print("SINNOH_F10B3_TRAINER_REPORT "+json.dumps(report3,sort_keys=True),flush=True)
            print("SINNOH_REAL_F10B3_131_MAPS_JUSTIN_SEAN_BASELINE_PRESERVED_OK",flush=True)
            pair_types={kind for kind,name,team in f10b.PAIR_TEAMS.values()}
            pair_species={mon for kind,name,team in f10b.PAIR_TEAMS.values() for mon,level in team}
            more,report4,plugin4=f10b.build(baseline,f08c_ids,masks,f08c_components,source,types|pair_types,species|pair_species,set(),overworlds=Path(ow),revision=4)
            by_key={row["key"]:row for row in report4["accepted"]}
            self.assertTrue(set(new_by_key)<=set(by_key))
            self.assertEqual(len(report4["f10b4_groups"]),2)
            self.assertEqual(len({"F10B_42_29","F10B_42_30"}&set(by_key)) in (0,2),True)
            for key,row in new_by_key.items():
                for field in ("event_id","map_id","position","type","name","version","team","sprite_sha256"):
                    self.assertEqual(row[field],by_key[key][field])
            for path,raw in expanded.items():
                if path=="PBS/trainers_sinnoh_f10b.txt":continue
                if path.startswith("Data/Map") and path.endswith(".rxdata") and path!="Data/MapInfos.rxdata":
                    old=read_marshal(raw,"F10B3_OLD");new=read_marshal(more[path],"F10B4_NEW")
                    before=old.attrs.pop("@events");after=new.attrs.pop("@events")
                    self.assertEqual(serialize(old,connection.EVENT_CLASSES),serialize(new,connection.EVENT_CLASSES))
                    for eid,event in before.items():
                        self.assertEqual(serialize(event,connection.EVENT_CLASSES),serialize(after[eid],connection.EVENT_CLASSES))
                else:self.assertEqual(more[path],raw)
            self.assertEqual(exp.qa_teleport.build(more,f08c_ids,f08c_components),entries)
            self.assertFalse(report4["native_verified"])
            self.assertFalse(report4["water_enabled"])
            self.assertIn(b"TrainerBattle.start_core",plugin4)
            report4["species_and_types_validation"]="REFERENCE_FIXTURE_NOT_LOCAL_DATABASE"
            print("SINNOH_F10B4_TRAINER_REPORT "+json.dumps(report4,sort_keys=True),flush=True)
            print("SINNOH_REAL_F10B4_131_MAPS_DOUBLE_ATOMIC_AND_SAFE_ACCESS_AUDITED_OK",flush=True)
            final5,report5,plugin5=f10b.build(baseline,f08c_ids,masks,f08c_components,source,types|pair_types|{"CRUSHGIRL"},species|pair_species,set(),overworlds=Path(ow),revision=5)
            by_key5={row["key"]:row for row in report5["accepted"]}
            self.assertTrue(set(by_key)<=set(by_key5))
            self.assertEqual(len(report5["f10b5_access_report"]),7)
            for key,row in by_key.items():
                for field in ("event_id","map_id","position","type","name","version","team","sprite_sha256"):
                    self.assertEqual(row[field],by_key5[key][field])
            for path,raw in more.items():
                if path=="PBS/trainers_sinnoh_f10b.txt":continue
                if path.startswith("Data/Map") and path.endswith(".rxdata") and path!="Data/MapInfos.rxdata":
                    old=read_marshal(raw,"F10B4_OLD");new=read_marshal(final5[path],"F10B5_NEW")
                    before=old.attrs.pop("@events");after=new.attrs.pop("@events")
                    self.assertEqual(serialize(old,connection.EVENT_CLASSES),serialize(new,connection.EVENT_CLASSES))
                    for eid,event in before.items():
                        self.assertEqual(serialize(event,connection.EVENT_CLASSES),serialize(after[eid],connection.EVENT_CLASSES))
                else:self.assertEqual(final5[path],raw)
            self.assertEqual(exp.qa_teleport.build(final5,f08c_ids,f08c_components),entries)
            self.assertFalse(report5["native_verified"])
            self.assertFalse(report5["water_enabled"])
            for key,row in by_key5.items():
                if key not in by_key:self.assertIn(row["access_witness"]["kind"],("QA_EXISTING_ARRIVAL","EXISTING_STATIC_PORTAL","EXISTING_CONTINUOUS_EDGE"))
            self.assertNotIn("F10B_79_33",by_key5)
            self.assertNotIn("F10B_80_1",by_key5)
            report5["species_and_types_validation"]="REFERENCE_FIXTURE_NOT_LOCAL_DATABASE"
            print("SINNOH_F10B5_TRAINER_REPORT "+json.dumps(report5,sort_keys=True),flush=True)
            print("SINNOH_REAL_F10B5_131_MAPS_7_REMAINING_ACCESS_WITNESSES_AUDITED_OK",flush=True)
            final6,report6,plugin6=f10b.build(baseline,f08c_ids,masks,f08c_components,source,types|pair_types|{"CRUSHGIRL"},species|pair_species,set(),overworlds=Path(ow),revision=6)
            by_key6={row["key"]:row for row in report6["accepted"]}
            self.assertTrue(set(by_key5)<=set(by_key6))
            self.assertEqual(set(by_key6)-set(by_key5),{"F10B_79_35"})
            kath=by_key6["F10B_79_35"]
            self.assertEqual(kath["position"],[57,12])
            self.assertEqual(kath["sprite_provenance"],"PROJECT_AUTHORED_BIRDWATCHER_NOT_DONOR")
            self.assertEqual(kath["access_witness"]["kind"],"EXISTING_CONTINUOUS_EDGE")
            self.assertEqual(report6["f10b6_authored_sprites"],1)
            for key,row in by_key5.items():
                for field in ("event_id","map_id","position","type","name","version","team","sprite_sha256"):
                    self.assertEqual(row[field],by_key6[key][field])
            for path,raw in final5.items():
                if path=="PBS/trainers_sinnoh_f10b.txt":continue
                if path.startswith("Data/Map") and path.endswith(".rxdata") and path!="Data/MapInfos.rxdata":
                    old=read_marshal(raw,"F10B5_OLD");new=read_marshal(final6[path],"F10B6_NEW")
                    before=old.attrs.pop("@events");after=new.attrs.pop("@events")
                    self.assertEqual(serialize(old,connection.EVENT_CLASSES),serialize(new,connection.EVENT_CLASSES))
                    for eid,event in before.items():
                        self.assertEqual(serialize(event,connection.EVENT_CLASSES),serialize(after[eid],connection.EVENT_CLASSES))
                else:self.assertEqual(final6[path],raw)
            self.assertEqual(exp.qa_teleport.build(final6,f08c_ids,f08c_components),entries)
            self.assertFalse(report6["native_verified"])
            self.assertFalse(report6["water_enabled"])
            report6["species_and_types_validation"]="REFERENCE_FIXTURE_NOT_LOCAL_DATABASE"
            print("SINNOH_F10B6_TRAINER_REPORT "+json.dumps(report6,sort_keys=True),flush=True)
            print("SINNOH_REAL_F10B6_131_MAPS_KATH_AUTHORED_ART_BASELINE_PRESERVED_OK",flush=True)
            import sinnoh_f10b7_field_audit as f10b7
            snapshot=dict(final6)
            gate=f10b7.audit(final6,f08c_ids,f08c_components,source,ROOT)
            self.assertEqual(final6,snapshot)
            self.assertEqual(gate["pending_candidates"],6)
            self.assertEqual(gate["literal_inventory"]["source_events"],2124)
            self.assertEqual({r["name"] for r in gate["rows"]},{"Austin","Kevin","Helen","Louis","Alexander","Wyatt"})
            self.assertFalse(gate["field_gates_enabled"])
            self.assertFalse(gate["native_verified"])
            self.assertEqual(gate["new_trainers"],0)
            self.assertFalse(any(r["installed"] or r["historical_gate_proven"] for r in gate["rows"]))
            self.assertEqual(exp.qa_teleport.build(final6,f08c_ids,f08c_components),entries)
            print("SINNOH_F10B7_FIELD_GATE_REPORT "+json.dumps(gate,sort_keys=True),flush=True)
            print("SINNOH_REAL_F10B7_131_MAPS_6_PENDING_FIELD_GATES_INERT_AUDITED_OK",flush=True)
            final8,report8,plugin8=f10b.build(baseline,f08c_ids,masks,f08c_components,source,types|pair_types|{"CRUSHGIRL"},species|pair_species,set(),overworlds=Path(ow),revision=8)
            by_key8={row["key"]:row for row in report8["accepted"]}
            self.assertTrue(set(by_key6)<=set(by_key8))
            self.assertTrue((set(by_key8)-set(by_key6))<={"F10B_42_32","F10B_42_33","F10B_79_32"})
            self.assertEqual(len(report8["f10b8_origin_report"]),4)
            self.assertFalse(report8["f10b8_field_gates_enabled"])
            for key,row in by_key6.items():
                for field in ("event_id","map_id","position","type","name","version","team","sprite_sha256"):
                    self.assertEqual(row[field],by_key8[key][field])
            for path,raw in final6.items():
                if path=="PBS/trainers_sinnoh_f10b.txt":continue
                if path.startswith("Data/Map") and path.endswith(".rxdata") and path!="Data/MapInfos.rxdata":
                    old=read_marshal(raw,"F10B6_OLD");new=read_marshal(final8[path],"F10B8_NEW")
                    before=old.attrs.pop("@events");after=new.attrs.pop("@events")
                    self.assertEqual(serialize(old,connection.EVENT_CLASSES),serialize(new,connection.EVENT_CLASSES))
                    for eid,event in before.items():
                        self.assertEqual(serialize(event,connection.EVENT_CLASSES),serialize(after[eid],connection.EVENT_CLASSES))
                else:self.assertEqual(final8[path],raw)
            self.assertEqual(exp.qa_teleport.build(final8,f08c_ids,f08c_components),entries)
            self.assertFalse(report8["native_verified"])
            self.assertFalse(report8["water_enabled"])
            report8["species_and_types_validation"]="REFERENCE_FIXTURE_NOT_LOCAL_DATABASE"
            print("SINNOH_F10B8_TRAINER_REPORT "+json.dumps(report8,sort_keys=True),flush=True)
            print("SINNOH_REAL_F10B8_131_MAPS_NAMED_ORIGIN_ACCESS_BASELINE_PRESERVED_OK",flush=True)
            import sinnoh_f10c_npcs as f10c
            finalc,reportc,pluginc=f10c.build(final8,f08c_ids,masks,f08c_components,source,root=ROOT)
            self.assertEqual(reportc["source_candidates"],4)
            self.assertEqual(reportc["new_npcs"],len(reportc["accepted"]))
            self.assertEqual(len(reportc["accepted"])+len(reportc["rejected"]),4)
            self.assertTrue({(r["source_id"],r["source_event_id"]) for r in reportc["accepted"]}<=set(f10c.SPECS))
            self.assertFalse(reportc["native_verified"])
            self.assertFalse(reportc["source_dialogue_copied"])
            self.assertFalse(reportc["source_scripts_executed"])
            for path,raw in final8.items():
                if path.startswith("Data/Map") and path.endswith(".rxdata") and path!="Data/MapInfos.rxdata":
                    old=read_marshal(raw,"F10B8_OLD");new=read_marshal(finalc[path],"F10C_NEW")
                    before=old.attrs.pop("@events");after=new.attrs.pop("@events")
                    self.assertEqual(serialize(old,connection.EVENT_CLASSES),serialize(new,connection.EVENT_CLASSES))
                    for eid,event in before.items():
                        self.assertEqual(serialize(event,connection.EVENT_CLASSES),serialize(after[eid],connection.EVENT_CLASSES))
                else:self.assertEqual(finalc[path],raw)
            self.assertEqual(exp.qa_teleport.build(finalc,f08c_ids,f08c_components),entries)
            for row in reportc["accepted"]:
                self.assertGreaterEqual(row["event_id"],1000)
                self.assertEqual(row["dialogue_language"],"pt-BR")
                self.assertIn(row["key"].encode("ascii"),pluginc)
            print("SINNOH_F10C_NPC_REPORT "+json.dumps(reportc,sort_keys=True),flush=True)
            print("SINNOH_REAL_F10C_131_MAPS_4_DIALOGUE_CANDIDATES_BASELINE_PRESERVED_OK",flush=True)
            finalc2,reportc2,pluginc2=f10c.build(final8,f08c_ids,masks,f08c_components,source,root=ROOT,revision=2)
            self.assertTrue({r["key"] for r in reportc["accepted"]}<={r["key"] for r in reportc2["accepted"]})
            for path,raw in finalc.items():
                if path.startswith("Data/Map") and path.endswith(".rxdata") and path!="Data/MapInfos.rxdata":
                    old=read_marshal(raw,"F10C1_OLD");new=read_marshal(finalc2[path],"F10C2_NEW")
                    before=old.attrs.pop("@events");after=new.attrs.pop("@events")
                    self.assertEqual(serialize(old,connection.EVENT_CLASSES),serialize(new,connection.EVENT_CLASSES))
                    for eid,event in before.items():
                        self.assertEqual(serialize(event,connection.EVENT_CLASSES),serialize(after[eid],connection.EVENT_CLASSES))
                else:self.assertEqual(finalc2[path],raw)
            self.assertEqual(exp.qa_teleport.build(finalc2,f08c_ids,f08c_components),entries)
            print("SINNOH_F10C2_NPC_REPORT "+json.dumps(reportc2,sort_keys=True),flush=True)
            import sinnoh_f11a_gym as gym
            gmaps,gids,gcomps,greport,gplugin=gym.build(finalc2,f08c_ids,f08c_components,{2},{"LEADER_ROARK"},{"GEODUDE","ONIX","CRANIDOS"},set(),ROOT,Path(ow))
            self.assertEqual(len(greport["gyms"]),8)
            self.assertEqual({k:gids[k] for k in f08c_ids},f08c_ids)
            self.assertFalse(greport["native_verified"])
            self.assertFalse(greport["hm_award_enabled"])
            self.assertEqual(greport["gym_rooms_added"],greport["gym_leaders_added"])
            self.assertIn(greport["gym_rooms_added"],(0,1))
            self.assertEqual(len(gids),131+greport["gym_rooms_added"])
            for path,raw in finalc2.items():
                if path in ("Data/MapInfos.rxdata","Data/Tilesets.rxdata","PBS/map_metadata.txt"):continue
                if path=="Data/Map%03d.rxdata"%f08c_ids[gym.CITY]:
                    old=read_marshal(raw,"F11A_OLD");new=read_marshal(gmaps[path],"F11A_NEW")
                    before=old.attrs.pop("@events");after=new.attrs.pop("@events")
                    self.assertEqual(serialize(old,connection.EVENT_CLASSES),serialize(new,connection.EVENT_CLASSES))
                    for eid,event in before.items():
                        self.assertEqual(serialize(event,connection.EVENT_CLASSES),serialize(after[eid],connection.EVENT_CLASSES))
                else:self.assertEqual(gmaps[path],raw)
            new_entries=exp.qa_teleport.build(gmaps,gids,gcomps)
            self.assertEqual([r for r in new_entries if r[0]!=gym.SYMBOL],[r for r in entries if r[0]!=gym.SYMBOL])
            if greport["gym_rooms_added"]:
                self.assertEqual(greport["new_portals"],2)
                self.assertIn(b"BlueSinnohF11A",gplugin)
                self.assertIn("PBS/trainers_sinnoh_f11a.txt",gmaps)
            else:self.assertIn("blocker",greport)
            greport["species_and_types_validation"]="REFERENCE_FIXTURE_NOT_LOCAL_DATABASE"
            print("SINNOH_F11A_GYM_REPORT "+json.dumps(greport,sort_keys=True),flush=True)
            print("SINNOH_REAL_F11A_ROARK_GYM_BASELINE_131_MAPS_PRESERVED_OK",flush=True)
            g2maps,g2ids,g2comps,g2report,g2plugin=gym.build(finalc2,f08c_ids,f08c_components,{2},{"LEADER_ROARK"},{"GEODUDE","ONIX","CRANIDOS"},set(),ROOT,Path(ow),allow_authored=True)
            self.assertEqual(g2report["gym_rooms_added"],1,g2report)
            self.assertEqual(g2report["sprite_provenance"],"PROJECT_AUTHORED_LEADER_NOT_DONOR")
            self.assertEqual(len(g2ids),132)
            self.assertEqual({k:g2ids[k] for k in f08c_ids},f08c_ids)
            self.assertEqual(g2report["new_portals"],2)
            g2report["species_and_types_validation"]="REFERENCE_FIXTURE_NOT_LOCAL_DATABASE"
            print("SINNOH_F11A2_GYM_REPORT "+json.dumps(g2report,sort_keys=True),flush=True)
            gb,gbids,gbcomps,gbreport,gbplugin=gym.build(g2maps,g2ids,g2comps,{2},{"LEADER_GARDENIA"},{"TURTWIG","CHERRIM","ROSERADE"},set(),ROOT,Path(ow),leader="Gardenia",allow_authored=True)
            self.assertEqual(gbreport["gym_rooms_added"],1,gbreport)
            self.assertEqual(len(gbids),133)
            self.assertEqual({k:gbids[k] for k in g2ids},g2ids)
            self.assertEqual(gbreport["new_portals"],2)
            self.assertFalse(gbreport["native_verified"])
            self.assertFalse(gbreport["hm_award_enabled"])
            for previous,current,city_symbol,oldids in ((finalc2,g2maps,gym.CITY,f08c_ids),(g2maps,gb,gym.GARDENIA_CITY,g2ids)):
                for path,raw in previous.items():
                    if path in ("Data/MapInfos.rxdata","Data/Tilesets.rxdata","PBS/map_metadata.txt"):continue
                    if path=="Data/Map%03d.rxdata"%oldids[city_symbol]:
                        old=read_marshal(raw,"F11B_OLD");new=read_marshal(current[path],"F11B_NEW")
                        before=old.attrs.pop("@events");after=new.attrs.pop("@events")
                        self.assertEqual(serialize(old,connection.EVENT_CLASSES),serialize(new,connection.EVENT_CLASSES))
                        for eid,event in before.items():
                            self.assertEqual(serialize(event,connection.EVENT_CLASSES),serialize(after[eid],connection.EVENT_CLASSES))
                    else:self.assertEqual(current[path],raw)
            self.assertEqual([r for r in exp.qa_teleport.build(gb,gbids,gbcomps) if r[0] not in (gym.SYMBOL,gym.GARDENIA_SYMBOL)],[r for r in entries if r[0] not in (gym.SYMBOL,gym.GARDENIA_SYMBOL)])
            self.assertIn(b"BlueSinnohF11B",gbplugin)
            gbreport["species_and_types_validation"]="REFERENCE_FIXTURE_NOT_LOCAL_DATABASE"
            print("SINNOH_F11B_GYM_REPORT "+json.dumps(gbreport,sort_keys=True),flush=True)
            print("SINNOH_REAL_F11B_ROARK_GARDENIA_133_MAPS_BASELINE_PRESERVED_OK",flush=True)
            gc,gcids,gccomps,gcreport,gcplugin=gym.build(gb,gbids,gbcomps,{2},{"LEADER_FANTINA"},{"DUSKULL","HAUNTER","MISMAGIUS"},set(),ROOT,Path(ow),leader="Fantina",allow_authored=True)
            self.assertEqual(gcreport["gym_rooms_added"],1,gcreport)
            self.assertEqual(len(gcids),134)
            self.assertEqual({k:gcids[k] for k in gbids},gbids)
            self.assertEqual(gcreport["new_portals"],2)
            self.assertFalse(gcreport["native_verified"])
            self.assertFalse(gcreport["hm_award_enabled"])
            for path,raw in gb.items():
                if path in ("Data/MapInfos.rxdata","Data/Tilesets.rxdata","PBS/map_metadata.txt"):continue
                if path=="Data/Map%03d.rxdata"%gbids[gym.FANTINA_CITY]:
                    old=read_marshal(raw,"F11C_OLD");new=read_marshal(gc[path],"F11C_NEW")
                    before=old.attrs.pop("@events");after=new.attrs.pop("@events")
                    self.assertEqual(serialize(old,connection.EVENT_CLASSES),serialize(new,connection.EVENT_CLASSES))
                    for eid,event in before.items():
                        self.assertEqual(serialize(event,connection.EVENT_CLASSES),serialize(after[eid],connection.EVENT_CLASSES))
                else:self.assertEqual(gc[path],raw)
            self.assertEqual([r for r in exp.qa_teleport.build(gc,gcids,gccomps) if r[0]!=gym.FANTINA_SYMBOL],[r for r in exp.qa_teleport.build(gb,gbids,gbcomps) if r[0]!=gym.FANTINA_SYMBOL])
            self.assertIn(b"BlueSinnohF11C",gcplugin)
            self.assertIn("PBS/trainers_sinnoh_f11c.txt",gc)
            gcreport["species_and_types_validation"]="REFERENCE_FIXTURE_NOT_LOCAL_DATABASE"
            print("SINNOH_F11C_GYM_REPORT "+json.dumps(gcreport,sort_keys=True),flush=True)
            print("SINNOH_REAL_F11C_ROARK_GARDENIA_FANTINA_134_MAPS_BASELINE_PRESERVED_OK",flush=True)
            gd,gdids,gdcomps,gdreport,gdplugin=gym.build(gc,gcids,gccomps,{2},{"LEADER_MAYLENE"},{"MEDITITE","MACHOKE","LUCARIO"},set(),ROOT,Path(ow),leader="Maylene",allow_authored=True)
            self.assertEqual(gdreport["gym_rooms_added"],1,gdreport)
            self.assertEqual(len(gdids),135)
            self.assertEqual({k:gdids[k] for k in gcids},gcids)
            self.assertEqual(gdreport["new_portals"],2)
            self.assertFalse(gdreport["native_verified"])
            self.assertFalse(gdreport["hm_award_enabled"])
            for path,raw in gc.items():
                if path in ("Data/MapInfos.rxdata","Data/Tilesets.rxdata","PBS/map_metadata.txt"):continue
                if path=="Data/Map%03d.rxdata"%gcids[gym.MAYLENE_CITY]:
                    old=read_marshal(raw,"F11D_OLD");new=read_marshal(gd[path],"F11D_NEW")
                    before=old.attrs.pop("@events");after=new.attrs.pop("@events")
                    self.assertEqual(serialize(old,connection.EVENT_CLASSES),serialize(new,connection.EVENT_CLASSES))
                    for eid,event in before.items():
                        self.assertEqual(serialize(event,connection.EVENT_CLASSES),serialize(after[eid],connection.EVENT_CLASSES))
                else:self.assertEqual(gd[path],raw)
            self.assertEqual([r for r in exp.qa_teleport.build(gd,gdids,gdcomps) if r[0]!=gym.MAYLENE_SYMBOL],[r for r in exp.qa_teleport.build(gc,gcids,gccomps) if r[0]!=gym.MAYLENE_SYMBOL])
            self.assertIn(b"BlueSinnohF11D",gdplugin)
            self.assertIn("PBS/trainers_sinnoh_f11d.txt",gd)
            self.assertEqual([r["badge"] for r in gdreport["gyms"] if r["installed"]],["COAL","FOREST","RELIC","COBBLE"])
            gdreport["species_and_types_validation"]="REFERENCE_FIXTURE_NOT_LOCAL_DATABASE"
            print("SINNOH_F11D_GYM_REPORT "+json.dumps(gdreport,sort_keys=True),flush=True)
            print("SINNOH_REAL_F11D_FOUR_GYMS_135_MAPS_BASELINE_PRESERVED_OK",flush=True)
            ge,geids,gecomps,gereport,geplugin=gym.build(gd,gdids,gdcomps,{2},{"LEADER_CRASHER_WAKE"},{"GYARADOS","QUAGSIRE","FLOATZEL"},set(),ROOT,Path(ow),leader="Crasher Wake",allow_authored=True)
            self.assertEqual(gereport["gym_rooms_added"],1,gereport)
            self.assertEqual(len(geids),136)
            self.assertEqual({k:geids[k] for k in gdids},gdids)
            self.assertEqual(gereport["new_portals"],2)
            self.assertFalse(gereport["native_verified"])
            self.assertFalse(gereport["hm_award_enabled"])
            self.assertFalse(gereport["water_enabled"])
            for path,raw in gd.items():
                if path in ("Data/MapInfos.rxdata","Data/Tilesets.rxdata","PBS/map_metadata.txt"):continue
                if path=="Data/Map%03d.rxdata"%gdids[gym.WAKE_CITY]:
                    old=read_marshal(raw,"F11E_OLD");new=read_marshal(ge[path],"F11E_NEW")
                    before=old.attrs.pop("@events");after=new.attrs.pop("@events")
                    self.assertEqual(serialize(old,connection.EVENT_CLASSES),serialize(new,connection.EVENT_CLASSES))
                    for eid,event in before.items():
                        self.assertEqual(serialize(event,connection.EVENT_CLASSES),serialize(after[eid],connection.EVENT_CLASSES))
                else:self.assertEqual(ge[path],raw)
            self.assertEqual([r for r in exp.qa_teleport.build(ge,geids,gecomps) if r[0]!=gym.WAKE_SYMBOL],[r for r in exp.qa_teleport.build(gd,gdids,gdcomps) if r[0]!=gym.WAKE_SYMBOL])
            self.assertIn(b"BlueSinnohF11E",geplugin)
            self.assertIn("PBS/trainers_sinnoh_f11e.txt",ge)
            self.assertIn("Graphics/Characters/SNQA_F11E_CRASHER_WAKE.png",ge)
            self.assertEqual([r["badge"] for r in gereport["gyms"] if r["installed"]],["COAL","FOREST","RELIC","COBBLE","FEN"])
            gereport["species_and_types_validation"]="REFERENCE_FIXTURE_NOT_LOCAL_DATABASE"
            print("SINNOH_F11E_GYM_REPORT "+json.dumps(gereport,sort_keys=True),flush=True)
            print("SINNOH_REAL_F11E_FIVE_GYMS_136_MAPS_BASELINE_PRESERVED_OK",flush=True)
            gf,gfids,gfcomps,gfreport,gfplugin=gym.build(ge,geids,gecomps,{2},{"LEADER_BYRON"},{"MAGNETON","STEELIX","BASTIODON"},set(),ROOT,Path(ow),leader="Byron",allow_authored=True)
            self.assertEqual(gfreport["gym_rooms_added"],1,gfreport)
            self.assertEqual(len(gfids),137)
            self.assertEqual({k:gfids[k] for k in geids},geids)
            self.assertEqual(gfreport["new_portals"],2)
            self.assertFalse(gfreport["native_verified"])
            self.assertFalse(gfreport["hm_award_enabled"])
            self.assertFalse(gfreport["water_enabled"])
            for path,raw in ge.items():
                if path in ("Data/MapInfos.rxdata","Data/Tilesets.rxdata","PBS/map_metadata.txt"):continue
                if path=="Data/Map%03d.rxdata"%geids[gym.BYRON_CITY]:
                    old=read_marshal(raw,"F11F_OLD");new=read_marshal(gf[path],"F11F_NEW")
                    before=old.attrs.pop("@events");after=new.attrs.pop("@events")
                    self.assertEqual(serialize(old,connection.EVENT_CLASSES),serialize(new,connection.EVENT_CLASSES))
                    for eid,event in before.items():
                        self.assertEqual(serialize(event,connection.EVENT_CLASSES),serialize(after[eid],connection.EVENT_CLASSES))
                else:self.assertEqual(gf[path],raw)
            self.assertEqual([r for r in exp.qa_teleport.build(gf,gfids,gfcomps) if r[0]!=gym.BYRON_SYMBOL],[r for r in exp.qa_teleport.build(ge,geids,gecomps) if r[0]!=gym.BYRON_SYMBOL])
            self.assertIn(b"BlueSinnohF11F",gfplugin)
            self.assertIn("PBS/trainers_sinnoh_f11f.txt",gf)
            self.assertIn("Graphics/Characters/SNQA_F11F_BYRON.png",gf)
            self.assertEqual([r["badge"] for r in gfreport["gyms"] if r["installed"]],["COAL","FOREST","RELIC","COBBLE","FEN","MINE"])
            gfreport["species_and_types_validation"]="REFERENCE_FIXTURE_NOT_LOCAL_DATABASE"
            print("SINNOH_F11F_GYM_REPORT "+json.dumps(gfreport,sort_keys=True),flush=True)
            print("SINNOH_REAL_F11F_SIX_GYMS_137_MAPS_BASELINE_PRESERVED_OK",flush=True)
            gg,ggids,ggcomps,ggreport,ggplugin=gym.build(gf,gfids,gfcomps,{2},{"LEADER_CANDICE"},{"SNEASEL","PILOSWINE","ABOMASNOW","FROSLASS"},set(),ROOT,Path(ow),leader="Candice",allow_authored=True)
            self.assertEqual(ggreport["gym_rooms_added"],1,ggreport)
            self.assertEqual(len(ggids),138)
            self.assertEqual({k:ggids[k] for k in gfids},gfids)
            self.assertEqual(ggreport["new_portals"],2)
            self.assertFalse(ggreport["native_verified"])
            self.assertFalse(ggreport["hm_award_enabled"])
            self.assertFalse(ggreport["water_enabled"])
            for path,raw in gf.items():
                if path in ("Data/MapInfos.rxdata","Data/Tilesets.rxdata","PBS/map_metadata.txt"):continue
                if path=="Data/Map%03d.rxdata"%gfids[gym.CANDICE_CITY]:
                    old=read_marshal(raw,"F11G_OLD");new=read_marshal(gg[path],"F11G_NEW")
                    before=old.attrs.pop("@events");after=new.attrs.pop("@events")
                    self.assertEqual(serialize(old,connection.EVENT_CLASSES),serialize(new,connection.EVENT_CLASSES))
                    for eid,event in before.items():
                        self.assertEqual(serialize(event,connection.EVENT_CLASSES),serialize(after[eid],connection.EVENT_CLASSES))
                else:self.assertEqual(gg[path],raw)
            self.assertEqual([r for r in exp.qa_teleport.build(gg,ggids,ggcomps) if r[0]!=gym.CANDICE_SYMBOL],[r for r in exp.qa_teleport.build(gf,gfids,gfcomps) if r[0]!=gym.CANDICE_SYMBOL])
            self.assertIn(b"BlueSinnohF11G",ggplugin)
            self.assertIn("PBS/trainers_sinnoh_f11g.txt",gg)
            self.assertIn("Graphics/Characters/SNQA_F11G_CANDICE.png",gg)
            self.assertEqual([r["badge"] for r in ggreport["gyms"] if r["installed"]],["COAL","FOREST","RELIC","COBBLE","FEN","MINE","ICICLE"])
            ggreport["species_and_types_validation"]="REFERENCE_FIXTURE_NOT_LOCAL_DATABASE"
            print("SINNOH_F11G_GYM_REPORT "+json.dumps(ggreport,sort_keys=True),flush=True)
            print("SINNOH_REAL_F11G_SEVEN_GYMS_138_MAPS_BASELINE_PRESERVED_OK",flush=True)
            gh,ghids,ghcomps,ghreport,ghplugin=gym.build(gg,ggids,ggcomps,{2},{"LEADER_VOLKNER"},{"JOLTEON","RAICHU","LUXRAY","ELECTIVIRE"},set(),ROOT,Path(ow),leader="Volkner",allow_authored=True)
            self.assertEqual(ghreport["gym_rooms_added"],1,ghreport)
            self.assertEqual(len(ghids),139)
            self.assertEqual({k:ghids[k] for k in ggids},ggids)
            self.assertEqual(ghreport["new_portals"],2)
            self.assertFalse(ghreport["native_verified"])
            self.assertFalse(ghreport["hm_award_enabled"])
            self.assertFalse(ghreport["water_enabled"])
            for path,raw in gg.items():
                if path in ("Data/MapInfos.rxdata","Data/Tilesets.rxdata","PBS/map_metadata.txt"):continue
                if path=="Data/Map%03d.rxdata"%ggids[gym.VOLKNER_CITY]:
                    old=read_marshal(raw,"F11H_OLD");new=read_marshal(gh[path],"F11H_NEW")
                    before=old.attrs.pop("@events");after=new.attrs.pop("@events")
                    self.assertEqual(serialize(old,connection.EVENT_CLASSES),serialize(new,connection.EVENT_CLASSES))
                    for eid,event in before.items():
                        self.assertEqual(serialize(event,connection.EVENT_CLASSES),serialize(after[eid],connection.EVENT_CLASSES))
                else:self.assertEqual(gh[path],raw)
            self.assertEqual([r for r in exp.qa_teleport.build(gh,ghids,ghcomps) if r[0]!=gym.VOLKNER_SYMBOL],[r for r in exp.qa_teleport.build(gg,ggids,ggcomps) if r[0]!=gym.VOLKNER_SYMBOL])
            self.assertIn(b"BlueSinnohF11H",ghplugin)
            self.assertIn("PBS/trainers_sinnoh_f11h.txt",gh)
            self.assertIn("Graphics/Characters/SNQA_F11H_VOLKNER.png",gh)
            self.assertEqual([r["badge"] for r in ghreport["gyms"] if r["installed"]],["COAL","FOREST","RELIC","COBBLE","FEN","MINE","ICICLE","BEACON"])
            ghreport["species_and_types_validation"]="REFERENCE_FIXTURE_NOT_LOCAL_DATABASE"
            print("SINNOH_F11H_GYM_REPORT "+json.dumps(ghreport,sort_keys=True),flush=True)
            print("SINNOH_REAL_F11H_EIGHT_GYMS_139_MAPS_BASELINE_PRESERVED_OK",flush=True)
            import sinnoh_f12a_story_audit as story_audit
            report=story_audit.audit(gh,ghids,Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"]),ROOT)
            self.assertEqual(report["baseline_maps"],139)
            self.assertEqual(len(report["story_checkpoints"]),14)
            self.assertEqual(len(report["hm_contracts"]),8)
            self.assertEqual(report["native_bindings"],0)
            self.assertEqual(report["items_granted"],0)
            self.assertTrue(report["baseline_preserved"])
            self.assertFalse(report["native_verified"])
            print("SINNOH_F12A_STORY_SOURCE_REPORT "+json.dumps(report,sort_keys=True),flush=True)
            print("SINNOH_REAL_F12A_STORY_SOURCE_CANDIDATES_139_MAPS_BASELINE_PRESERVED_OK",flush=True)
            import sinnoh_f12b2_windworks_evidence as wind_evidence
            evidence=wind_evidence.audit(gh,ghids,Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"]),ROOT)
            self.assertEqual(len(evidence["windworks_events"]),5)
            self.assertEqual(evidence["native_bindings"],0)
            self.assertEqual(evidence["new_portals"],0)
            self.assertEqual(evidence["items_granted"],0)
            self.assertTrue(evidence["baseline_preserved"])
            print("SINNOH_F12B2_WINDWORKS_EVIDENCE_REPORT "+json.dumps(evidence,sort_keys=True),flush=True)
            print("SINNOH_REAL_F12B2_FIVE_EVENTS_ACCESS_PBS_AUDITED_OK",flush=True)
            import sinnoh_f12b3_windworks_preflight as wind_preflight
            gate=wind_preflight.assess(evidence,ghids)
            self.assertEqual(gate["status"],"WINDWORKS_BLOCKED")
            self.assertEqual(gate["source_events_reviewed"],5)
            self.assertFalse(gate["runtime_install_enabled"])
            self.assertEqual(gate["new_maps"],0)
            self.assertEqual(gate["new_portals"],0)
            self.assertEqual(gate["items_granted"],0)
            print("SINNOH_F12B3_WINDWORKS_INSTALLER_PREFLIGHT_REPORT "+json.dumps(gate,sort_keys=True),flush=True)
            print("SINNOH_REAL_F12B3_WINDWORKS_GATE_139_BASELINE_PRESERVED_OK",flush=True)
            import sinnoh_f12b4_windworks_access as access
            wo,wi,wc,wr=access.append(gh,ghids,ghcomps,Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"]),{2},ROOT)
            self.assertEqual(wr["new_portals"],0)
            self.assertEqual(wr["items_granted"],0)
            self.assertFalse(wr["native_verified"])
            if wr["runtime_install_enabled"]:
                self.assertEqual(len(wi),140)
                self.assertEqual(wi[access.SYMBOL],581)
                self.assertIn(wr["new_seams"],(0,1))
                if wr["new_seams"]:
                    self.assertTrue(wr["shared_lanes"])
                else:
                    self.assertEqual(wr["status"],"WINDWORKS_QA_TELEPORT_ONLY")
                    self.assertTrue(wr["seam_blocker"])
                self.assertEqual({k:wi[k] for k in ghids},ghids)
                old_links=read_marshal(gh["Data/map_connections.dat"],"F12B4_OLD")
                new_links=read_marshal(wo["Data/map_connections.dat"],"F12B4_NEW")
                self.assertEqual(new_links[:len(old_links)],old_links)
                self.assertEqual(len(new_links),len(old_links)+wr["new_seams"])
                for mid in ghids.values():
                    self.assertEqual(wo["Data/Map%03d.rxdata"%mid],gh["Data/Map%03d.rxdata"%mid])
                print("SINNOH_REAL_F12B5_WINDWORKS_140_MAPS_QA_EXPLORATION_PREPARED_OK",flush=True)
            else:
                self.assertEqual(wi,ghids)
                self.assertEqual(wo,gh)
                self.assertEqual(wr["new_seams"],0)
                print("SINNOH_REAL_F12B4_ACCESS_BLOCKED_139_BASELINE_PRESERVED_OK",flush=True)
            print("SINNOH_F12B4_WINDWORKS_ACCESS_REPORT "+json.dumps(wr,sort_keys=True),flush=True)
            import sinnoh_f12b5_authored_quest as quest
            pickup=quest.pickup_candidates(Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"]))
            self.assertEqual([row["event_id"] for row in pickup],[2,3,4,5])
            self.assertTrue(all(not row["grant_enabled"] for row in pickup))
            print("SINNOH_F12B5_PICKUP_IDENTITY_REPORT "+json.dumps(pickup,sort_keys=True),flush=True)
            if wr["runtime_install_enabled"]:
                import sinnoh_f12c_eterna_audit as eterna_audit
                er=eterna_audit.audit(wo,wi,Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"]))
                self.assertEqual(er["source_maps_scanned"],238)
                self.assertTrue(er["baseline_preserved"])
                self.assertEqual(er["new_maps"],0)
                self.assertEqual(er["items_granted"],0)
                self.assertFalse(er["native_verified"])
                print("SINNOH_F12C_ETERNA_SOURCE_REPORT "+json.dumps(er,sort_keys=True),flush=True)
                print("SINNOH_REAL_F12C_238_SOURCE_MAPS_AUDITED_140_BASELINE_PRESERVED_OK",flush=True)
                import sinnoh_f12c2_eterna_preview as eterna_preview
                delta,pr=eterna_preview.preview(wo,wi,wc,{2},er,ROOT)
                self.assertFalse(pr["runtime_install_enabled"])
                self.assertFalse(pr["native_verified"])
                if delta:
                    self.assertEqual(pr["maps_after"],144)
                    self.assertEqual(len(pr["rooms"]),4)
                    self.assertEqual(len(pr["preview_links"]),7)
                    self.assertTrue(pr["baseline_preserved"])
                    self.assertTrue(all("Data/Map%03d.rxdata"%n not in delta for n in wi.values()))
                    print("SINNOH_REAL_F12C2_144_MAP_PREVIEW_140_BASELINE_PRESERVED_OK",flush=True)
                else:
                    self.assertEqual(pr["maps_after"],140)
                    print("SINNOH_REAL_F12C2_PREVIEW_BLOCKED_140_BASELINE_PRESERVED_OK",flush=True)
                print("SINNOH_F12C2_ETERNA_PREVIEW_REPORT "+json.dumps(pr,sort_keys=True),flush=True)
                import sinnoh_f12c3_jupiter_candidate as jupiter
                anchor=jupiter.entrance_source(Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"]))
                self.assertEqual(anchor["source_position"],[14,15])
                self.assertFalse(anchor["binding_approved"])
                print("SINNOH_F12C3_ENTRY_SOURCE_REPORT "+json.dumps(anchor,sort_keys=True),flush=True)
                qdelta,jr,jplugin=jupiter.build(wo,wi,delta,pr,{"GALACTIC_GRUNT","GALACTIC_ADMIN"},
                    {"ZUBAT","STUNKY","GLAMEOW","SKUNTANK"},{"BICYCLE"},set(),ROOT)
                self.assertFalse(jr["runtime_install_enabled"])
                self.assertEqual(jr["items_granted"],0)
                if delta:
                    self.assertEqual(jr["status"],"AUTHORED_QUEST_CANDIDATE")
                    self.assertEqual(jr["battle_candidates"],4)
                    self.assertEqual(jr["new_events"],6)
                    self.assertIn(b"BlueRegions.field_access",jplugin)
                    self.assertIn(b"TrainerBattle.start_core",jplugin)
                    self.assertIn(b"BlueSinnohF12C3",jplugin)
                    print("SINNOH_REAL_F12C3_AUTHORED_QUEST_FIXTURE_CANDIDATE_OK",flush=True)
                    import sinnoh_f12c4_install as activation
                    with patch.object(activation.quest,"local_preview",return_value=(qdelta,jr,jplugin)), patch.object(activation.trainers,"catalogue",return_value={"HM01"}):
                        installed,expanded,expanded_comps,ir,ip=activation.append(wo,wi,wc,delta,pr,Path("fixture"),ROOT,{"candidate_runtime_handlers":5})
                    self.assertEqual(ir["status"],"F12C4_INSTALL_PREPARED")
                    self.assertEqual(len(expanded),144)
                    self.assertEqual(len(set(expanded.values())),144)
                    self.assertTrue(all(expanded[k]==v for k,v in wi.items()))
                    self.assertEqual(installed["Data/map_connections.dat"],wo["Data/map_connections.dat"])
                    city=pr["city_entry_candidate"]["map_id"]
                    self.assertTrue(all(installed["Data/Map%03d.rxdata"%mid]==wo["Data/Map%03d.rxdata"%mid] for mid in wi.values() if mid!=city))
                    self.assertEqual(activation.tp.build(installed,wi,expanded_comps,ROOT),activation.tp.build(wo,wi,wc,ROOT))
                    self.assertEqual(ir["new_portals"],8)
                    self.assertFalse(ir["native_verified"])
                    self.assertIn(b"record_sinnoh_hm",ip)
                    ir["catalog_provenance"]="REFERENCE_FIXTURE_NOT_LOCAL_DATABASE"
                    print("SINNOH_F12C4_INSTALL_FIXTURE_REPORT "+json.dumps(ir,sort_keys=True),flush=True)
                    print("SINNOH_REAL_F12C4_144_MAP_INSTALL_FIXTURE_140_BASELINE_PRESERVED_OK",flush=True)
                    import sinnoh_f12d_pastoria_preview as pastoria
                    dr=pastoria.audit(installed,expanded,Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"]))
                    self.assertEqual(dr["status"],"F12D1_SOURCE_AUDITED")
                    self.assertEqual(len(dr["maps"]),3)
                    self.assertTrue(dr["baseline_preserved"])
                    print("SINNOH_F12D1_PASTORIA_SOURCE_REPORT "+json.dumps(dr,sort_keys=True),flush=True)
                    print("SINNOH_REAL_F12D1_144_BASELINE_SOURCE_AUDITED_OK",flush=True)
                    pd,dp=pastoria.preview(installed,expanded,expanded_comps,ROOT)
                    self.assertTrue(dp["baseline_preserved"])
                    self.assertFalse(dp["runtime_install_enabled"])
                    self.assertFalse(dp["native_verified"])
                    self.assertEqual(dp["new_portals"],0)
                    self.assertEqual(dp["new_seams"],0)
                    if pd:
                        self.assertEqual(dp["status"],"F12D2_EVENT_PREVIEW")
                        self.assertEqual(len(dp["placements"]),3)
                        self.assertEqual(len(pd),3)
                        print("SINNOH_REAL_F12D2_144_MAP_CHASE_PREVIEW_OK",flush=True)
                    else:
                        self.assertEqual(dp["status"],"F12D2_BLOCKED")
                        self.assertTrue(dp["reason"].startswith("no_safe_walkable_chase_witness:"))
                        print("SINNOH_REAL_F12D2_CHASE_BLOCKED_BASELINE_PRESERVED_OK",flush=True)
                    print("SINNOH_F12D2_CHASE_PREVIEW_REPORT "+json.dumps(dp,sort_keys=True),flush=True)
                    import sinnoh_f12d_runtime as chase
                    chased,cr,cp=chase.prepare(installed,expanded,expanded_comps,{"GALACTIC_GRUNT"},{"CROAGUNK"},set(),ROOT,Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"]))
                    self.assertFalse(cr["native_verified"])
                    for pair in cr["source_seams"]["pairs"]:
                        if "axis_evidence" in pair:
                            self.assertEqual(pair["aligned_axis_count"],len(pair["axis_evidence"]))
                            self.assertEqual(pair["shared_walkable_lanes"],[row["axis"] for row in pair["axis_evidence"] if row["eligible"]])
                            self.assertTrue(set(pair["local_spawn_shared_lanes"])<=set(pair["shared_walkable_lanes"]))
                            self.assertTrue(set(pair["shared_walkable_lanes"])<=set(pair["source_walkable_lanes"]) & set(pair["qa_walkable_lanes"]))
                    print("SINNOH_F12D_SOURCE_SEAM_REPORT "+json.dumps(cr["source_seams"],sort_keys=True),flush=True)
                    ar=cr["authored_corridor"]
                    self.assertLessEqual(ar["changed_cells"],36 if ar.get("dry_border_link_used") else 32)
                    if ar.get("dry_border_link_used"):
                        self.assertEqual(ar["north_axis"],56)
                        self.assertEqual(ar["applied_edit_budget"],36)
                        self.assertTrue(ar["search_diagnostics"]["dry_border_link"]["source_verified"])
                        self.assertTrue({tuple(e["position"]) for e in ar["edits"] if e["map_id"]==expanded["SINNOH_ROUTE_213"] and e["position"][1]==0}<={(85,0),(86,0),(87,0)})
                    self.assertEqual(ar["changed_cells"],len(ar["edits"]))
                    for edit in ar["edits"]:
                        self.assertIn(edit["map_id"],(expanded["SINNOH_ROUTE_213"],expanded["SINNOH_VALOR_LAKEFRONT"]))
                        self.assertIn(15,edit["before_masks"])
                        self.assertTrue(all(t==0 for t in edit["before_tags"]+edit["after_tags"]))
                        self.assertTrue(all(m==0 for m in edit["after_masks"]))
                    print("SINNOH_F12D_AUTHORED_CORRIDOR_REPORT "+json.dumps(ar,sort_keys=True),flush=True)
                    if cr["runtime_install_enabled"]:
                        self.assertEqual(cr["status"],"F12D_RUNTIME_PREPARED")
                        self.assertEqual(cr["new_events"],3)
                        self.assertEqual(len(set(chased)-set(installed)),2)
                        self.assertEqual(chased["Data/MapInfos.rxdata"],installed["Data/MapInfos.rxdata"])
                        before=chase.seams.pv.parse_connections(installed["PBS/map_connections.txt"])
                        after=chase.seams.pv.parse_connections(chased["PBS/map_connections.txt"])
                        self.assertEqual(after[:len(before)],before)
                        self.assertEqual(len(after)-len(before),cr["new_seams"])
                        self.assertEqual(cr["new_portals"],0)
                        self.assertIn(b"Pokemon = CROAGUNK,31",chased[chase.PBS])
                        self.assertIn(b"BlueSinnohF12D",cp)
                        print("SINNOH_REAL_F12D2_RUNTIME_FIXTURE_PREPARED_OK",flush=True)
                    else:
                        self.assertEqual(chased,installed)
                        self.assertEqual(cp,b"")
                        self.assertEqual(cr["new_seams"],0)
                        print("SINNOH_REAL_F12D2_RUNTIME_BLOCKED_BASELINE_PRESERVED_OK",flush=True)
                    print("SINNOH_F12D_RUNTIME_FIXTURE_REPORT "+json.dumps(cr,sort_keys=True),flush=True)
                    if cr["runtime_install_enabled"]:
                        import sinnoh_f12d3_secretpotion_audit as potion
                        snapshot=dict(chased)
                        pr=potion.audit(chased,expanded,expanded_comps,cr,Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"]),ROOT)
                        self.assertEqual(pr["status"],"F12D3_SOURCE_GEOMETRY_AUDITED")
                        self.assertEqual(pr["baseline_maps"],144)
                        self.assertEqual(len(pr["maps"]),3)
                        self.assertEqual(pr["items_granted"],0)
                        self.assertFalse(pr["runtime_install_enabled"])
                        self.assertFalse(pr["native_verified"])
                        self.assertEqual(chased,snapshot)
                        print("SINNOH_F12D3_SECRETPOTION_PSYDUCK_REPORT "+json.dumps(pr,sort_keys=True),flush=True)
                        print("SINNOH_REAL_F12D3_SOURCE_GEOMETRY_AUDITED_144_BASELINE_PRESERVED_OK",flush=True)
                        import sinnoh_f12d3_expanded_evidence as follow
                        ext=follow.inspect(chased,expanded,expanded_comps,cr,pr,Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"]),ROOT)
                        self.assertEqual(ext["status"],"F12D3_EXPANDED_EVIDENCE_ONLY")
                        self.assertEqual(ext["source_maps_scanned"],238)
                        self.assertEqual(len(ext["unidentified_groups"]),2)
                        self.assertEqual(chased,snapshot)
                        print("SINNOH_F12D3_EXPANDED_EVIDENCE_REPORT "+json.dumps(ext,sort_keys=True),flush=True)
                        print("SINNOH_REAL_F12D3_EXPANDED_EVIDENCE_144_BASELINE_PRESERVED_OK",flush=True)
                        import sinnoh_f12d3_route210_recovery as recovery
                        candidate,rr=recovery.preview(chased,expanded,expanded_comps,cr,ext,ROOT)
                        self.assertEqual(chased,snapshot)
                        self.assertEqual(rr["new_portals"],0)
                        self.assertFalse(rr["native_verified"])
                        if rr["status"]=="F12D3_ROUTE210_RECOVERY_BLOCKED":
                            self.assertEqual(candidate,chased)
                        else:
                            self.assertTrue(all(rr["reachable_cells"].values()))
                            self.assertEqual(set(candidate),set(chased))
                            self.assertTrue(all(candidate[k]==v for k,v in chased.items() if k not in ("PBS/map_connections.txt","Data/map_connections.dat")))
                        print("SINNOH_F12D3_ROUTE210_RECOVERY_REPORT "+json.dumps(rr,sort_keys=True),flush=True)

                        import sinnoh_f12d3_authored_offset as offset
                        off=offset.inspect(chased,expanded,expanded_comps,cr,ext,Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"]),ROOT)
                        self.assertEqual(off["new_seams"],0)
                        self.assertFalse(off["native_verified"])
                        self.assertEqual(chased,snapshot)
                        print("SINNOH_F12D3_AUTHORED_OFFSET_REPORT "+json.dumps(off,sort_keys=True),flush=True)
                        future=off["future_topology_conflicts"]
                        self.assertEqual(len(future),off["candidate_offsets_reaching_both"])
                        self.assertEqual(len(future),17)
                        self.assertFalse(off["future_activation_allowed"])
                        self.assertTrue(all(any(c["geometric_overlap"] for c in row["competing_sides"]) for row in future))
                        print("SINNOH_F12D3_FUTURE_TOPOLOGY_REPORT "+json.dumps(future,sort_keys=True),flush=True)
                        print("SINNOH_REAL_F12D3_FUTURE_TOPOLOGY_CONFLICTS_AUDITED_OK",flush=True)
                        import sinnoh_f12d3_alternate_route212 as alternate
                        ar=alternate.inspect(chased,expanded,expanded_comps,cr,ext,Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"]),ROOT)
                        self.assertEqual(chased,snapshot)
                        self.assertTrue(ar["baseline_preserved"])
                        self.assertFalse(ar["installed"])
                        self.assertFalse(ar["native_verified"])
                        self.assertEqual(ar["new_portals"],0)
                        print("SINNOH_F12D3_ALTERNATE_ROUTE212_REPORT "+json.dumps(ar,sort_keys=True),flush=True)
                        print("SINNOH_REAL_F12D3_ALTERNATE_ROUTE212_AUDITED_OK",flush=True)
                        import sinnoh_f12d3_gated_alignment as gated
                        linked,gr=gated.prepare(chased,expanded,expanded_comps,cr,ext,off,ROOT)
                        self.assertEqual(chased,snapshot)
                        self.assertEqual(gr["new_portals"],0)
                        self.assertFalse(gr["native_verified"])
                        if gr["status"]=="F12D3_GATED_ALIGNMENT_FIXTURE_PREPARED":
                            self.assertTrue(gr["closed_equals_baseline"])
                            self.assertTrue(all(gr["open_reachable_cells"].values()))
                            print("SINNOH_REAL_F12D3_GATED_ALIGNMENT_FIXTURE_PREPARED_OK",flush=True)
                        else:
                            self.assertEqual(linked,chased)
                        print("SINNOH_F12D3_GATED_ALIGNMENT_REPORT "+json.dumps(gr,sort_keys=True),flush=True)
                        import sinnoh_f12d3_psyduck_barrier as barrier
                        br=barrier.inspect(chased,linked,expanded,expanded_comps,cr,ROOT)
                        self.assertEqual(br["new_events"],0)
                        self.assertFalse(br["native_verified"])
                        self.assertEqual(chased,snapshot)
                        print("SINNOH_F12D3_PSYDUCK_BARRIER_REPORT "+json.dumps(br,sort_keys=True),flush=True)
                        import sinnoh_f12d3_celestic_cut as cut
                        cut_report=cut.inspect(chased,linked,expanded,expanded_comps,cr,ext,ar,ROOT)
                        self.assertEqual(chased,snapshot)
                        self.assertFalse(cut_report["activation_allowed"])
                        self.assertFalse(cut_report["native_verified"])
                        self.assertEqual(cut_report["new_events"],0)
                        print("SINNOH_F12D3_CELESTIC_CUT_REPORT "+json.dumps(cut_report,sort_keys=True),flush=True)
                        print("SINNOH_REAL_F12D3_CELESTIC_CUT_AUDITED_OK",flush=True)
                        import sinnoh_f12d3_dry_recovery as dry
                        dr=dry.inspect(chased,linked,expanded,expanded_comps,cr,ext,ar,Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"]),ROOT)
                        self.assertEqual(chased,snapshot)
                        self.assertFalse(dr["activation_allowed"])
                        self.assertFalse(dr["native_verified"])
                        self.assertEqual(dr["changed_cells_installed"],0)
                        print("SINNOH_F12D3_DRY_RECOVERY_REPORT "+json.dumps(dr,sort_keys=True),flush=True)
                        print("SINNOH_REAL_F12D3_DRY_RECOVERY_AUDITED_OK",flush=True)
                        import sinnoh_f12d3_dry_network as network
                        nr=network.inspect(chased,expanded,expanded_comps,cr,ext,dr,Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"]),ROOT)
                        self.assertEqual(chased,snapshot)
                        self.assertFalse(nr["activation_allowed"])
                        self.assertFalse(nr["native_verified"])
                        self.assertEqual(nr["changed_cells_installed"],0)
                        print("SINNOH_F12D3_DRY_NETWORK_REPORT "+json.dumps(nr,sort_keys=True),flush=True)
                        print("SINNOH_REAL_F12D3_DRY_NETWORK_AUDITED_OK",flush=True)
                        dnr=network.inspect(chased,expanded,expanded_comps,cr,ext,dr,Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"]),ROOT,directional_repair=True)
                        self.assertEqual(chased,snapshot)
                        self.assertFalse(dnr["activation_allowed"])
                        self.assertFalse(dnr["native_verified"])
                        self.assertEqual(dnr["changed_cells_installed"],0)
                        print("SINNOH_F12D3_DIRECTIONAL_NETWORK_REPORT "+json.dumps(dnr,sort_keys=True),flush=True)
                        print("SINNOH_REAL_F12D3_DIRECTIONAL_NETWORK_AUDITED_OK",flush=True)
                        import sinnoh_f12d3_original_network as original_network
                        onr=original_network.inspect(chased,expanded,expanded_comps,cr,ext,Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"]),ROOT)
                        self.assertEqual(chased,snapshot)
                        self.assertFalse(onr["activation_allowed"])
                        self.assertFalse(onr["native_verified"])
                        self.assertEqual(onr["new_portals"],0)
                        print("SINNOH_F12D3_ORIGINAL_NETWORK_REPORT "+json.dumps(onr,sort_keys=True),flush=True)
                        print("SINNOH_REAL_F12D3_ORIGINAL_NETWORK_AUDITED_OK",flush=True)
                        import sinnoh_f12d3_canonical_network as canonical_network
                        cnr=canonical_network.inspect(chased,expanded,expanded_comps,cr,ext,onr,Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"]),ROOT)
                        self.assertEqual(chased,snapshot)
                        self.assertFalse(cnr["activation_allowed"])
                        self.assertFalse(cnr["native_verified"])
                        self.assertEqual(cnr["new_portals"],0)
                        print("SINNOH_F12D3_CANONICAL_NETWORK_REPORT "+json.dumps(cnr,sort_keys=True),flush=True)
                        print("SINNOH_REAL_F12D3_CANONICAL_NETWORK_AUDITED_OK",flush=True)
                        cdr=canonical_network.inspect(chased,expanded,expanded_comps,cr,ext,onr,Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"]),ROOT,directional_repair=True)
                        self.assertEqual(chased,snapshot)
                        self.assertFalse(cdr["activation_allowed"])
                        self.assertFalse(cdr["native_verified"])
                        self.assertEqual(cdr["new_portals"],0)
                        self.assertEqual(cdr["changed_cells_installed"],0)
                        self.assertEqual(len(cdr["exit_costs"]),5)
                        self.assertIn("celestic_frontier",cdr)
                        print("SINNOH_F12D3_CANONICAL_DIRECTIONAL_REPORT "+json.dumps(cdr,sort_keys=True),flush=True)
                        print("SINNOH_REAL_F12D3_CANONICAL_DIRECTIONAL_AUDITED_OK",flush=True)
                        sf=cdr["special_terrain_frontier"]
                        self.assertEqual(sf["status"],"MASK_ONLY_DIAGNOSTIC_NOT_WALK_PROOF")
                        self.assertFalse(sf["activation_allowed"])
                        self.assertFalse(sf["native_verified"])
                        self.assertFalse(sf["installed"])
                        self.assertEqual(sf["changed_cells"],0)
                        self.assertEqual(len(sf["exit_paths"]),5)
                        self.assertEqual(chased,snapshot)
                        print("SINNOH_F12D3_SPECIAL_TERRAIN_FRONTIER_REPORT "+json.dumps(sf,sort_keys=True),flush=True)
                        print("SINNOH_REAL_F12D3_SPECIAL_TERRAIN_FRONTIER_AUDITED_OK",flush=True)
                        rock=canonical_network.inspect(chased,expanded,expanded_comps,cr,ext,onr,Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"]),ROOT,directional_repair=True,rock_repair=True)
                        self.assertEqual(chased,snapshot)
                        self.assertEqual(rock["rock_model"]["accepted"],[[473,57,y] for y in (25,26,27)])
                        self.assertFalse(rock["rock_model"]["local_engine_verified"])
                        self.assertFalse(rock["activation_allowed"])
                        self.assertFalse(rock["native_verified"])
                        self.assertEqual(rock["changed_cells_installed"],0)
                        self.assertEqual(rock["new_portals"],0)
                        self.assertEqual(len(rock["exit_costs"]),5)
                        print("SINNOH_F12D3_ROCK_FRONTIER_NETWORK_REPORT "+json.dumps(rock,sort_keys=True),flush=True)
                        print("SINNOH_REAL_F12D3_ROCK_FRONTIER_NETWORK_AUDITED_OK",flush=True)
                        network=canonical_network.inspect(chased,expanded,expanded_comps,cr,ext,onr,Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"]),ROOT,directional_repair=True,rock_repair=True,rock_network=True)
                        self.assertEqual(chased,snapshot)
                        self.assertEqual(network["rock_network_model"]["original_budget"],32)
                        self.assertGreaterEqual(network["rock_network_model"]["accepted_total"],3)
                        self.assertFalse(network["activation_allowed"])
                        self.assertFalse(network["native_verified"])
                        self.assertEqual(network["changed_cells_installed"],0)
                        self.assertEqual(network["new_portals"],0)
                        self.assertEqual(len(network["exit_costs"]),5)
                        for trial in network["trials"]:
                            self.assertEqual(sum(x["count"] for x in trial["edit_attribution"]),trial["unique_edits"])
                        print("SINNOH_F12D3_ROCK_COST_NETWORK_REPORT "+json.dumps(network,sort_keys=True),flush=True)
                        print("SINNOH_REAL_F12D3_ROCK_COST_NETWORK_AUDITED_OK",flush=True)
                        import sinnoh_f12d_integrated as integrated
                        payload,story,plugin=integrated.compile_story(chased,expanded,expanded_comps,cr,ext,onr,Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"]),ROOT,{"GALACTIC_ADMIN"},{"GOLBAT","BRONZOR","TOXICROAK","PURUGLY"},{"SECRETPOTION"},set())
                        self.assertEqual(chased,snapshot)
                        self.assertFalse(story["runtime_install_enabled"])
                        self.assertFalse(story["native_verified"])
                        self.assertEqual(story["new_maps"],0)
                        self.assertEqual(story["new_portals"],0)
                        self.assertEqual(set(story["lake_contracts"]),{"VALOR","VERITY","ACUITY"})
                        self.assertIsNone(story["geometry"]["budget"])
                        self.assertTrue(story["mission_prepared"],"F12D3 integrated fixture regression: "+str(story.get("reason")))
                        if story["mission_prepared"]:
                            self.assertEqual(len([k for k in story["locations"] if k.startswith("PSYDUCK_")]),4)
                            self.assertEqual(story["geometry"]["witness"]["fixture_passed"],True)
                            self.assertEqual(len(story["pre_chase_graph_checks"]),3)
                            self.assertEqual(story["geometry_delta_count"],71)
                            self.assertEqual(story["lake_sequence_seed"][0],expanded["SINNOH_CELESTIC_TOWN"])
                            self.assertEqual(set(story["lake_independent_legs"]),set(integrated.ORDER))
                            self.assertEqual(set(story["lake_local_previews"]),set(integrated.ORDER))
                            self.assertEqual(story["valor_rock_reference_cells"],204)
                            self.assertIn(story["valor_rock_threshold_cells"],(0,1))
                            self.assertEqual(story["lake_payloads"],list(integrated.ORDER[:len(story["lake_payloads"])]))
                            if story["lake_payloads"]:
                                self.assertTrue(integrated.complete_lake_sequence(story["lake_sequence_checks"]))
                            self.assertIn("CYNTHIA",story["locations"])
                            self.assertTrue(payload and plugin)
                        else:
                            self.assertFalse(payload or plugin)
                        print("SINNOH_F12D_INTEGRATED_GAMEPLAY_REPORT "+json.dumps(story,sort_keys=True),flush=True)
                        print("SINNOH_REAL_F12D_INTEGRATED_GAMEPLAY_CHECKED_OK",flush=True)
                        print("SINNOH_REAL_F12D3_GATED_ALIGNMENT_EVIDENCE_PRESERVED_OK",flush=True)
                        print("SINNOH_REAL_F12D3_ROUTE210_RECOVERY_EVIDENCE_PRESERVED_OK",flush=True)
                    else:
                        print("SINNOH_REAL_F12D3_BLOCKED_REQUIRES_F12D2",flush=True)
                jr["catalog_provenance"]="REFERENCE_FIXTURE_NOT_LOCAL_DATABASE"
                print("SINNOH_F12C3_QUEST_CANDIDATE_REPORT "+json.dumps(jr,sort_keys=True),flush=True)
            qo,qr,qp=quest.build(wo,wi,wc,{"GALACTIC_GRUNT","GALACTIC_ADMIN"},{"GLAMEOW","STUNKY","ZUBAT","PURUGLY"},{"WORKSKEY"},set(),ROOT)
            qr["catalog_provenance"]="REFERENCE_FIXTURE_NOT_LOCAL_DATABASE"
            self.assertFalse(qr["native_verified"])
            self.assertEqual(qr["items_granted"],0)
            if qr["new_events"]:
                self.assertEqual(qr["new_events"],5)
                self.assertTrue(qr["existing_map_content_preserved"])
                self.assertEqual(qr["new_portals"],0)
                self.assertEqual(qo["Data/map_connections.dat"],wo["Data/map_connections.dat"])
                self.assertIn(b"BlueSinnohF12B5",qp)
                print("SINNOH_REAL_F12B5_AUTHORED_FIVE_EVENTS_FIXTURE_PREPARED_OK",flush=True)
            else:
                self.assertEqual(qo,wo)
                self.assertEqual(qp,b"")
                print("SINNOH_REAL_F12B5_AUTHORED_QUEST_BLOCKED_BASELINE_PRESERVED_OK",flush=True)
            print("SINNOH_F12B5_AUTHORED_QUEST_REPORT "+json.dumps(qr,sort_keys=True),flush=True)
            import sinnoh_f12b_windworks as windworks
            preview=windworks.preview(gh,ghids,ghcomps,Path(os.environ["BLUE_SINNOH_PRIVATE_SOURCE"]),{2},ROOT,report)
            self.assertEqual(preview["preview_maps"],140)
            self.assertEqual(preview["baseline_maps"],139)
            self.assertEqual(preview["new_portals"],0)
            self.assertEqual(preview["native_bindings"],0)
            self.assertEqual(preview["items_granted"],0)
            self.assertFalse(preview["runtime_install_enabled"])
            self.assertTrue(preview["baseline_preserved"])
            print("SINNOH_F12B_WINDWORKS_PREVIEW_REPORT "+json.dumps(preview,sort_keys=True),flush=True)
            print("SINNOH_REAL_F12B_WINDWORKS_140_MAP_PREVIEW_139_BASELINE_PRESERVED_OK",flush=True)

















        print("SINNOH_REAL_10_MAPS_4_WALK_SEAMS_2_VISUAL_2_PORTALS_32_EVENTS_OK",flush=True)

    @unittest.skipUnless(shutil.which("ruby"),"Requires Ruby runtime")
    def test_new_profile_dialogue_selects_both_characters_and_names_once(self):
        script=r'''
load ARGV[0]
require "tmpdir"
module BlueSinnohExperimental; TOKEN = "012345abcdef"; end
module GameData
  module PlayerMetadata
    def self.try_get(id); [9,10].include?(id) ? Object.new : nil; end
  end
end
Player = Struct.new(:character_ID,:name)
Global = Struct.new(:blue_regions)
class GamePlayer
  attr_accessor :transparent
  def refresh_charset; @refreshed = true; end
  def refreshed?; @refreshed; end
end
def _INTL(text,*args); text; end
def pbMessage(text,*args)
  return nil if args.empty?
  raise "wrong selection options" unless args[0] == ["Lucas","Dawn"]
  $asked += 1
  $choice
end
def pbChangePlayer(id); $player.character_ID = id; end
module Settings; MAX_PLAYER_NAME_SIZE=12; end
def pbEnterPlayerName(prompt,min,max)
  raise "wrong name limits" unless min==1 && max==12
  $name_failure ? (raise "native name entry failed") : ($cancel_name ? "" : "Teste Sinnoh")
end
def pbTrainerName(name); $named += 1; $player.name = name; end
[0,1].each do |choice|
  $choice=choice; $asked=0; $named=0
  $PokemonGlobal=Global.new({"version"=>1,"initial"=>"SINNOH","current"=>"SINNOH"})
  $player=Player.new(1,"Red"); $game_player=GamePlayer.new
  raise "failed profile" unless BlueSinnohPilot.setup_profile
  raise "wrong character" unless $player.character_ID==9+choice
  raise "wrong name" unless $player.name=="Teste Sinnoh"
  raise "missing refresh" unless $game_player.refreshed? && $game_player.transparent==false
  raise "profile repeated" unless BlueSinnohPilot.setup_profile && $asked==1 && $named==1
  raise "gate missing" if BlueSinnohPilot.lake_entry_allowed?
  BlueSinnohPilot.mother
  raise "gate bypass" if BlueSinnohPilot.lake_entry_allowed?
  BlueSinnohPilot.barry_intro
  raise "gate did not open" unless BlueSinnohPilot.lake_entry_allowed?
end

$choice=0; $asked=0; $named=0
$PokemonGlobal=Global.new({"version"=>1,"initial"=>"SINNOH","current"=>"SINNOH"})
$player=Player.new(1,"Red"); $game_player=GamePlayer.new
$name_failure=true
Dir.mktmpdir do |tmp|
  qa=File.join(tmp,"game-sinnoh-experimental-012345abcdef")
  Dir.mkdir(qa)
  Dir.chdir(qa) do
    File.write("sinnoh-experimental-qa.json","{}")
    raise "exception escaped" if BlueSinnohPilot.setup_profile
    raise "failure marked complete" if $PokemonGlobal.blue_regions["sinnoh_profile_complete"]
    log=File.read("sinnoh-profile-error.txt")
    raise "missing real error context" unless log.include?("SINNOH_PROFILE_STAGE=name_entry") &&
      log.include?("native name entry failed")
  end
end
$name_failure=false; $cancel_name=true
raise "cancel advanced" if BlueSinnohPilot.setup_profile
raise "cancel marked complete" if $PokemonGlobal.blue_regions["sinnoh_profile_complete"]
$cancel_name=false
raise "retry failed" unless BlueSinnohPilot.setup_profile
raise "retry name missing" unless $player.name=="Teste Sinnoh" && $named==1
$PokemonGlobal=Global.new({"version"=>1,"initial"=>"KANTO","current"=>"KANTO"})
raise "foreign save accepted" if BlueSinnohPilot.setup_profile
raise "foreign save changed" if $PokemonGlobal.blue_regions.key?("sinnoh_profile_complete")
puts "SINNOH_PROFILE_2_CHOICES_NAME_AND_GATE_OK"
puts "SINNOH_PROFILE_NATIVE_FAILURE_CANCEL_RETRY_OK"
'''
        proc=subprocess.run([shutil.which("ruby"),"-e",script,str(ROOT/"scripts/regions/SinnohPilot.rb")],
                            text=True,capture_output=True,timeout=30)
        self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
        self.assertIn("SINNOH_PROFILE_2_CHOICES_NAME_AND_GATE_OK",proc.stdout)
        self.assertIn("SINNOH_PROFILE_NATIVE_FAILURE_CANCEL_RETRY_OK",proc.stdout)

    @unittest.skipUnless(shutil.which("ruby"),"Requires Ruby runtime")
    def test_private_new_game_bootstrap_initializes_without_legacy_region_hook(self):
        generated=exp.experiment_plugin([442,10,8],"abc123abc123",True,True,story_profile=True)
        self.assertIn(b"install_fresh_hooks!",generated)
        script=r'''
require "tmpdir"
load ARGV[0]
load ARGV[1]
module BlueKantoTitle
  def self.sinnoh_experimental_maps_ready?; true; end
end
module Settings; MAX_PLAYER_NAME_SIZE=12; end
Player = Struct.new(:character_ID,:name)
class GamePlayer
  attr_accessor :transparent
  def refresh_charset; end
end
def _INTL(text,*args); text; end
def pbMessage(text,*args); args.empty? ? nil : 1; end
def pbChangePlayer(id); $player.character_ID=id; end
def pbEnterPlayerName(*args); "Sinnoh"; end
def pbTrainerName(name); $player.name=name; end
class Meta
  attr_accessor :blue_regions
end
class OldMeta; end
SystemData = Struct.new(:start_map_id,:start_x,:start_y)
$data_system=SystemData.new(1,0,0)
module SaveData
  def self.load_new_game_values
    $PokemonGlobal = $use_old ? OldMeta.new : Meta.new
    $PokemonGlobal.blue_regions = BlueSinnohExperimental.state_template("DECADES") if $default
    :values
  end
end
module Game
  def self.start_new
    SaveData.load_new_game_values
    raise "map factory before regional initialization" unless $PokemonGlobal.blue_regions["current"]=="SINNOH"
    raise "wrong start" unless $data_system.start_map_id==442
    :native_new_game
  end
  def self.load
    $PokemonGlobal = Meta.new
    $PokemonGlobal.blue_regions = {"version"=>1,"current"=>"KANTO"}
  end
end
Dir.mktmpdir do |tmp|
  qa=File.join(tmp,"game-sinnoh-experimental-abc123abc123")
  Dir.mkdir(qa)
  Dir.chdir(qa) do
    File.write("sinnoh-experimental-qa.json","{}")
    BlueSinnohExperimental.install_fresh_hooks!
    BlueSinnohExperimental.install_fresh_hooks!
    $PokemonGlobal=Meta.new
    old=$PokemonGlobal
    old.blue_regions={"version"=>1,"current"=>"KANTO"}
    $use_old=true
    raise "native result lost" unless Game.start_new==:native_new_game
    raise "old save changed" unless old.blue_regions["current"]=="KANTO"
    raise "missing Sinnoh state" unless $PokemonGlobal.blue_regions["initial"]=="SINNOH"
    raise "fresh scope leaked" if BlueSinnohExperimental.fresh?
    $player=Player.new(1,"Red"); $game_player=GamePlayer.new
    raise "bedroom profile failed after old-base initialization" unless BlueSinnohPilot.setup_profile
    raise "wrong profile" unless $player.character_ID==10 && $player.name=="Sinnoh"
    $use_old=false; $default=true
    raise "default initial state not replaced" unless Game.start_new==:native_new_game
    raise "default replacement wrong" unless $PokemonGlobal.blue_regions["current"]=="SINNOH"
    Game.load
    raise "load mutated" unless $PokemonGlobal.blue_regions["current"]=="KANTO"
    raise "load activated fresh" if BlueSinnohExperimental.fresh?
    SaveData.load_new_game_values
    raise "out of scope changed" unless $PokemonGlobal.blue_regions["current"]=="DECADES"
  end
end
puts "SINNOH_NATIVE_FRESH_STATE_WITHOUT_LEGACY_HOOK_OK"
'''
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"generated.rb";path.write_bytes(generated)
            proc=subprocess.run([shutil.which("ruby"),"-e",script,str(path),str(ROOT/"scripts/regions/SinnohPilot.rb")],text=True,capture_output=True,timeout=30)
        self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
        self.assertIn("SINNOH_NATIVE_FRESH_STATE_WITHOUT_LEGACY_HOOK_OK",proc.stdout)

    def test_late_fresh_hook_only_in_private_story_bootstrap(self):
        main_source=b"def boot\n    PluginManager.runPlugins\n    Compiler.main\nend\n"
        raw=b"\x04\x08"+exp.dump([[1,exp.RubyString(b"Main"),exp.RubyString(zlib.compress(main_source))]])
        rows=exp.Marshal(exp.patch_bootstrap(raw,"abc123abc123",self.ids,story_profile=True)).read()
        main=zlib.decompress(next(row[2] for row in rows if row[1]==b"Main")).decode()
        self.assertIn("BlueSinnohExperimental.install_fresh_hooks!",main)
        self.assertLess(main.index("PluginManager.runPlugins"),main.index("BlueSinnohExperimental.install_fresh_hooks!"))
        self.assertLess(main.index("BlueSinnohExperimental.install_fresh_hooks!"),main.index("Compiler.main"))

    @unittest.skipUnless(shutil.which("ruby"),"Requires Ruby runtime")
    def test_private_movement_blocks_forest_and_grass_before_starter(self):
        generated=exp.private_visual.movement_plugin({442:[".g#","..."],443:[".."]})
        script=r'''
module BlueSinnohExperimental
  def self.private_copy?; $private; end
end
Map=Struct.new(:map_id)
Player=Struct.new(:party)
Monster=Struct.new(:egg?)
class Factory
  def getFacingTile(dir,event); $facing; end
end
class Game_Player
  attr_reader :moves
  def initialize; @moves=[]; end
  def move_generic(dir,*args); @moves << dir; end
end
def _INTL(text); text; end
def pbMessage(text); $warnings+=1; end
$private=true;$warnings=0
$game_map=Map.new(442);$map_factory=Factory.new
$player=Player.new([])
load ARGV[0]
BlueSinnohSafeMovement.install!
p=Game_Player.new
$facing=[442,1,0];2.times { p.move_generic(6) }
raise "grass allowed or repeated message" unless p.moves.empty? && $warnings==1
$facing=[442,2,0];p.move_generic(6)
raise "forest allowed" unless p.moves.empty?
$facing=[442,0,1];p.move_generic(2)
raise "safe path blocked" unless p.moves==[2]
$facing=[443,0,0];p.move_generic(4)
raise "valid connected map blocked" unless p.moves==[2,4]
$facing=[442,1,0];$player.party=[Monster.new(true)];p.move_generic(6)
raise "egg allowed" unless p.moves==[2,4]
$player.party=[Monster.new(false)];p.move_generic(6)
raise "grass remained blocked after starter" unless p.moves==[2,4,6]
$facing=[442,99,99];p.move_generic(6)
$facing=nil;p.move_generic(6)
$facing=[900,1,1];p.move_generic(6)
raise "invalid seam allowed" unless p.moves==[2,4,6]
$game_map=Map.new(2);p.move_generic(6)
raise "other region changed" unless p.moves==[2,4,6,6]
$game_map=Map.new(442);$private=false;p.move_generic(6)
raise "non-QA changed" unless p.moves==[2,4,6,6,6]
puts "SINNOH_GRASS_AND_FOREST_MOVEMENT_OK"
'''
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"guard.rb";path.write_bytes(generated)
            proc=subprocess.run([shutil.which("ruby"),"-e",script,str(path)],text=True,capture_output=True,timeout=30)
        self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
        self.assertIn("SINNOH_GRASS_AND_FOREST_MOVEMENT_OK",proc.stdout)

    @unittest.skipUnless(shutil.which("ruby"),"Requires Ruby runtime")
    def test_route202_seam_requires_lab_reward(self):
        code=exp.private_visual.movement_plugin({442:[".."],443:[".."]},443)
        script=r'''
module BlueSinnohExperimental
  def self.private_copy?; true; end
end
module BlueSinnohPilot
  def self.route202_allowed?; $reward; end
end
Map=Struct.new(:map_id)
Player=Struct.new(:party)
class Factory
  def getFacingTile(*args); $facing; end
end
class Game_Player
  attr_reader :moves
  def initialize; @moves=[]; end
  def move_generic(dir,*args); @moves << dir; end
end
def _INTL(text); text; end
def pbMessage(text); $warnings+=1; end
$game_map=Map.new(442);$map_factory=Factory.new;$player=Player.new([Object.new])
$reward=false;$warnings=0;$facing=[443,0,0]
load ARGV[0]
BlueSinnohSafeMovement.install!
p=Game_Player.new
2.times { p.move_generic(8) }
raise "gate bypassed" unless p.moves.empty? && $warnings==1
$reward=true;p.move_generic(8)
raise "gate not released" unless p.moves==[8]
$reward=false;$game_map.map_id=443;$facing=[442,0,0];p.move_generic(2)
raise "return blocked" unless p.moves==[8,2]
'''
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"guard.rb";path.write_bytes(code)
            proc=subprocess.run([shutil.which("ruby"),"-e",script,str(path)],capture_output=True,text=True,timeout=30)
        self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)

    @unittest.skipUnless(shutil.which("ruby"),"Requires Ruby runtime")
    def test_route_trainers_require_lab_and_record_only_wins(self):
        script=r'''
load ARGV[0]
def _INTL(s,*args); s; end
def pbMessage(*args); end
module BlueSinnohExperimental
  def self.private_copy?; $private; end
end
module BlueKantoTitle
  def self.sinnoh_experimental_barry_compiled?; $compiled; end
end
module GameData
  class Trainer
    def self.get(type,name,version)
      raise "wrong version" unless version==202
      mon={"Tristan"=>:STARLY,"Natalie"=>:BIDOOF,"Logan"=>:BURMY}.fetch(name)
      Struct.new(:pokemon).new([{species:mon}])
    end
  end
end
module TrainerBattle
  def self.start(*args); $calls+=1; $result; end
end
Global=Struct.new(:blue_regions)
Player=Struct.new(:has_pokedex)
flags={"mother_intro"=>true,"barry_intro"=>true,"rowan_briefcase_seen"=>true,"starter_received"=>true,
"starter"=>"TURTWIG","rival_fought"=>true,"pokedex_received"=>true}
state={"version"=>1,"initial"=>"SINNOH","current"=>"SINNOH","sinnoh_pilot"=>flags}
$PokemonGlobal=Global.new(state);$player=Player.new(true)
$private=true;$compiled=true;$calls=0;$result=true
raise "gate bypassed" if BlueSinnohPilot.route_trainer("TRISTAN")
state["sinnoh_lab_supplies"]=true
$compiled=false
raise "uncompiled battle" if BlueSinnohPilot.route_trainer("TRISTAN")
$compiled=true;$result=false
raise "loss counted" if BlueSinnohPilot.route_trainer("TRISTAN")
raise "loss persisted" if state["sinnoh_route202_victories"]
$result=true
%w[TRISTAN NATALIE LOGAN].each { |key| raise "battle failed" unless BlueSinnohPilot.route_trainer(key) }
raise "wrong victories" unless state["sinnoh_route202_victories"]==%w[TRISTAN NATALIE LOGAN]
$PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
raise "repeat dialog failed" unless BlueSinnohPilot.route_trainer("TRISTAN")
raise "duplicate battle" unless $calls==4
'''
        proc=subprocess.run([shutil.which("ruby"),"-e",script,str(ROOT/"scripts/regions/SinnohPilot.rb")],capture_output=True,text=True,timeout=30)
        self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)

    def test_f04_component_prefers_safe_arrival_over_largest_grass_area(self):
        w,h=12,10
        cells=[0]*(w*h*3)
        for y in range(1,9):
            for x in range(1,6):
                cells[y*w+x]=2
        for y in range(2,7):
            for x in range(8,11):
                cells[y*w+x]=1
        self.assertEqual(len(exp.city_expansion.component(cells,w,h,[0,0,0],[0,0,2])),15)
        with self.assertRaisesRegex(ValueError,"NO_SAFE_WALKABLE_COMPONENT"):
            exp.city_expansion.component(cells,w,h,[0,0,0],[0,2,2])

    def test_f05_terrain_diagnostics_distinguishes_blocked_and_special_tiles(self):
        w,h=5,5
        cells=[0]*(w*h*3)
        for y in range(1,4):
            for x in range(1,4):
                cells[y*w+x]=1
        cells[0]=2
        cells[4]=3
        cells[5]=4
        result=exp.city_expansion.terrain_diagnostics(cells,w,h,[0,0,0,15,0],[0,0,2,0,7])
        self.assertEqual(result["ordinary_ground_cells"],9)
        self.assertEqual(result["ordinary_arrival_candidates"],9)
        self.assertEqual(result["walkable_stacks"],{"0":9,"2":1,"7":1})
        self.assertEqual(result["blocked_stacks"],{"0":1})
        self.assertEqual(result["empty_cells"],13)

    def test_f05_scoped_arrival_policy_keeps_geometry_and_rejects_unsafe_tiles(self):
        city=exp.city_expansion
        qa=exp.qa_teleport
        w,h=7,7
        cells=[0]*(w*h*3)
        for x in (2,3,4): cells[x]=1
        cells[1]=2  # grass
        cells[5]=3  # water
        cells[6]=4  # blocked ordinary tile
        p=[0,0,0,0,15,0]
        tags=[0,0,2,7,0,4]
        original=list(cells)
        narrow="SINNOH_ROUTE_225_SEGMENT_2"
        self.assertEqual(city.component(cells,w,h,p,tags,narrow),{(2,0),(3,0),(4,0)})
        self.assertEqual(cells,original)
        with self.assertRaisesRegex(ValueError,"NO_SAFE_WALKABLE_COMPONENT"):
            city.component(cells,w,h,p,tags,"SINNOH_ROUTE_225")
        cells[3]=0
        with self.assertRaisesRegex(ValueError,"NO_SAFE_WALKABLE_COMPONENT"):
            city.component(cells,w,h,p,tags,narrow)
        cells=[0]*(w*h*3)
        for y in range(1,5):
            for x in range(1,5): cells[y*w+x]=5
        cells[w+1]=3
        cells[2*w+2+w*h]=2  # grass overlay
        cells[3*w+3+w*h]=4  # blocked overlay
        rock="SINNOH_ROUTE_228_SEGMENT_2"
        allowed=qa.arrival_ground(cells,w,h,p,tags,rock)
        self.assertNotIn((1,1),allowed)
        self.assertNotIn((2,2),allowed)
        self.assertNotIn((3,3),allowed)
        self.assertEqual(len(city.component(cells,w,h,p,tags,rock)),13)
        with self.assertRaisesRegex(ValueError,"NO_SAFE_WALKABLE_COMPONENT"):
            city.component(cells,w,h,p,tags,"SINNOH_ROUTE_228")

    def test_f06_rock_arrival_allowlist_and_negative_terrain(self):
        qa=exp.qa_teleport
        city=exp.city_expansion
        natural=exp.natural_expansion
        self.assertEqual(len(qa.F06_ROCK_ARRIVALS),21)
        self.assertTrue(qa.F06_ROCK_ARRIVALS<=natural.NATURAL-natural.OUTDOORS)
        self.assertFalse(qa.F06_ROCK_ARRIVALS&exp.route_expansion.ALL)
        w=h=8
        cells=[0]*(w*h*3)
        for y in range(1,7):
            for x in range(1,7):cells[y*w+x]=1
        # Rock floor allowed; water, ice, grass and a blocked overlay never allowed.
        cells[w+1]=2
        cells[w+2]=3
        cells[w+3]=4
        cells[w+4+w*h]=5
        p=[0,0,0,0,0,15]
        tags=[0,4,7,12,2,0]
        original=list(cells)
        for sym in qa.F06_ROCK_ARRIVALS:
            component=city.component(cells,w,h,p,tags,sym)
            self.assertEqual(len(component),32)
            self.assertTrue({(1,1),(2,1),(3,1),(4,1)}.isdisjoint(component))
        self.assertEqual(cells,original)
        for sym in ("SINNOH_ETERNA_FOREST","SINNOH_ROUTE_228","SINNOH_OREBURGH_MINE",None):
            with self.assertRaisesRegex(ValueError,"NO_SAFE_WALKABLE_COMPONENT"):
                city.component(cells,w,h,p,tags,sym)
        cells=[0]*(w*h*3)
        cells[3*w+3]=1
        with self.assertRaisesRegex(ValueError,"NO_SAFE_WALKABLE_COMPONENT"):
            city.component(cells,w,h,p,tags,"SINNOH_WAYWARD_CAVE")

    def test_f07_source_identity_uses_inventory_trim_only(self):
        city=exp.city_expansion
        row=next(r for r in exp.interior_expansion.rows() if r["source_id"]==148)
        name=row["source_name"].encode("ascii")
        parent=row["parent_id"]
        city.source_identity({"@name":name,"@parent_id":parent},row,"F07")
        city.source_identity({"@name":b" "+name+b"\t ","@parent_id":parent},row,"F07")
        for actual,actual_parent in ((name.lower(),parent),(name+b" altered",parent),
                                     (name.replace(b" ",b"  "),parent),(name,parent+1),
                                     (name+b"\x00",parent)):
            with self.assertRaisesRegex(ValueError,"SOURCE_EXTERIOR_IDENTITY"):
                city.source_identity({"@name":actual,"@parent_id":actual_parent},row,"F07")
        with self.assertRaisesRegex(ValueError,"SOURCE_EXTERIOR_IDENTITY"):
            city.source_identity({"@name":name+b" ","@parent_id":parent},row,"F06")

    def test_f08_graph_and_portal_fail_closed(self):
        c=exp.connection_expansion
        source,directed,reciprocal=c.graph()
        self.assertEqual((len(source),len(directed),len(reciprocal)),(123,145,69))
        page=c.event_page(warp=(555,4,5),touch=True)
        event=c.ruby("RPG::Event",id=1,name=b"test",x=2,y=3,pages=[page])
        self.assertEqual(c.simple_transfer(event),(2,3,555,4,5,2,0))
        page.attrs["@condition"].attrs["@switch1_valid"]=True
        self.assertIsNone(c.simple_transfer(event))
        page.attrs["@condition"].attrs["@switch1_valid"]=False
        page.attrs["@trigger"]=3
        self.assertIsNone(c.simple_transfer(event))
        page.attrs["@trigger"]=1
        page.attrs["@list"][0].attrs["@parameters"][0]=1
        self.assertIsNone(c.simple_transfer(event))
        page.attrs["@list"][0].attrs["@parameters"][0]=0
        page.attrs["@list"].insert(0,c.ruby("RPG::EventCommand",code=355,indent=0,parameters=[b"never run"]))
        self.assertIsNone(c.simple_transfer(event))

    def test_f08_classify_cosmetics_and_action_without_bypassing_conditions(self):
        c=exp.connection_expansion
        page=c.event_page(warp=(555,4,5),touch=False)
        event=c.ruby("RPG::Event",id=1,name=b"test",x=2,y=3,pages=[page])
        ops=page.attrs["@list"]
        ops.insert(0,c.ruby("RPG::EventCommand",code=106,indent=0,parameters=[8]))
        ops.insert(0,c.ruby("RPG::EventCommand",code=250,indent=0,parameters=[c.ruby("RPG::AudioFile",name=b"Door",volume=80,pitch=100)]))
        self.assertEqual(c.classify_transfer(event),((2,3,555,4,5,2,0),"accepted"))
        self.assertEqual(c.event_shape(event)[0]["codes"],[250,106,201,0])
        for code in (101,111,121,122,209,355,655):
            ops.insert(0,c.ruby("RPG::EventCommand",code=code,indent=0,parameters=[]))
            self.assertEqual(c.classify_transfer(event),(None,"unsupported_commands"))
            ops.pop(0)
        page.attrs["@condition"].attrs["@self_switch_valid"]=True
        self.assertEqual(c.classify_transfer(event),(None,"page_conditions"))
        page.attrs["@condition"].attrs["@self_switch_valid"]=False
        event.attrs["@pages"].append(page)
        self.assertEqual(c.classify_transfer(event),(None,"multiple_pages"))

    def test_f08_tone_portal_uses_native_fade_and_rejects_invalid_tone(self):
        import struct
        c=exp.connection_expansion
        page=c.event_page(warp=(555,4,5),touch=True)
        event=c.ruby("RPG::Event",id=1,name=b"test",x=2,y=3,pages=[page])
        tone=c.RubyData("Tone",struct.pack("<4d",-255,-255,-255,0))
        fade_out=c.ruby("RPG::EventCommand",code=223,indent=0,parameters=[tone,8])
        fade_in=c.ruby("RPG::EventCommand",code=223,indent=0,parameters=[c.RubyData("Tone",struct.pack("<4d",0,0,0,0)),8])
        page.attrs["@list"][0].attrs["@parameters"][5]=1
        page.attrs["@list"].insert(0,fade_out)
        page.attrs["@list"].insert(-1,fade_in)
        self.assertEqual(c.classify_transfer(event),((2,3,555,4,5,2,0),"accepted"))
        for bad in (c.RubyData("Color",tone.data),c.RubyData("Tone",b"bad"),c.RubyData("Tone",struct.pack("<4d",float("nan"),0,0,0)),c.RubyData("Tone",struct.pack("<4d",256,0,0,0))):
            fade_out.attrs["@parameters"][0]=bad
            self.assertEqual(c.classify_transfer(event),(None,"unsupported_commands"))
        fade_out.attrs["@parameters"]=[tone,121]
        self.assertEqual(c.classify_transfer(event),(None,"unsupported_commands"))
        fade_out.attrs["@parameters"]=[tone,8]
        page.attrs["@condition"].attrs["@switch1_valid"]=True
        self.assertEqual(c.classify_transfer(event),(None,"page_conditions"))

    def test_f08_reciprocal_door_approach_and_loop_guard(self):
        c=exp.connection_expansion
        # Real Oreburgh pair from job 138799290004: the center exit is
        # blocked at (15,16), its incoming landing is (15,15).
        entry={"source_id":22,"source_event_id":13,"target_source_id":43,
            "from":[443,50,18],"to":[533,15,15],"trigger":1,"approach_witness":None}
        exit={"source_id":43,"source_event_id":4,"target_source_id":22,
            "from":[533,15,16],"to":[443,50,18],"trigger":1}
        self.assertEqual(c.portal_approach(exit,[entry,exit],{(15,15),(15,14)}),((15,15),13))
        self.assertEqual(c.portal_approach(exit,[exit],{(15,15)}),(None,None))
        self.assertEqual(c.portal_approach(exit,[entry,exit],{(15,14)}),(None,None))
        self.assertEqual(c.portal_approach(exit,[entry,{**entry,"source_event_id":14},exit],{(15,15)}),(None,None))
        adjusted={**exit,"from":[533,15,15],"approach_witness":13}
        selected=c.select_portals([entry,adjusted])
        self.assertEqual(len(selected),2)
        self.assertTrue(all(r["trigger"]==0 for r in selected))
        self.assertEqual(c.select_portals([adjusted]),[])
        self.assertEqual(c.select_portals([entry,adjusted,{**entry,"source_event_id":14}]),[])
        self.assertEqual(c.select_portals([{**entry,"source_event_id":14},adjusted]),[])

    def test_f08b_diagonal_corner_requires_unique_walkable_bridge(self):
        c=exp.connection_expansion
        # Original Route 218 gate pair: city (0,23), return (1,22).
        self.assertEqual(c.diagonal_approach((0,23),(1,22),{(1,22),(1,23)}),(1,23))
        self.assertIsNone(c.diagonal_approach((0,23),(1,22),{(1,22),(1,23),(0,22)}))
        self.assertIsNone(c.diagonal_approach((0,23),(1,22),{(1,22)}))
        self.assertIsNone(c.diagonal_approach((0,23),(1,22),{(1,23)}))
        self.assertIsNone(c.diagonal_approach((0,23),(2,22),{(2,22),(1,23)}))

    def test_f08c_catalog_already_contains_planned_destinations_and_connected_ground(self):
        c=exp.f08c_expansion
        rows=exp.qa_teleport.catalog()
        self.assertEqual({r["symbol"] for r in rows}&c.EXTERIORS,c.EXTERIORS)
        self.assertEqual(c.connected_ground({(1,1),(2,1),(3,1),(8,8)},(1,1)),{(1,1),(2,1),(3,1)})
        self.assertEqual(c.connected_ground({(1,1)},(2,1)),set())

    @unittest.skipUnless(shutil.which("ruby"),"Requires Ruby runtime")
    def test_f10b_ruby_persist_only_after_win_and_scale_guard(self):
        source=(ROOT/"scripts/regions/SinnohF10B.rb").read_text("utf-8").replace(
            "__F10B_ROWS__", '[["F10B_42_33",["HIKER","Kevin",5233,469,[["GEODUDE",17]]]]]')
        fixture=r'''
module BlueSinnohExperimental
  def self.private_copy?; $private; end
end
module BlueSinnohPilot
  def self.regional_state; $state; end
  def self.profile_error(*args); raise args.last; end
end
module BlueKantoTitle
  def self.sinnoh_experimental_barry_compiled?; $compiled; end
end
module BlueCampaign
  def self.active?; $scaled; end
end
module GameData
  class Trainer
    def self.get(*args); Struct.new(:pokemon).new([{species: :GEODUDE,level: $level}]); end
  end
end
module TrainerBattle
  def self.start(*args); $calls+=1; $result; end
end
def _INTL(s,*args); s; end
def pbMessage(*args); end
Mon=Struct.new(:hp) { def egg?; false; end }
$player=Struct.new(:party).new([Mon.new(10)])
$game_map=Struct.new(:map_id).new(469)
$private=true;$compiled=true;$scaled=true;$level=17;$calls=0;$result=false;$state={}
load ARGV[0]
key="F10B_42_33"
raise "compile proof" unless BlueSinnohF10B.verify_compiled!
raise "defeat accepted" if BlueSinnohF10B.battle(key)
raise "defeat persisted" if $state.key?("sinnoh_f10b_victories")
$scaled=false;$result=true
raise "unscaled battle" if BlueSinnohF10B.battle(key)
raise "unscaled called" unless $calls==1
$scaled=true;$level=18
raise "wrong compiled team" if BlueSinnohF10B.battle(key)
raise "wrong team called" unless $calls==1
$level=17;$game_map.map_id=468
raise "wrong map" if BlueSinnohF10B.battle(key)
$game_map.map_id=469
raise "win rejected" unless BlueSinnohF10B.battle(key)
raise "not persisted" unless $state["sinnoh_f10b_victories"]==[key]
$state=Marshal.load(Marshal.dump($state))
raise "repeat dialogue rejected" unless BlueSinnohF10B.battle(key)
raise "repeat battle" unless $calls==2
$private=false
raise "outside QA" if BlueSinnohF10B.battle(key)
puts "F10B_RUBY_VICTORY_PERSISTENCE_OK"
'''
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"F10B.rb";path.write_text(source,encoding="utf-8")
            result=subprocess.run(["ruby","-e",fixture,str(path)],capture_output=True,text=True,encoding="utf-8")
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn("F10B_RUBY_VICTORY_PERSISTENCE_OK",result.stdout)

    def test_f10b2_class_art_unique_and_no_fuzzy_match(self):
        import io,zipfile
        import sinnoh_f10b_trainers as f
        from build_johto_events import ruby
        # Synthetic header for controlled dimensions; not a real asset.
        raw=b"\x89PNG\r\n\x1a\n"+struct.pack(">I",13)+b"IHDR"+struct.pack(">II",256,256)+b"\x08\x06\x00\x00\x00"+b"\x00"*4
        def archive(names):
            b=io.BytesIO()
            with zipfile.ZipFile(b,"w") as z:
                for name in names:z.writestr(f.pv.OW_ROOT+name,raw)
            b.seek(0)
            return zipfile.ZipFile(b)
        e=ruby("RPG::Event",pages=[])
        with archive([]) as donor,archive(["NPC_123_Hiker.png","NPC_456_HikerB.png"]) as ow:
            data,provenance,labels=f.resolve_sprite(donor,ow,e,"HIKER")
            self.assertEqual(data,raw)
            self.assertEqual(provenance,"CLASS_EQUIVALENT_DPPt_OVERWORLD")
            self.assertEqual(labels,["NPC_123_Hiker.png"])
        with archive([]) as donor,archive(["NPC_123_Hiker.png","NPC_456_Hiker.png"]) as ow:
            data,provenance,labels=f.resolve_sprite(donor,ow,e,"HIKER")
            self.assertIsNone(data)
            self.assertEqual(len(labels),2)
        with archive([]) as donor,archive(["NPC_123_HikerB.png"]) as ow:
            self.assertIsNone(f.resolve_sprite(donor,ow,e,"HIKER")[0])

    @unittest.skipUnless(shutil.which("ruby"),"Requires Ruby runtime")
    def test_f10b4_double_battle_atomic_victory_and_master_offsets(self):
        source=(ROOT/"scripts/regions/SinnohF10B.rb").read_text("utf-8").replace(
            "__F10B_ROWS__", '[["F10B_42_29",["CAMPER","Anthony",5229,469,[["CHIMCHAR",22]]]],["F10B_42_30",["PICNICKER","Lauren",5230,469,[["PACHIRISU",22]]]]]')
        fixture=r'''
module BlueSinnohExperimental
  def self.private_copy?; $private; end
end
module BlueSinnohPilot
  def self.regional_state; $state; end
  def self.profile_error(*args); raise args.last; end
end
module BlueKantoTitle
  def self.sinnoh_experimental_barry_compiled?; true; end
end
module BlueCampaign
  def self.active?; $scaled; end
  module Teams; end
end
class Battle
  attr_accessor :party2starts
  def initialize
    @opponent=[Struct.new(:party).new([1,2,3]),Struct.new(:party).new([4,5,6])]
    @party2=[1,2,3,4,5,6]
  end
  prepend BlueCampaign::Teams
end
module GameData
  class Trainer
    def self.get(kind,*args)
      Struct.new(:pokemon).new([{species: kind==:CAMPER ? :CHIMCHAR : :PACHIRISU,level:22}])
    end
  end
end
module TrainerBattle
  def self.start_core(*args)
    raise "not double" unless args==[[:CAMPER,"Anthony",5229],[:PICNICKER,"Lauren",5230]]
    $calls+=1
    b=Battle.new
    b.party2starts=[0,1]
    raise "stale offsets" unless b.party2starts==[0,3]
    $outcome
  end
end
def _INTL(s,*args); s; end
def pbMessage(*args); end
Mon=Struct.new(:hp) { def egg?; false; end }
$player=Struct.new(:party).new([Mon.new(10)])
$game_map=Struct.new(:map_id).new(469)
$game_temp=Struct.new(:waiting_trainer,:battle_rules).new(nil,{})
$private=true;$scaled=true;$calls=0;$outcome=2;$state={}
load ARGV[0]
a,b=BlueSinnohF10B::PAIR_KEYS
raise "compile proof" unless BlueSinnohF10B.verify_compiled!
raise "one Pokemon allowed" if BlueSinnohF10B.battle(a)
raise "battle called" unless $calls==0
$player.party << Mon.new(10)
raise "defeat accepted" if BlueSinnohF10B.battle(a)
raise "defeat persisted" if $state.key?("sinnoh_f10b_victories")
$scaled=false
raise "unscaled" if BlueSinnohF10B.battle(a)
$scaled=true;$outcome=1
raise "win rejected" unless BlueSinnohF10B.battle(b)
raise "partial victory" unless $state["sinnoh_f10b_victories"]==[a,b]
$state=Marshal.load(Marshal.dump($state))
raise "repeat dialogue" unless BlueSinnohF10B.battle(a)
raise "repeat battle" unless $calls==2
raise "pair scope leak" if BlueSinnohF10B.pair_active?
battle=Battle.new;battle.party2starts=[0,1]
raise "global offsets modified" unless battle.party2starts==[0,1]
$private=false
raise "outside QA" if BlueSinnohF10B.battle(a)
puts "F10B4_DOUBLE_ATOMIC_VICTORY_OK"
'''
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"F10B.rb";path.write_text(source,encoding="utf-8")
            result=subprocess.run(["ruby","-e",fixture,str(path)],capture_output=True,text=True,encoding="utf-8")
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn("F10B4_DOUBLE_ATOMIC_VICTORY_OK",result.stdout)

    @unittest.skipUnless(shutil.which("ruby"),"Requires Ruby runtime")
    def test_f11b_gardenia_requires_coal_and_confirmed_win(self):
        source=(ROOT/"scripts/regions/SinnohF11B.rb").read_text("utf-8").replace(
            "__F11B_SPEC__", '["LEADER_GARDENIA","Gardenia",11002,581,[["TURTWIG",20],["CHERRIM",20],["ROSERADE",22]]]')
        fixture=r'''
module BlueSinnohExperimental
  def self.private_copy?; true; end
end
module BlueSinnohPilot
  def self.regional_state; $state; end
  def self.profile_error(*args); raise args.last; end
end
module BlueRegions
  def self.valid_sinnoh_badges?(s);s["current"]=="SINNOH" && s["badges"].is_a?(Array);end
  def self.local_achievements(s,r);s["badges"];end
  def self.award(s,r,b);return false if s["badges"].include?(b);s["badges"] << b;true;end
end
module BlueKantoTitle
  def self.sinnoh_experimental_barry_compiled?;true;end
end
module BlueCampaign
  module Teams;end
  def self.active?;true;end
end
class Battle;prepend BlueCampaign::Teams;end
module BlueStory
  def self.regional_first_boss?(a);a.first.trainer_type=="LEADER_GARDENIA";end
end
module BlueSinnohF10B
  def self.valid_team?(s);true;end
end
module TrainerBattle
  def self.start_core(*args);$calls+=1;$outcome;end
end
def _INTL(s);s;end
def pbMessage(s);end
Mon=Struct.new(:hp) {def egg?;false;end}
$player=Struct.new(:party).new([Mon.new(10)])
$game_map=Struct.new(:map_id).new(581)
$game_temp=Struct.new(:waiting_trainer,:battle_rules).new(nil,{})
$state={"current"=>"SINNOH","badges"=>[],"native"=>[false],"hm"=>[]}
$calls=0;$outcome=1
load ARGV[0]
raise "bypass" if BlueSinnohF11B.battle
raise "battle started before COAL" unless $calls==0
$state["badges"] << "COAL"
[2,3,nil].each do |result|
  $outcome=result
  raise "invalid award" if BlueSinnohF11B.battle
end
raise "loss changed badges" unless $state["badges"]==["COAL"]
$outcome=1
raise "win" unless BlueSinnohF11B.battle
raise "badge" unless $state["badges"]==["COAL","FOREST"]
raise "native changed" unless $state["native"]==[false] && $state["hm"].empty?
before=$calls
raise "repeat" unless BlueSinnohF11B.battle
raise "duplicate" unless $calls==before
puts "F11B_COAL_THEN_FOREST_WIN_ONLY_OK"
'''
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"F11B.rb";path.write_text(source,encoding="utf-8")
            result=subprocess.run(["ruby","-e",fixture,str(path)],capture_output=True,text=True,encoding="utf-8")
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn("F11B_COAL_THEN_FOREST_WIN_ONLY_OK",result.stdout)

    @unittest.skipUnless(shutil.which("ruby"),"Requires Ruby runtime")
    def test_f11c_fantina_requires_coal_forest_and_confirmed_win(self):
        source=(ROOT/"scripts/regions/SinnohF11C.rb").read_text("utf-8").replace(
            "__F11C_SPEC__", '["LEADER_FANTINA","Fantina",11003,582,[["DUSKULL",24],["HAUNTER",24],["MISMAGIUS",26]]]')
        fixture=r'''
module BlueSinnohExperimental
  def self.private_copy?; true; end
end
module BlueSinnohPilot
  def self.regional_state; $state; end
  def self.profile_error(*args); raise args.last; end
end
module BlueRegions
  def self.valid_sinnoh_badges?(s);s["current"]=="SINNOH" && s["badges"].is_a?(Array);end
  def self.local_achievements(s,r);s["badges"];end
  def self.award(s,r,b);return false if s["badges"].include?(b);s["badges"] << b;true;end
end
module BlueKantoTitle
  def self.sinnoh_experimental_barry_compiled?;true;end
end
module BlueCampaign
  module Teams;end
  def self.active?;true;end
end
class Battle;prepend BlueCampaign::Teams;end
module BlueStory
  def self.regional_first_boss?(a);a.first.trainer_type=="LEADER_FANTINA";end
end
module BlueSinnohF10B
  def self.valid_team?(s);true;end
end
module TrainerBattle
  def self.start_core(*args);$calls+=1;$outcome;end
end
def _INTL(s);s;end
def pbMessage(s);end
Mon=Struct.new(:hp) {def egg?;false;end}
$player=Struct.new(:party).new([Mon.new(10)])
$game_map=Struct.new(:map_id).new(582)
$game_temp=Struct.new(:waiting_trainer,:battle_rules).new(nil,{})
$state={"current"=>"SINNOH","badges"=>[],"native"=>[false],"hm"=>[]}
$calls=0;$outcome=1
load ARGV[0]
raise "bypass" if BlueSinnohF11C.battle
raise "battle started before COAL" unless $calls==0
$state["badges"] << "COAL"
raise "bypass forest" if BlueSinnohF11C.battle
raise "battle started before FOREST" unless $calls==0
$state["badges"] << "FOREST"
[2,3,nil].each do |result|
  $outcome=result
  raise "invalid award" if BlueSinnohF11C.battle
end
raise "loss changed badges" unless $state["badges"]==["COAL","FOREST"]
$outcome=1
raise "win" unless BlueSinnohF11C.battle
raise "badge" unless $state["badges"]==["COAL","FOREST","RELIC"]
raise "native changed" unless $state["native"]==[false] && $state["hm"].empty?
before=$calls
raise "repeat" unless BlueSinnohF11C.battle
raise "duplicate" unless $calls==before
puts "F11C_COAL_FOREST_THEN_RELIC_WIN_ONLY_OK"
'''
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"F11C.rb";path.write_text(source,encoding="utf-8")
            result=subprocess.run(["ruby","-e",fixture,str(path)],capture_output=True,text=True,encoding="utf-8")
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn("F11C_COAL_FOREST_THEN_RELIC_WIN_ONLY_OK",result.stdout)

    @unittest.skipUnless(shutil.which("ruby"),"Requires Ruby runtime")
    def test_f11d_maylene_requires_coal_forest_relic_and_confirmed_win(self):
        source=(ROOT/"scripts/regions/SinnohF11D.rb").read_text("utf-8").replace(
            "__F11D_SPEC__", '["LEADER_MAYLENE","Maylene",11004,583,[["MEDITITE",28],["MACHOKE",29],["LUCARIO",32]]]')
        fixture=r'''
module BlueSinnohExperimental
  def self.private_copy?; true; end
end
module BlueSinnohPilot
  def self.regional_state; $state; end
  def self.profile_error(*args); raise args.last; end
end
module BlueRegions
  def self.valid_sinnoh_badges?(s);s["current"]=="SINNOH" && s["badges"].is_a?(Array);end
  def self.local_achievements(s,r);s["badges"];end
  def self.award(s,r,b);return false if s["badges"].include?(b);s["badges"] << b;true;end
end
module BlueKantoTitle
  def self.sinnoh_experimental_barry_compiled?;true;end
end
module BlueCampaign
  module Teams;end
  def self.active?;true;end
end
class Battle;prepend BlueCampaign::Teams;end
module BlueStory
  def self.regional_first_boss?(a);a.first.trainer_type=="LEADER_MAYLENE";end
end
module BlueSinnohF10B
  def self.valid_team?(s);true;end
end
module TrainerBattle
  def self.start_core(*args);$calls+=1;$outcome;end
end
def _INTL(s);s;end
def pbMessage(s);end
Mon=Struct.new(:hp) {def egg?;false;end}
$player=Struct.new(:party).new([Mon.new(10)])
$game_map=Struct.new(:map_id).new(583)
$game_temp=Struct.new(:waiting_trainer,:battle_rules).new(nil,{})
$state={"current"=>"SINNOH","badges"=>[],"native"=>[false],"hm"=>[]}
$calls=0;$outcome=1
load ARGV[0]
raise "bypass" if BlueSinnohF11D.battle
raise "battle started before COAL" unless $calls==0
$state["badges"] << "COAL"
raise "bypass forest" if BlueSinnohF11D.battle
raise "battle started before FOREST" unless $calls==0
$state["badges"] << "FOREST"
raise "bypass relic" if BlueSinnohF11D.battle
raise "battle started before RELIC" unless $calls==0
$state["badges"] << "RELIC"
[2,3,nil].each do |result|
  $outcome=result
  raise "invalid award" if BlueSinnohF11D.battle
end
raise "loss changed badges" unless $state["badges"]==["COAL","FOREST","RELIC"]
$outcome=1
raise "win" unless BlueSinnohF11D.battle
raise "badge" unless $state["badges"]==["COAL","FOREST","RELIC","COBBLE"]
raise "native changed" unless $state["native"]==[false] && $state["hm"].empty?
before=$calls
raise "repeat" unless BlueSinnohF11D.battle
raise "duplicate" unless $calls==before
puts "F11D_COAL_FOREST_RELIC_THEN_COBBLE_WIN_ONLY_OK"
'''
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"F11D.rb";path.write_text(source,encoding="utf-8")
            result=subprocess.run(["ruby","-e",fixture,str(path)],capture_output=True,text=True,encoding="utf-8")
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn("F11D_COAL_FOREST_RELIC_THEN_COBBLE_WIN_ONLY_OK",result.stdout)

    @unittest.skipUnless(shutil.which("ruby"),"Requires Ruby runtime")
    def test_f11e_wake_requires_coal_forest_relic_cobble_and_confirmed_win(self):
        source=(ROOT/"scripts/regions/SinnohF11E.rb").read_text("utf-8").replace(
            "__F11E_SPEC__", '["LEADER_CRASHER_WAKE","Crasher Wake",11005,584,[["GYARADOS",33],["QUAGSIRE",34],["FLOATZEL",37]]]')
        fixture=r'''
module BlueSinnohExperimental
  def self.private_copy?; true; end
end
module BlueSinnohPilot
  def self.regional_state; $state; end
  def self.profile_error(*args); raise args.last; end
end
module BlueRegions
  def self.valid_sinnoh_badges?(s);s["current"]=="SINNOH" && s["badges"].is_a?(Array);end
  def self.local_achievements(s,r);s["badges"];end
  def self.award(s,r,b);return false if s["badges"].include?(b);s["badges"] << b;true;end
end
module BlueKantoTitle
  def self.sinnoh_experimental_barry_compiled?;true;end
end
module BlueCampaign
  module Teams;end
  def self.active?;true;end
end
class Battle;prepend BlueCampaign::Teams;end
module BlueStory
  def self.regional_first_boss?(a);a.first.trainer_type=="LEADER_CRASHER_WAKE";end
end
module BlueSinnohF10B
  def self.valid_team?(s);true;end
end
module TrainerBattle
  def self.start_core(*args);$calls+=1;$outcome;end
end
def _INTL(s);s;end
def pbMessage(s);end
Mon=Struct.new(:hp) {def egg?;false;end}
$player=Struct.new(:party).new([Mon.new(10)])
$game_map=Struct.new(:map_id).new(584)
$game_temp=Struct.new(:waiting_trainer,:battle_rules).new(nil,{})
$state={"current"=>"SINNOH","badges"=>[],"native"=>[false],"hm"=>[]}
$calls=0;$outcome=1
load ARGV[0]
raise "bypass" if BlueSinnohF11E.battle
raise "battle started before COAL" unless $calls==0
$state["badges"] << "COAL"
raise "bypass forest" if BlueSinnohF11E.battle
raise "battle started before FOREST" unless $calls==0
$state["badges"] << "FOREST"
raise "bypass relic" if BlueSinnohF11E.battle
raise "battle started before RELIC" unless $calls==0
$state["badges"] << "RELIC"
raise "bypass cobble" if BlueSinnohF11E.battle
raise "battle started before COBBLE" unless $calls==0
$state["badges"] << "COBBLE"
[2,3,nil].each do |result|
  $outcome=result
  raise "invalid award" if BlueSinnohF11E.battle
end
raise "loss changed badges" unless $state["badges"]==["COAL","FOREST","RELIC","COBBLE"]
$outcome=1
raise "win" unless BlueSinnohF11E.battle
raise "badge" unless $state["badges"]==["COAL","FOREST","RELIC","COBBLE","FEN"]
raise "native changed" unless $state["native"]==[false] && $state["hm"].empty?
before=$calls
raise "repeat" unless BlueSinnohF11E.battle
raise "duplicate" unless $calls==before
puts "F11E_FOUR_BADGES_THEN_FEN_WIN_ONLY_OK"
'''
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"F11E.rb";path.write_text(source,encoding="utf-8")
            result=subprocess.run(["ruby","-e",fixture,str(path)],capture_output=True,text=True,encoding="utf-8")
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn("F11E_FOUR_BADGES_THEN_FEN_WIN_ONLY_OK",result.stdout)

    @unittest.skipUnless(shutil.which("ruby"),"Requires Ruby runtime")
    def test_f11f_byron_requires_coal_forest_relic_cobble_fen_and_confirmed_win(self):
        source=(ROOT/"scripts/regions/SinnohF11F.rb").read_text("utf-8").replace(
            "__F11F_SPEC__", '["LEADER_BYRON","Byron",11006,584,[["MAGNETON",37],["STEELIX",38],["BASTIODON",41]]]')
        fixture=r'''
module BlueSinnohExperimental
  def self.private_copy?; true; end
end
module BlueSinnohPilot
  def self.regional_state; $state; end
  def self.profile_error(*args); raise args.last; end
end
module BlueRegions
  def self.valid_sinnoh_badges?(s);s["current"]=="SINNOH" && s["badges"].is_a?(Array);end
  def self.local_achievements(s,r);s["badges"];end
  def self.award(s,r,b);return false if s["badges"].include?(b);s["badges"] << b;true;end
end
module BlueKantoTitle
  def self.sinnoh_experimental_barry_compiled?;true;end
end
module BlueCampaign
  module Teams;end
  def self.active?;true;end
end
class Battle;prepend BlueCampaign::Teams;end
module BlueStory
  def self.regional_first_boss?(a);a.first.trainer_type=="LEADER_BYRON";end
end
module BlueSinnohF10B
  def self.valid_team?(s);true;end
end
module TrainerBattle
  def self.start_core(*args);$calls+=1;$outcome;end
end
def _INTL(s);s;end
def pbMessage(s);end
Mon=Struct.new(:hp) {def egg?;false;end}
$player=Struct.new(:party).new([Mon.new(10)])
$game_map=Struct.new(:map_id).new(584)
$game_temp=Struct.new(:waiting_trainer,:battle_rules).new(nil,{})
$state={"current"=>"SINNOH","badges"=>[],"native"=>[false],"hm"=>[]}
$calls=0;$outcome=1
load ARGV[0]
raise "bypass" if BlueSinnohF11F.battle
raise "battle started before COAL" unless $calls==0
$state["badges"] << "COAL"
raise "bypass forest" if BlueSinnohF11F.battle
raise "battle started before FOREST" unless $calls==0
$state["badges"] << "FOREST"
raise "bypass relic" if BlueSinnohF11F.battle
raise "battle started before RELIC" unless $calls==0
$state["badges"] << "RELIC"
raise "bypass cobble" if BlueSinnohF11F.battle
raise "battle started before COBBLE" unless $calls==0
$state["badges"] << "COBBLE"
raise "bypass fen" if BlueSinnohF11F.battle
raise "battle started before FEN" unless $calls==0
$state["badges"] << "FEN"
[2,3,nil].each do |result|
  $outcome=result
  raise "invalid award" if BlueSinnohF11F.battle
end
raise "loss changed badges" unless $state["badges"]==["COAL","FOREST","RELIC","COBBLE","FEN"]
$outcome=1
raise "win" unless BlueSinnohF11F.battle
raise "badge" unless $state["badges"]==["COAL","FOREST","RELIC","COBBLE","FEN","MINE"]
raise "native changed" unless $state["native"]==[false] && $state["hm"].empty?
before=$calls
raise "repeat" unless BlueSinnohF11F.battle
raise "duplicate" unless $calls==before
puts "F11F_FIVE_BADGES_THEN_MINE_WIN_ONLY_OK"
'''
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"F11F.rb";path.write_text(source,encoding="utf-8")
            result=subprocess.run(["ruby","-e",fixture,str(path)],capture_output=True,text=True,encoding="utf-8")
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn("F11F_FIVE_BADGES_THEN_MINE_WIN_ONLY_OK",result.stdout)

    @unittest.skipUnless(shutil.which("ruby"),"Requires Ruby runtime")
    def test_f11g_candice_requires_coal_forest_relic_cobble_fen_mine_and_confirmed_win(self):
        source=(ROOT/"scripts/regions/SinnohF11G.rb").read_text("utf-8").replace(
            "__F11G_SPEC__", '["LEADER_CANDICE","Candice",11007,584,[["SNEASEL",40],["PILOSWINE",40],["ABOMASNOW",42],["FROSLASS",44]]]')
        fixture=r'''
module BlueSinnohExperimental
  def self.private_copy?; true; end
end
module BlueSinnohPilot
  def self.regional_state; $state; end
  def self.profile_error(*args); raise args.last; end
end
module BlueRegions
  def self.valid_sinnoh_badges?(s);s["current"]=="SINNOH" && s["badges"].is_a?(Array);end
  def self.local_achievements(s,r);s["badges"];end
  def self.award(s,r,b);return false if s["badges"].include?(b);s["badges"] << b;true;end
end
module BlueKantoTitle
  def self.sinnoh_experimental_barry_compiled?;true;end
end
module BlueCampaign
  module Teams;end
  def self.active?;true;end
end
class Battle;prepend BlueCampaign::Teams;end
module BlueStory
  def self.regional_first_boss?(a);a.first.trainer_type=="LEADER_CANDICE";end
end
module BlueSinnohF10B
  def self.valid_team?(s);true;end
end
module TrainerBattle
  def self.start_core(*args);$calls+=1;$outcome;end
end
def _INTL(s);s;end
def pbMessage(s);end
Mon=Struct.new(:hp) {def egg?;false;end}
$player=Struct.new(:party).new([Mon.new(10)])
$game_map=Struct.new(:map_id).new(584)
$game_temp=Struct.new(:waiting_trainer,:battle_rules).new(nil,{})
$state={"current"=>"SINNOH","badges"=>[],"native"=>[false],"hm"=>[]}
$calls=0;$outcome=1
load ARGV[0]
raise "bypass" if BlueSinnohF11G.battle
raise "battle started before COAL" unless $calls==0
$state["badges"] << "COAL"
raise "bypass forest" if BlueSinnohF11G.battle
raise "battle started before FOREST" unless $calls==0
$state["badges"] << "FOREST"
raise "bypass relic" if BlueSinnohF11G.battle
raise "battle started before RELIC" unless $calls==0
$state["badges"] << "RELIC"
raise "bypass cobble" if BlueSinnohF11G.battle
raise "battle started before COBBLE" unless $calls==0
$state["badges"] << "COBBLE"
raise "bypass fen" if BlueSinnohF11G.battle
raise "battle started before FEN" unless $calls==0
$state["badges"] << "FEN"
raise "bypass mine" if BlueSinnohF11G.battle
raise "battle started before MINE" unless $calls==0
$state["badges"] << "MINE"
[2,3,nil].each do |result|
  $outcome=result
  raise "invalid award" if BlueSinnohF11G.battle
end
raise "loss changed badges" unless $state["badges"]==["COAL","FOREST","RELIC","COBBLE","FEN","MINE"]
$outcome=1
raise "win" unless BlueSinnohF11G.battle
raise "badge" unless $state["badges"]==["COAL","FOREST","RELIC","COBBLE","FEN","MINE","ICICLE"]
raise "native changed" unless $state["native"]==[false] && $state["hm"].empty?
before=$calls
raise "repeat" unless BlueSinnohF11G.battle
raise "duplicate" unless $calls==before
puts "F11G_SIX_BADGES_THEN_ICICLE_WIN_ONLY_OK"
'''
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"F11G.rb";path.write_text(source,encoding="utf-8")
            result=subprocess.run(["ruby","-e",fixture,str(path)],capture_output=True,text=True,encoding="utf-8")
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn("F11G_SIX_BADGES_THEN_ICICLE_WIN_ONLY_OK",result.stdout)

    @unittest.skipUnless(shutil.which("ruby"),"Requires Ruby runtime")
    def test_f11h_volkner_requires_coal_forest_relic_cobble_fen_mine_icicle_and_confirmed_win(self):
        source=(ROOT/"scripts/regions/SinnohF11H.rb").read_text("utf-8").replace(
            "__F11H_SPEC__", '["LEADER_VOLKNER","Volkner",11008,584,[["JOLTEON",46],["RAICHU",46],["LUXRAY",48],["ELECTIVIRE",50]]]')
        fixture=r'''
module BlueSinnohExperimental
  def self.private_copy?; true; end
end
module BlueSinnohPilot
  def self.regional_state; $state; end
  def self.profile_error(*args); raise args.last; end
end
module BlueRegions
  def self.valid_sinnoh_badges?(s);s["current"]=="SINNOH" && s["badges"].is_a?(Array);end
  def self.local_achievements(s,r);s["badges"];end
  def self.award(s,r,b);return false if s["badges"].include?(b);s["badges"] << b;true;end
end
module BlueKantoTitle
  def self.sinnoh_experimental_barry_compiled?;true;end
end
module BlueCampaign
  module Teams;end
  def self.active?;true;end
end
class Battle;prepend BlueCampaign::Teams;end
module BlueStory
  def self.regional_first_boss?(a);a.first.trainer_type=="LEADER_VOLKNER";end
end
module BlueSinnohF10B
  def self.valid_team?(s);true;end
end
module TrainerBattle
  def self.start_core(*args);$calls+=1;$outcome;end
end
def _INTL(s);s;end
def pbMessage(s);end
Mon=Struct.new(:hp) {def egg?;false;end}
$player=Struct.new(:party).new([Mon.new(10)])
$game_map=Struct.new(:map_id).new(584)
$game_temp=Struct.new(:waiting_trainer,:battle_rules).new(nil,{})
$state={"current"=>"SINNOH","badges"=>[],"native"=>[false],"hm"=>[]}
$calls=0;$outcome=1
load ARGV[0]
raise "bypass" if BlueSinnohF11H.battle
raise "battle started before COAL" unless $calls==0
$state["badges"] << "COAL"
raise "bypass forest" if BlueSinnohF11H.battle
raise "battle started before FOREST" unless $calls==0
$state["badges"] << "FOREST"
raise "bypass relic" if BlueSinnohF11H.battle
raise "battle started before RELIC" unless $calls==0
$state["badges"] << "RELIC"
raise "bypass cobble" if BlueSinnohF11H.battle
raise "battle started before COBBLE" unless $calls==0
$state["badges"] << "COBBLE"
raise "bypass fen" if BlueSinnohF11H.battle
raise "battle started before FEN" unless $calls==0
$state["badges"] << "FEN"
raise "bypass mine" if BlueSinnohF11H.battle
raise "battle started before MINE" unless $calls==0
$state["badges"] << "MINE"
raise "bypass icicle" if BlueSinnohF11H.battle
raise "battle started before ICICLE" unless $calls==0
$state["badges"] << "ICICLE"
[2,3,nil].each do |result|
  $outcome=result
  raise "invalid award" if BlueSinnohF11H.battle
end
raise "loss changed badges" unless $state["badges"]==["COAL","FOREST","RELIC","COBBLE","FEN","MINE","ICICLE"]
$outcome=1
raise "win" unless BlueSinnohF11H.battle
raise "badge" unless $state["badges"]==["COAL","FOREST","RELIC","COBBLE","FEN","MINE","ICICLE","BEACON"]
raise "native changed" unless $state["native"]==[false] && $state["hm"].empty?
before=$calls
raise "repeat" unless BlueSinnohF11H.battle
raise "duplicate" unless $calls==before
puts "F11H_SEVEN_BADGES_THEN_BEACON_WIN_ONLY_OK"
'''
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"F11H.rb";path.write_text(source,encoding="utf-8")
            result=subprocess.run(["ruby","-e",fixture,str(path)],capture_output=True,text=True,encoding="utf-8")
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn("F11H_SEVEN_BADGES_THEN_BEACON_WIN_ONLY_OK",result.stdout)

    def test_f12a_story_contract_and_inert_marker_detection(self):
        import sinnoh_f12a_story_audit as audit
        from types import SimpleNamespace as Obj
        steps,hms=audit.contract(ROOT)
        self.assertEqual(len(steps),14)
        self.assertEqual(len(hms),8)
        self.assertTrue(all(s["binding"] is None for s in steps+hms))
        cmd=lambda code,*args:Obj(attrs={"@code":code,"@parameters":list(args)})
        event=Obj(attrs={"@name":b"Galactic Mars","@pages":[Obj(attrs={
            "@list":[cmd(101,b"HM03"),cmd(355,b"pbReceiveItem(:HM01)"),
                     cmd(355,b"pbReceiveItem(:HM010)"),cmd(0)]})]})
        row=audit.markers(event)
        self.assertEqual(row["actors"],["GALACTIC","MARS"])
        self.assertEqual(row["item_markers"],["HM01","HM03"])
        self.assertEqual(row["literal_pickup_call_candidates"],["HM01"])
        self.assertNotIn("pbReceiveItem",json.dumps(row))
        with self.assertRaisesRegex(ValueError,"F12A_REQUIRES_F11H_BASELINE"):
            audit.audit({}, {}, Path("unused"),ROOT)

    def test_f12b_windworks_evidence_gate_does_not_grant_items_or_bind_events(self):
        import sinnoh_f12b_windworks as wind
        self.assertEqual(wind.source_row(ROOT)["source_id"],111)
        report={"baseline_maps":139,"baseline_preserved":True,"native_verified":False,"event_candidates":[
            {"source_id":111,"source_sha256":wind.HASH,"qa_map_id":None,"source_event_id":1,
             "actors":["MARS"],"item_markers":["WORKSKEY"],"literal_pickup_call_candidates":["WORKSKEY"]}]}
        result=wind.evidence_gate(report)
        self.assertEqual(result["mars_candidates"],[1])
        self.assertEqual(result["literal_works_key_candidates"],[1])
        self.assertEqual(result["native_bindings"],0)
        self.assertEqual(result["items_granted"],0)
        self.assertEqual(result["story_checkpoints_installed"],0)
        report["event_candidates"][0]["source_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"F12B_SOURCE_EVIDENCE"):
            wind.evidence_gate(report)
        with self.assertRaisesRegex(ValueError,"F12B_REQUIRES_F11H"):
            wind.preview({}, {}, {}, Path("unused"),set(),ROOT)

    def test_f12b2_evidence_only_and_conditional_script_markers(self):
        import sinnoh_f12b2_windworks_evidence as evidence
        from types import SimpleNamespace as Obj
        command=Obj(attrs={"@code":111,"@indent":0,"@parameters":[12,b'pbTrainerBattle(:COMMANDER,"Mars")']})
        item=Obj(attrs={"@code":355,"@indent":0,"@parameters":[b"pbReceiveItem(:WORKS_KEY)"]})
        page=Obj(attrs={"@list":[command,item],"@trigger":0,"@move_type":0})
        event=Obj(attrs={"@name":b"test","@x":1,"@y":2,"@pages":[page]})
        row=evidence.event_evidence(event,5)
        self.assertTrue(row["literal_mars_identity"])
        self.assertEqual(row["script_item_markers"],["WORKSKEY"])
        self.assertFalse(row["binding_approved"])
        self.assertNotIn("pbTrainerBattle",json.dumps(row))
        self.assertNotIn("pbReceiveItem",json.dumps(row))
        with self.assertRaisesRegex(ValueError,"F12B2_BASELINE"):
            evidence.audit({}, {}, Path("unused"),ROOT)

    def test_f12b3_windworks_preflight_blocks_incomplete_and_invalid_evidence(self):
        import sinnoh_f12b3_windworks_preflight as preflight
        from unittest.mock import patch
        ids=dict(zip(sorted(preflight.wind.gym.GYM_SETS[7]),range(442,581)))
        self.assertFalse(preflight.preflight({}, {}, Path("unused"),ROOT)["runtime_install_enabled"])
        self.assertEqual(preflight.assess({},ids)["blockers"],["invalid_evidence_report"])
        report={"status":"EVIDENCE_ONLY","baseline_maps":139,"baseline_preserved":True,"native_verified":False,
                "windworks_events":[{"event_id":i,"binding_approved":False} for i in range(1,6)],
                "nearby_source_maps":[{"source_id":111,"source_sha256":preflight.wind.HASH}],
                "incoming_static_transfers":[{"source_id":94,"event_id":1}],
                "windworks_source_seams":[[94,"E",0,111,"W",0]],
                "mars_literal_candidates":[1],"works_key_script_candidates":[2],
                "source_pbs_files":[{"file":"trainers.txt"}]}
        result=preflight.assess(report,ids)
        self.assertFalse(result["runtime_install_enabled"])
        self.assertEqual(result["blockers"],["reviewed_access_geometry_and_event_implementation_required"])
        self.assertEqual(result["items_granted"],0)
        with patch.object(preflight.evidence,"audit",side_effect=ValueError("unverified")):
            self.assertEqual(preflight.preflight({},ids,Path("unused"),ROOT)["blockers"],["source_audit_failed:ValueError"])

    def test_f12b4_windworks_exact_edge_alignment_and_gate(self):
        import sinnoh_f12b4_windworks_access as access
        self.assertEqual(access.shared_edge({(0,1),(0,2)}, {(31,58),(31,60)},(33,29),(32,88)),[1])
        self.assertEqual(access.shared_edge({(0,1)}, {(31,1)},(33,29),(32,88)),[])
        self.assertEqual(access.component({(0,0),(1,0),(3,0)},(0,0)),{(0,0),(1,0)})
        self.assertEqual(access.append({}, {}, {}, Path("unused"),set(),ROOT)[3]["runtime_install_enabled"],False)

    def test_f12b5_reference_and_exact_pickup_literals(self):
        import sinnoh_f12b5_authored_quest as quest
        self.assertEqual(len(quest.contract(ROOT)),5)
        self.assertEqual(quest.PICKUP.fullmatch(b"pbItemBall(PBItems::POTION)")[1],b"POTION")
        self.assertEqual(quest.PICKUP.fullmatch(b"pbItemBall(42, 2)")[2],b"42")
        self.assertIsNone(quest.PICKUP.fullmatch(b"pbItemBall(:POTION); other()"))
        self.assertEqual(quest.build({}, {}, {}, set(),set(),set(),set(),ROOT)[1]["new_events"],0)

    @unittest.skipUnless(shutil.which("ruby"),"Requires Ruby runtime")
    def test_f12b5_quest_requires_real_wins_local_key_and_scope(self):
        source=(ROOT/"scripts/regions/SinnohF12B5.rb").read_text("utf-8")
        specs={"WINDWORKS_GUARD":["GALACTIC_GRUNT","Grunt",12001,581,[["GLAMEOW",13]]],
               "MEADOW_GRUNT_1":["GALACTIC_GRUNT","Grunt",12002,504,[["STUNKY",13]]],
               "MEADOW_GRUNT_2":["GALACTIC_GRUNT","Grunt",12003,504,[["ZUBAT",11],["ZUBAT",11]]],
               "WORKS_KEY":[None,None,None,504,[]],
               "MARS":["GALACTIC_ADMIN","Mars",12005,581,[["ZUBAT",15],["PURUGLY",17]]]}
        literal="{"+",".join(json.dumps(k)+"=>"+json.dumps(v).replace("null","nil") for k,v in specs.items())+"}"
        source=source.replace("__F12B5_SPECS__",literal).replace("__F12B5_KEY__",'"WORKSKEY"')
        fixture=r'''
module BlueSinnohExperimental
  def self.private_copy?; $private_copy; end
end
module BlueSinnohPilot
  def self.regional_state; $state; end
  def self.profile_error(*args); raise args.last; end
end
module BlueRegions
  def self.valid_sinnoh_badges?(s);s["current"]=="SINNOH";end
end
module BlueRegionTravel
  def self.regional_item?(i); i==:WORKSKEY; end
end
module GameData
  class Item
    def self.try_get(i);i==:WORKSKEY ? new : nil;end
    def is_key_item?;true;end
  end
end
module BlueKantoTitle
  def self.sinnoh_experimental_barry_compiled?;$compiled;end
end
module BlueCampaign
  module Teams;end
  def self.active?;true;end
  def self.boss?(trainer);false;end
end
class Battle;prepend BlueCampaign::Teams;end
module BlueStory
  def self.regional_first_boss?(trainers);false;end
end
module BlueSinnohF10B
  def self.valid_team?(s);true;end
end
Foe=Struct.new(:trainer_type,:name,:version)
module TrainerBattle
  def self.start_core(spec)
    $calls+=1
    if spec[1]=="Mars"
      foe=Foe.new(*spec)
      raise "Mars preservation missing" unless BlueCampaign.boss?(foe) && BlueStory.regional_first_boss?([foe])
      raise "unrelated boss changed" if BlueCampaign.boss?(Foe.new(:OTHER,"Mars",12005))
    end
    $outcome
  end
end
def _INTL(s);s;end
def pbMessage(s);end
class Bag
  attr_reader :grants
  def initialize;@items=[];@grants=0;end
  def has?(i);@items.include?(i);end
  def add(i);return false unless $add_ok;@items<<i;@grants+=1;true;end
end
Mon=Struct.new(:hp) {def egg?;false;end}
$player=Struct.new(:party).new([Mon.new(10)])
$game_map=Struct.new(:map_id).new(581)
$game_temp=Struct.new(:waiting_trainer,:battle_rules).new(nil,{})
$state={"version"=>1,"current"=>"SINNOH","native"=>["untouched"],"sinnoh_ch14"=>[]}
$bag=Bag.new
$private_copy=true;$compiled=true;$outcome=1;$add_ok=true;$calls=0
load ARGV[0]
q=BlueSinnohF12B5
raise "compiled" unless q.verify_compiled!
raise "Mars bypass" if q.interact("MARS")
raise "wrong map" if q.interact("MEADOW_GRUNT_1")
$private_copy=false
raise "outside copy" if q.interact("WINDWORKS_GUARD")
$private_copy=true
$compiled=false
raise "without compiled" if q.interact("WINDWORKS_GUARD")
$compiled=true
[2,3,nil].each do |o|
  $outcome=o
  raise "loss treated as win" if q.interact("WINDWORKS_GUARD")
end
raise "loss mutated" if $state.key?(q::LEDGER)
$outcome=1
raise "guard win" unless q.interact("WINDWORKS_GUARD")
$game_map.map_id=504
raise "key bypass" if q.interact("WORKS_KEY")
raise "grunt 1" unless q.interact("MEADOW_GRUNT_1")
raise "grunt 2" unless q.interact("MEADOW_GRUNT_2")
$add_ok=false
raise "failed key grant" if q.interact("WORKS_KEY")
raise "failed grant mutated" unless $state[q::LEDGER].length==3 && $bag.grants==0
$add_ok=true
raise "key grant" unless q.interact("WORKS_KEY")
raise "repeat key" unless q.interact("WORKS_KEY") && $bag.grants==1
$game_map.map_id=581
$outcome=2
raise "Mars loss" if q.interact("MARS")
raise "loss recorded" unless $state[q::LEDGER].length==4
$outcome=1
raise "Mars win" unless q.interact("MARS")
raise "ledger" unless $state[q::LEDGER]==q::ORDER
before=$calls
raise "repeat battle" unless q.interact("MARS") && $calls==before
raise "boss leaked" if BlueCampaign.boss?(Foe.new(:GALACTIC_ADMIN,"Mars",12005))
raise "other save fields changed" unless $state["native"]==["untouched"] && $state["sinnoh_ch14"]==[]
$state["current"]="KANTO"
raise "cross region" if q.interact("MARS")
puts "F12B5_AUTHORED_QUEST_CONFIRMED_WINS_KEY_SCOPE_OK"
'''
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"F12B5.rb";path.write_text(source,encoding="utf-8")
            result=subprocess.run(["ruby","-e",fixture,str(path)],capture_output=True,text=True,encoding="utf-8")
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn("F12B5_AUTHORED_QUEST_CONFIRMED_WINS_KEY_SCOPE_OK",result.stdout)

    def test_f12c_pickup_local_catalog_read_only(self):
        import sinnoh_f12b5_pickup_catalog as catalog
        rows=[{"event_id":i,"literal_candidates":[{"symbol":k,"quantity":1,"legacy_numeric_id":None}]} for i,k in catalog.EXPECTED.items()]
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            self.assertEqual(catalog.audit(base,rows)["local_catalog_valid_count"],0)
            p=base/"PBS";p.mkdir()
            path=p/"items.txt"
            content="".join("[%s]\nName = %s\nPocket = 1\n%s"%(k,k,"Move = THUNDERBOLT\n" if k=="TM24" else "") for k in catalog.EXPECTED.values())
            path.write_text(content,encoding="utf-8")
            report=catalog.audit(base,rows)
            self.assertEqual(report["local_catalog_valid_count"],4)
            self.assertTrue(all(not x["grant_enabled"] for x in report["items"]))
            self.assertEqual(path.read_text("utf-8"),content)
            (p/"items_extra.txt").write_text("[POTION]\nName = Potion\nPocket = 1\n",encoding="utf-8")
            self.assertEqual(catalog.audit(base,rows)["local_catalog_valid_count"],3)
            path.write_text(content.replace("THUNDERBOLT","TACKLE"),encoding="utf-8")
            self.assertEqual(catalog.audit(base,rows)["local_catalog_valid_count"],2)
            rows[2]["literal_candidates"][0]["quantity"]=2
            self.assertEqual(catalog.audit(base,rows)["local_catalog_valid_count"],1)

    def test_f12c_candidate_classification_no_allocation(self):
        import sinnoh_f12c_eterna_audit as audit
        rows=[{"source_id":90,"name":"Eterna City","parent_id":0},{"source_id":119,"name":"Eterna City","parent_id":90},{"source_id":5,"name":"MAP005","parent_id":0},{"source_id":8,"name":"Galactic Building","parent_id":0}]
        self.assertEqual(audit.classify(rows),([8],[5],[90,119]))
        with self.assertRaisesRegex(ValueError,"F12C_REQUIRES_140_BASELINE"):
            audit.audit({}, {}, Path("unused"))

    def test_f12c2_four_layouts_gate_and_collision_guards(self):
        import sinnoh_f12c2_eterna_preview as p
        self.assertEqual(len(p.SYMBOLS),4)
        for floor in range(1,5):
            ground=p.layout(floor)
            self.assertGreater(len(ground),150)
            self.assertEqual(p.access.component(ground,next(iter(ground))),ground)
        self.assertEqual(p.allocate({"old":581},{582},{583},{"Data/Map584.rxdata":b"x"})[:4],[442,443,444,445])
        self.assertEqual(p.allocate({},set(range(442,597)),{},{}),[])
        self.assertTrue(p.entry_allowed(True,"SINNOH",["COAL","FOREST"],True,True,True))
        for args in [(False,"SINNOH",["FOREST"],True,True,True),(True,"KANTO",["FOREST"],True,True,True),
                     (True,"SINNOH",["COAL"],True,True,True),(True,"SINNOH",["FOREST"],False,True,True),
                     (True,"SINNOH",["FOREST"],True,False,True),(True,"SINNOH",["FOREST"],True,True,False)]:
            self.assertFalse(p.entry_allowed(*args))
        delta,report=p.preview({}, {}, {}, set(), {}, ROOT)
        self.assertFalse(delta)
        self.assertFalse(report["runtime_install_enabled"])

    def test_f12d_corridor_minimal_dry_cells_and_protection(self):
        import sinnoh_f12d_corridor as c
        ground=((0,),(0,))
        wall=((0,15),(0,0))
        water=((0,15),(0,7))
        directional=((0,4),(0,0))
        shapes={(x,y):water for x in range(5) for y in range(5)}
        for x in (0,1):shapes[x,2]=wall
        for x in (2,3,4):shapes[x,2]=ground
        result=c.shortest((3,2),(0,2),shapes,dict(shapes),set(),(5,5))
        self.assertEqual(result, ([(3,2),(2,2),(1,2),(0,2)],[(1,2),(0,2)]))
        self.assertIsNone(c.shortest((3,2),(0,2),shapes,dict(shapes),{(1,2)},(5,5)))
        source=dict(shapes);source[1,2]=water
        self.assertIsNone(c.shortest((3,2),(0,2),shapes,source,set(),(5,5)))
        self.assertFalse(c.editable(water,water))
        self.assertFalse(c.editable(directional,directional))
        self.assertFalse(c.editable(wall,ground))

    def test_f12d_corridor_shared_budget_and_reused_boundary(self):
        import sinnoh_f12d_corridor as c
        ground=((0,),(0,))
        wall=((0,15),(0,0))
        water=((0,15),(0,7))
        shapes={(x,y):water for x in range(23) for y in range(3)}
        for x in range(21):shapes[x,1]=wall
        shapes[21,1]=ground
        self.assertIsNone(c.shortest((21,1),(0,1),shapes,dict(shapes),set(),(23,3)))
        result=c.shortest((21,1),(0,1),shapes,dict(shapes),set(),(23,3),budget=32)
        self.assertEqual(len(result[1]),21)
        reused=c.shortest((0,1),(21,1),shapes,dict(shapes),set(),(23,3),result[1],budget=0)
        self.assertEqual(reused[1],[])
        self.assertIsNone(c.shortest((0,1),(21,1),shapes,dict(shapes),{(1,1)},(23,3),result[1],budget=0))
        self.assertIsNone(c.shortest((0,1),(21,1),shapes,dict(shapes),{(0,1)},(23,3),result[1],budget=0))

    def test_f12d_protected_landing_walkable_but_never_editable(self):
        import sinnoh_f12d_corridor as c
        ground=((0,),(0,))
        wall=((0,15),(0,0))
        water=((0,15),(0,7))
        shapes={(x,y):water for x in range(5) for y in range(3)}
        for x in (1,2,3):shapes[x,1]=ground
        protected={(1,1),(2,1)}
        self.assertIsNone(c.shortest((1,1),(3,1),shapes,dict(shapes),protected,(5,3)))
        result=c.shortest((1,1),(3,1),shapes,dict(shapes),protected,(5,3),walkable_protected=protected)
        self.assertEqual(result, ([(1,1),(2,1),(3,1)],[]))
        self.assertIsNone(c.shortest((1,1),(3,1),shapes,dict(shapes),protected,(5,3),walkable_protected={(1,1)}))
        shapes[2,1]=wall
        self.assertIsNone(c.shortest((1,1),(3,1),shapes,dict(shapes),protected,(5,3),walkable_protected=protected))
        self.assertIsNone(c.shortest((1,1),(3,1),shapes,dict(shapes),protected,(5,3),existing_edits={(2,1)},walkable_protected=protected))

    def test_f12d_unbounded_frontier_keeps_special_and_occupied_cells(self):
        import sinnoh_f12d_corridor as c
        dry=((0,),(0,))
        special=((0,15),(0,7))
        directional=((4,),(0,))
        shapes={(x,y):special for x in range(7) for y in range(5)}
        for x in (1,2,4,5):shapes[x,2]=dry
        shapes[3,2]=directional
        protected={(2,2)}
        report=c.blocked_frontier((1,2),(5,2),shapes,dict(shapes),protected,(7,5))
        self.assertFalse(report["reachable"])
        self.assertEqual(report["frontier_counts"]["protected"],1)
        report=c.blocked_frontier((1,2),(5,2),shapes,dict(shapes),protected,(7,5),walkable_protected=protected)
        self.assertFalse(report["reachable"])
        self.assertEqual(report["reachable_cells"],2)
        self.assertEqual(report["frontier_counts"]["directional_mask"],1)
        self.assertGreater(report["frontier_counts"]["special_terrain"],0)
        self.assertIsNone(c.shortest((1,2),(5,2),shapes,dict(shapes),protected,(7,5),budget=35,walkable_protected=protected))
        shapes[3,2]=dry
        self.assertTrue(c.blocked_frontier((1,2),(5,2),shapes,dict(shapes),protected,(7,5),walkable_protected=protected)["reachable"])

    def test_f12d_evidenced_north_dry_pair_only(self):
        import sinnoh_f12d_corridor as c
        a,b=(84,0),(52,55)
        dry_wall=((15,),(0,))
        shape={"in_bounds":True,"ordinary_walkable":False,"passage_masks":[15],"terrain_tags":[0]}
        row={"axis":52,"a":list(a),"b":list(b),"eligible":False,"occupied_a":False,"occupied_b":False,
             "source_a":shape,"qa_a":shape,"source_b":shape,"qa_b":shape}
        src={218:{a:dry_wall},214:{b:dry_wall}}
        qa={218:({},dict(src[218])),214:({},dict(src[214]))}
        protected={218:set(),214:set()}
        self.assertTrue(c.north_lane_candidate(row,qa,src,protected))
        self.assertFalse(c.north_lane_candidate(dict(row,axis=54),qa,src,protected))
        self.assertFalse(c.north_lane_candidate(dict(row,occupied_a=True),qa,src,protected))
        self.assertFalse(c.north_lane_candidate(row,qa,src,{218:{a},214:set()}))
        qa[214][1][b]=((15,),(7,))
        self.assertFalse(c.north_lane_candidate(row,qa,src,protected))

    def test_f12d_explicit_dry_border_link_keeps_other_perimeter_blocked(self):
        import sinnoh_f12d_corridor as c
        ground=((0,),(0,))
        wall=((15,),(0,))
        special=((15,),(7,))
        shapes={(x,y):special for x in range(6) for y in range(3)}
        shapes[1,1]=ground
        for x in (1,2,3):shapes[x,0]=wall
        shapes[4,0]=ground
        source=dict(shapes)
        self.assertIsNone(c.shortest((1,1),(4,0),shapes,source,set(),(6,3),budget=3))
        link={(1,0),(2,0),(3,0)}
        path,edits=c.shortest((1,1),(4,0),shapes,source,set(),(6,3),budget=3,perimeter_edits=link)
        self.assertEqual(set(edits),link)
        self.assertEqual(len(path),5)
        self.assertIsNone(c.shortest((1,1),(4,0),shapes,source,{(2,0)},(6,3),budget=3,perimeter_edits=link))
        self.assertIsNone(c.shortest((1,1),(4,0),shapes,source,set(),(6,3),budget=2,perimeter_edits=link))
        shapes[2,0]=special
        self.assertIsNone(c.shortest((1,1),(4,0),shapes,dict(shapes),set(),(6,3),budget=3,perimeter_edits=link))

    def test_f12d3_exact_markers_and_complete_chase_prerequisite(self):
        import sinnoh_f12d3_secretpotion_audit as p
        self.assertEqual(p.tokens(b"pbReceiveItem(:SECRETPOTION); Cynthia; PSYDUCK"),["CYNTHIA","PSYDUCK","SECRETPOTION"])
        self.assertEqual(p.tokens(b"NOTPSYDUCK SECRETPOTION2 CYNTHIAX"),[])
        report={"status":"F12D_RUNTIME_PREPARED","runtime_install_enabled":True,"baseline_maps":144,
                "new_events":3,"new_seams":2,"new_portals":0,"new_maps":0,
                "placements":[{"id":k} for k in ("PASTORIA","ROUTE_213","VALOR_BATTLE")]}
        self.assertTrue(p.chase_prepared(report))
        self.assertFalse(p.chase_prepared(dict(report,runtime_install_enabled=False)))
        self.assertFalse(p.chase_prepared(dict(report,placements=report["placements"][:2])))
        self.assertFalse(p.chase_prepared(dict(report,new_portals=1)))

    def test_f12d3_secretpotion_local_catalogue(self):
        import sinnoh_f12d3_secretpotion_catalogue as c
        with tempfile.TemporaryDirectory() as td:
            base=Path(td);pbs=base/"PBS";pbs.mkdir()
            self.assertFalse(c.audit(base)["local_catalog_valid"])
            path=pbs/"items.txt"
            path.write_text("[SECRETPOTION]\nName = SecretPotion\nPocket = 8\nFlags = KeyItem\n",encoding="utf-8")
            self.assertTrue(c.audit(base)["local_catalog_valid"])
            self.assertFalse(c.audit(base)["compiled_catalog_verified"])
            (pbs/"items_extra.txt").write_text(path.read_text("utf-8"),encoding="utf-8")
            self.assertFalse(c.audit(base)["local_catalog_valid"])
            (pbs/"items_extra.txt").unlink()
            path.write_text("[SECRETPOTION]\nName = SecretPotion\nPocket = 8\nFlags = Other\n",encoding="utf-8")
            self.assertFalse(c.audit(base)["local_catalog_valid"])

    @unittest.skipUnless(shutil.which("ruby"),"Requires Ruby runtime")
    def test_f12d3_staged_transaction_and_reload(self):
        fixture=r'''
module GameData
  class Item
    def self.try_get(id); $valid ? Struct.new(:id).new(id).tap { |v| def v.is_key_item?; true; end } : nil; end
  end
end
# Avoid singleton object serialization; only Bag is staged.
module BlueRegionTravel
  def self.regional_item?(id); id==:SECRETPOTION; end
end
class Bag
  attr_accessor :qty,:fail
  def initialize; @qty=0; @fail=false; end
  def quantity(id); @qty; end
  def add(id,n); @qty+=n; !@fail; end
  def remove(id,n); @qty-=n; !@fail; end
end
load ARGV[0]
m=BlueSinnohF12D3Transaction
$valid=true
s={"current"=>"SINNOH","sinnoh_f12d_quest"=>m::CHASE}
b=Bag.new
opts={catalogue_verified:true,geometry_verified:true}
give,clear=m::ORDER
raise "missing geometry accepted" if m.stage(s,b,give)
raise "premature clear" if m.stage(s,b,clear,**opts)
raise "other region accepted" if m.stage(s.merge("current"=>"KANTO"),b,give,**opts)
raise "incomplete chase accepted" if m.stage(s.merge("sinnoh_f12d_quest"=>[]),b,give,**opts)
$valid=false
raise "invalid catalogue accepted" if m.stage(s,b,give,**opts)
$valid=true
b.qty=1
raise "foreign item accepted" if m.stage(s,b,give,**opts)
b.qty=0;b.fail=true
raise "failed grant accepted" if m.stage(s,b,give,**opts)
raise "original bag changed" unless b.qty==0 && !s.key?(m::LEDGER)
b.fail=false
x=m.stage(s,b,give,**opts)
raise "grant failed" unless x && x[:bag].qty==1 && x[:history]==[give] && b.qty==0 && !s.key?(m::LEDGER)
s,b=Marshal.load(Marshal.dump([x[:state],x[:bag]]))
raise "duplicate grant" if m.stage(s,b,give,**opts)
raise "premature unlock" if m.cleared?(s)
b.fail=true
raise "failed consume accepted" if m.stage(s,b,clear,**opts)
raise "failed consume mutated" unless b.qty==1 && !m.cleared?(s)
b.fail=false
x=m.stage(s,b,clear,**opts)
raise "consume failed" unless x && x[:bag].qty==0 && b.qty==1
s,b=Marshal.load(Marshal.dump([x[:state],x[:bag]]))
raise "reload lost clearance" unless m.cleared?(s) && b.qty==0
raise "duplicate consume" if m.stage(s,b,clear,**opts)
raise "malformed ledger unlocked" if m.cleared?(s.merge(m::LEDGER=>[clear]))
puts "F12D3_STAGED_TRANSACTION_FIXTURE_OK"
'''
        result=subprocess.run(["ruby","-e",fixture,str(ROOT/"scripts/regions/SinnohF12D3Transaction.rb")],
            capture_output=True,text=True,encoding="utf-8")
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn("F12D3_STAGED_TRANSACTION_FIXTURE_OK",result.stdout)

    def test_f12d3_reached_source_ids_use_integer_component_labels(self):
        import sinnoh_f12d3_expanded_evidence as f
        from sinnoh_f10b7_field_audit import index_components
        _,g=index_components({(0,0),(1,0),(4,0)})
        self.assertEqual(len(g),2)
        self.assertEqual(f.reached_source_ids({214:528,80:472,116:473},
            {528:g,472:[{(0,0)}],473:[]},{(528,1)}),{214})
        self.assertEqual(f.reached_source_ids({214:528},{528:g},set()),set())

    def test_f12d3_recovery_frontier_preserves_existing_sides(self):
        import sinnoh_f12d3_route210_recovery as r
        row={"qa_record":[1,"E",0,2,"W",0],"installed":False,
            "source_side_conflict":False,"matching_walkable_axes":[1]}
        idx={1:{(2,1):0},2:{(0,1):0}}
        dims={1:(3,3),2:(3,3)}
        self.assertEqual(list(r.frontier_candidates([row],[],idx,{(1,0)},dims)),
            [((1,"E",0,2,"W",0),[1])])
        self.assertFalse(list(r.frontier_candidates([row],[(1,"E",0,3,"W",0)],idx,{(1,0)},dims)))
        self.assertFalse(list(r.frontier_candidates([dict(row,source_side_conflict=True)],[],idx,{(1,0)},dims)))
        self.assertFalse(list(r.frontier_candidates([row],[],idx,{(1,0),(2,0)},dims)))

    def test_f12d3_authored_offset_requires_same_component_to_segment2(self):
        import sinnoh_f12d3_authored_offset as a
        rows=a.offset_rows({5:0,7:1},{2:0},{1:{4}})
        self.assertEqual(len(rows),2)
        self.assertFalse(rows[0]["reaches_segment2"])
        self.assertTrue(rows[1]["reaches_segment2"])
        self.assertEqual(rows[1]["offset_east"],5)
        self.assertEqual(a.offset_rows({}, {2:0},{}),[])

    def test_f12d3_barrier_cut_rejects_bypass_and_prior_loss(self):
        import sinnoh_f12d3_psyduck_barrier as b
        barrier={(473,1,0),(473,2,0),(473,3,0),(473,4,0)}
        prior={(528,0,0),(473,0,0)}
        far={(473,5,0)}
        opened=prior|barrier|far
        self.assertTrue(b.cut_witness(opened,prior,prior,barrier,473))
        self.assertFalse(b.cut_witness(opened,prior|far,prior,barrier,473))
        self.assertFalse(b.cut_witness(opened,{(528,0,0)},prior,barrier,473))
        self.assertFalse(b.cut_witness(opened|{(472,1,1)},prior,prior,barrier,473))

    def test_f12d3_canonical_network_respects_cost_and_banned_seam(self):
        import sinnoh_f12d3_canonical_network as n
        a,b,c=(1,0,0),(2,0,0),(3,0,0)
        r=(1,"E",0,2,"W",0)
        edges={a:[(b,r,"authorial")],b:[(c,(),"native")],c:[]}
        d,p=n.path_search([a],lambda q:edges[q],lambda q:0,frozenset())
        self.assertEqual(d[c],(0,1,1,2))
        self.assertEqual(len(n.trace(c,p)),2)
        d,p=n.path_search([a],lambda q:edges[q],lambda q:0,frozenset({r}))
        self.assertNotIn(c,d)
        self.assertEqual(n.SYMBOLS[123],"SINNOH_HEARTHOME_CITY")
        self.assertNotIn(22,n.SYMBOLS)

    def test_f12d_integrated_activation_requires_all_proofs(self):
        import hashlib
        import sinnoh_f12d_integrated as i
        payload={"Data/Map473.rxdata":b"fixture"}
        story={"status":"F12D_INTEGRATED_GAMEPLAY_FIXTURE","mission_prepared":True,
            "new_maps":0,"new_portals":0,"progression_gate":{"model_verified":True},
            "pre_chase_graph_checks":[{"symbol":s} for s in ("SINNOH_TWINLEAF_TOWN","SINNOH_PASTORIA_CITY","SINNOH_VALOR_LAKEFRONT")],
            "locations":{k:{} for k in ("CYNTHIA","PSYDUCK_1","PSYDUCK_2","PSYDUCK_3","PSYDUCK_4")},
            "payload_hashes":{k:hashlib.sha256(v).hexdigest() for k,v in payload.items()}}
        engine={"reference_match":True};item={"local_catalog_valid":True}
        self.assertTrue(i.activation_allowed(story,payload,b"ruby",engine,item))
        self.assertTrue(i.activation_allowed(story,payload,b"ruby",engine,{"authored_candidate":True}))
        self.assertFalse(i.activation_allowed(story,payload,b"ruby",{},item))
        self.assertFalse(i.activation_allowed(story,payload,b"ruby",engine,{}))
        self.assertFalse(i.activation_allowed(story,{"Data/Map473.rxdata":b"tampered"},b"ruby",engine,item))
        self.assertFalse(i.activation_allowed(dict(story,pre_chase_graph_checks=[]),payload,b"ruby",engine,item))

    def test_post_chase_verity_entry_recognizes_only_exact_existing_gate(self):
        import sinnoh_f10b7_field_audit as gates
        import sinnoh_private_visual as pv
        from build_johto_events import ruby,event_page,command
        mapping={"SINNOH_VERITY_LAKEFRONT":451,"SINNOH_LAKE_VERITY":447}
        page=event_page(warp=(447,44,42),touch=True)
        ops=page.attrs["@list"]
        transfer=ops[0];transfer.attrs["@indent"]=1;transfer.attrs["@parameters"][4]=8
        ending=command(0);ending.attrs["@indent"]=1
        page.attrs["@list"]=[command(111,12,b"BlueSinnohPilot.lake_entry_allowed?"),transfer,ending,command(412),command(0)]
        event=ruby("RPG::Event",id=99,name=b"SN_LAKEFRONT_TO_LAKE_1",x=10,y=2,pages=[page])
        self.assertEqual(gates.verified_verity_entry(event,451,mapping),(10,2,447,44,42,8,transfer.attrs["@parameters"][5]))
        self.assertIsNone(gates.verified_verity_entry(event,452,mapping))
        transfer.attrs["@parameters"][2]=45
        self.assertIsNone(gates.verified_verity_entry(event,451,mapping))
        transfer.attrs["@parameters"][2]=44
        page.attrs["@list"][0].attrs["@parameters"][1]=b"true"
        self.assertIsNone(gates.verified_verity_entry(event,451,mapping))

    def test_private_regional_catalogue_missing_types_are_additive(self):
        import tempfile
        from pathlib import Path
        import sinnoh_regional_catalogue as r
        from pbs import catalogue
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);pbs=base/"PBS";pbs.mkdir()
            tt=pbs/"trainer_types.txt";it=pbs/"items.txt"
            tt.write_text("[LEADER_Brock]\nName = Gym Leader\n","utf-8")
            it.write_text("[BICYCLE]\nName = Bicycle\n","utf-8")
            before=(tt.read_bytes(),it.read_bytes())
            delta,report=r.prepare(base,{})
            self.assertEqual(len(report["generated_trainer_types"]),10)
            self.assertTrue(report["works_key_prepared"])
            self.assertFalse(report["compiled_catalog_verified"])
            self.assertEqual(report["unresolved"],[])
            self.assertEqual((tt.read_bytes(),it.read_bytes()),before)
            self.assertIn("BLUE_SINNOH_LEADER_ROARK",catalogue(base,"trainer_types",delta))
            self.assertIn("WORKSKEY",catalogue(base,"items",delta))
            self.assertNotIn("WORKSKEY",catalogue(base,"items"))
            with self.assertRaises(ValueError):r.prepare(base,delta)
            tt.write_text("[LEADER_ROARK]\nName = Gym Leader\n[LEADER_Roark]\nName = Gym Leader\n","utf-8")
            _,report=r.prepare(base,{})
            self.assertIn("Roark",report["unresolved"])

    def test_f12d_integrated_pinned_decades_compile_only_profile(self):
        import hashlib
        import copy
        import sinnoh_f12d_integrated as i
        methods={n:("different" if n=="passable?" else "match") for n in i.PLAYER_METHOD_REFS}
        engine={"game_player_script_count":2,"reference_match":False,
            "matched_scripts":{"terrain_tag":1,"game_map":1,"game_character":1,"game_player":0},
            "game_player_methods":methods,
            "game_player_declarations":[{"script_index":n,"script_sha256":h,"methods":methods if n==46 else {}} for n,h in i.DECADES_PLAYER_DECLARATIONS],
            "game_player_method_history":{n:[{"script_index":46,"status":s,
                "method_sha1":i.DECADES_PASSABLE_SHA1 if n=="passable?" else i.PLAYER_METHOD_REFS[n]}] for n,s in methods.items()}}
        self.assertTrue(i.known_decades_profile(engine))
        payload={"Data/Map473.rxdata":b"fixture"}
        story={"status":"F12D_INTEGRATED_GAMEPLAY_FIXTURE","mission_prepared":True,
            "new_maps":0,"new_portals":0,"progression_gate":{"model_verified":True},
            "pre_chase_graph_checks":[{"symbol":s} for s in ("SINNOH_TWINLEAF_TOWN","SINNOH_PASTORIA_CITY","SINNOH_VALOR_LAKEFRONT")],
            "locations":{k:{} for k in ("CYNTHIA","PSYDUCK_1","PSYDUCK_2","PSYDUCK_3","PSYDUCK_4")},
            "payload_hashes":{k:hashlib.sha256(v).hexdigest() for k,v in payload.items()}}
        item={"authored_candidate":True}
        self.assertFalse(i.activation_allowed(story,payload,b"ruby",engine,item))
        self.assertTrue(i.private_compile_candidate_allowed(story,payload,b"ruby",engine,item))
        for field in ("game_player_methods","game_player_method_history","game_player_declarations","matched_scripts"):
            invalid=copy.deepcopy(engine);invalid[field]={}
            self.assertFalse(i.private_compile_candidate_allowed(story,payload,b"ruby",invalid,item))
        invalid=copy.deepcopy(engine);invalid["game_player_method_history"]["passable?"][0]["method_sha1"]="0"*40
        self.assertFalse(i.private_compile_candidate_allowed(story,payload,b"ruby",invalid,item))
        self.assertFalse(i.private_compile_candidate_allowed(dict(story,pre_chase_graph_checks=[]),payload,b"ruby",engine,item))
        self.assertFalse(i.private_compile_candidate_allowed(story,payload,b"ruby",engine,{}))

    def test_f12d_native_compiler_boundary_keeps_original_and_strict_gate(self):
        import zlib
        main_source=b"def boot\n    PluginManager.runPlugins\n    Compiler.main\nend\n"
        raw=b"\x04\x08"+exp.dump([[1,b"Main",exp.RubyString(zlib.compress(main_source))]])
        rows=exp.Marshal(exp.patch_bootstrap(raw,"abc123abc123",f12d_integrated=True)).read()
        main=zlib.decompress(rows[0][2]).decode("utf-8")
        self.assertIn("Compiler.method(:compile_all)",main)
        self.assertIn("blue_sinnoh_restore.call",main)
        self.assertNotIn("POST_COMPILE_EXIT_RETRY",main)
        self.assertIn("FOREIGN_REQUESTS_ISOLATED",main)
        self.assertIn("Data/blue-verify-request.txt",main)
        self.assertLess(main.index("FOREIGN_REQUESTS_ISOLATED"),main.index("PluginManager.runPlugins"))
        self.assertIn("CORE_COMPILED_AND_RESTORED",main)
        self.assertIn("raise \"Sinnoh F12D: core did not compile fresh PBS\"",main)
        self.assertLess(main.index("CORE_COMPILED_AND_RESTORED"),main.index("COMPILER_RETURNED"))
        self.assertLess(main.index("COMPILER_RETURNED"),main.index("VERIFY_ENTERED"))
        self.assertLess(main.index("TRANSACTION_PROBE_OK"),main.index("ALL_VERIFIERS_PASSED"))
        self.assertIn("Compiler.singleton_class.send(:define_method, :compile_all, blue_sinnoh_core)",main)

    def test_f12d_surf_route_native_guard_preserves_dry_mask(self):
        source=(ROOT/"scripts/regions/SinnohF12DIntegrated.rb").read_text("utf-8")
        self.assertIn("SURF_ROUTES=__SURF_ROUTES__.freeze",source)
        self.assertIn("p.passable?(ax,ay,dir)",source)
        self.assertIn("raw.events.values",source)
        self.assertIn("return false unless BlueSinnohF12DIntegrated.runtime_surf_step_allowed?(a,b,true)",source)
        self.assertIn("SINNOH_F12D_NATIVE_SURF_MAP_COLLISION_OK",source)
        self.assertIn("Sinnoh Surf native dry approach",source)
        self.assertIn("count+dry_count==2*(route.length-1)",source)
        self.assertIn("[a,b].each do |cell|",source)
        guard=exp.private_visual.movement_plugin({529:[".#."]}).decode("utf-8")
        self.assertIn('return if cell=="#" && target!="surf"',guard)
        self.assertIn("runtime_surf_step_allowed?(current,facing)",guard)
        self.assertIn('turn_generic(dir,true) if origin=="walk" && target=="surf"',guard)
        if shutil.which("ruby"):
            template=source.replace("__LOCATIONS__","{}").replace("__SPECS__","{}")
            for key in ("__EDIT_CELLS__","__CHASE_LANES__","__CELESTIC_LANES__"):
                template=template.replace(key,"[]")
            template=template.replace("__SURF_ROUTES__",'{529=>[[0,0,"walk"],[1,0,"surf"],[2,0,"surf"],[3,0,"walk"]]}').replace("__NORTH_ROCK_EDGES__","[]").replace("__SURF_DRY_PORTALS__","{}")
            code=(ROOT/"scripts/regions/SinnohF12D3Transaction.rb").read_text("utf-8")+"\n"+template
            fixture=code+'''
m=BlueSinnohF12DIntegrated
def m.surf_permission(s,bag,party,selected=nil); s; end
a,b,c,d=[529,0,0],[529,1,0],[529,2,0],[529,3,0]
raise "board" unless m.surf_step_allowed?(:allowed,nil,[],false,a,b,true)
raise "walk water" if m.surf_step_allowed?(:allowed,nil,[],false,a,b)
raise "already surfing" if m.surf_step_allowed?(:allowed,nil,[],true,a,b,true)
raise "travel" unless m.surf_step_allowed?(:allowed,nil,[],true,b,c)
raise "landing" unless m.surf_step_allowed?(:allowed,nil,[],true,c,d)
raise "return" unless m.surf_step_allowed?(:allowed,nil,[],false,d,c,true)
[:hm,:badge,:pokemon,:unavailable].each do |reason|
  raise "denied #{reason}" if m.surf_step_allowed?(reason,nil,[],false,a,b,true)
  raise "denied step #{reason}" if m.surf_step_allowed?(reason,nil,[],true,b,c)
end
raise "wall" if m.surf_step_allowed?(:allowed,nil,[],true,c,[529,2,1])
raise "diagonal" if m.surf_step_allowed?(:allowed,nil,[],true,b,d)
raise "foreign map" if m.surf_step_allowed?(:allowed,nil,[],true,b,[511,2,0])
'''
            # Pass the full fixture via stdin; Windows process command-line
            # length is not a supported transport for a growing Ruby module.
            run=subprocess.run([shutil.which("ruby"),"-"],input=fixture,capture_output=True,text=True,encoding="utf-8",timeout=30)
            self.assertEqual(run.returncode,0,run.stderr)

    def test_f12d_movement_hooks_accept_reviewed_regional_chains_only(self):
        ruby = shutil.which("ruby")
        if not ruby:
            self.skipTest("Ruby unavailable")
        template = (ROOT/"scripts/regions/SinnohF12DIntegrated.rb").read_text("utf-8")
        for key in ("__LOCATIONS__", "__SPECS__", "__SURF_ROUTES__", "__SURF_DRY_PORTALS__"):
            template = template.replace(key, "{}")
        for key in ("__EDIT_CELLS__", "__CHASE_LANES__", "__CELESTIC_LANES__", "__NORTH_ROCK_EDGES__"):
            template = template.replace(key, "[]")
        fixture = (ROOT/"scripts/regions/SinnohF12D3Transaction.rb").read_text("utf-8")+"\n"+template+'''
class Game_Character
  def passable?(*args); true; end
end
class Game_Player < Game_Character
  def move_generic(*args); :native_move; end
  def passable?(*args); super; end
end
sinnoh = BlueSinnohF12DIntegrated
Game_Player.prepend(sinnoh::ProgressionMovement)
sinnoh.verify_progression_hook!
sinnoh.verify_passability_hook!
module BlueKantoPilot
  module Route2ExitGuard
    def move_generic(*args); super; end
  end
  module CeruleanDoorContact
    def move_generic(*args); super; end
  end
end
module BlueHoennPilot
  module Route111DesertMovement
    def passable?(*args); super; end
  end
  module SootopolisGymExit
    def move_generic(*args); super; end
  end
  module LeagueEntryMovement
    def move_generic(*args); super; end
  end
  module VictoryRoadSouthBridge
    def move_generic(*args); super; end
  end
end
Game_Player.prepend(BlueKantoPilot::Route2ExitGuard)
Game_Player.prepend(BlueKantoPilot::CeruleanDoorContact)
Game_Player.prepend(BlueHoennPilot::SootopolisGymExit)
module UnknownMove
  def move_generic(*args); :intercepted; end
end
Game_Player.prepend(BlueHoennPilot::LeagueEntryMovement)
Game_Player.prepend(BlueHoennPilot::VictoryRoadSouthBridge)
Game_Player.prepend(BlueHoennPilot::Route111DesertMovement)
sinnoh.verify_progression_hook!
sinnoh.verify_passability_hook!
raise "native movement lost" unless Game_Player.new.move_generic(2) == :native_move
Game_Player.prepend(UnknownMove)
begin
  sinnoh.verify_progression_hook!
  raise "unknown wrapper accepted"
rescue RuntimeError => error
  raise unless error.message.include?("sobrescrito (UnknownMove)")
end
module UnknownPassage
  def passable?(*args); true; end
end
Game_Player.prepend(UnknownPassage)
begin
  sinnoh.verify_passability_hook!
  raise "unknown passability wrapper accepted"
rescue RuntimeError => error
  raise unless error.message.include?("passable? owner inesperado (UnknownPassage)")
end
'''
        run = subprocess.run([ruby, "-"], input=fixture, capture_output=True,
                             text=True, encoding="utf-8", timeout=30)
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_f12d_surf_compile_context_restores_native_globals_on_failure(self):
        if not shutil.which("ruby"):self.skipTest("Ruby unavailable")
        template=(ROOT/"scripts/regions/SinnohF12DIntegrated.rb").read_text("utf-8")
        for key in ("__LOCATIONS__","__SPECS__","__SURF_ROUTES__","__SURF_DRY_PORTALS__","__NORTH_ROCK_EDGES__"):
            template=template.replace(key,"{}")
        for key in ("__EDIT_CELLS__","__CHASE_LANES__","__CELESTIC_LANES__"):
            template=template.replace(key,"[]")
        code=(ROOT/"scripts/regions/SinnohF12D3Transaction.rb").read_text("utf-8")+"\n"+template
        fixture=code+'''
class Game_Variables < Hash; end
class Game_Switches < Hash; end
class Game_SelfSwitches < Hash; end
class Game_Temp; end
class PokemonGlobalMetadata; end
class GameStats; end
m=BlueSinnohF12DIntegrated
$game_variables=nil;$game_switches=:existing_switches
$game_self_switches=:existing_self_switches;$game_temp=:existing_temp
$PokemonGlobal=:existing_global;$stats=:existing_stats
original=[$game_variables,$game_switches,$game_self_switches,$game_temp,$PokemonGlobal,$stats]
result=m.with_native_surf_pokemon_context do
  raise "variables" unless $game_variables.is_a?(Game_Variables)
  raise "switches" unless $game_switches.is_a?(Game_Switches)
  raise "self switches" unless $game_self_switches.is_a?(Game_SelfSwitches)
  raise "temp" unless $game_temp.is_a?(Game_Temp)
  raise "global" unless $PokemonGlobal.is_a?(PokemonGlobalMetadata)
  raise "stats" unless $stats.is_a?(GameStats)
  $game_variables[1]=123
  :passed
end
raise "return" unless result==:passed
raise "restore success" unless original==[$game_variables,$game_switches,$game_self_switches,$game_temp,$PokemonGlobal,$stats]
begin
  m.with_native_surf_pokemon_context { raise "constructor failure" }
rescue RuntimeError => e
  raise unless e.message=="constructor failure"
else
  raise "swallowed failure"
end
raise "restore error" unless original==[$game_variables,$game_switches,$game_self_switches,$game_temp,$PokemonGlobal,$stats]
'''
        run=subprocess.run([shutil.which("ruby"),"-"],input=fixture,capture_output=True,text=True,encoding="utf-8",timeout=30)
        self.assertEqual(run.returncode,0,run.stderr)

    def test_f12d_barrier_pages_keep_event_indicators_refresh_chain(self):
        if not shutil.which("ruby"):self.skipTest("Ruby unavailable")
        template=(ROOT/"scripts/regions/SinnohF12DIntegrated.rb").read_text("utf-8")
        template=template.replace("__LOCATIONS__",'{ "PSYDUCK_1"=>[482,57,25,301] }')
        for key in ("__SPECS__","__SURF_ROUTES__","__SURF_DRY_PORTALS__"):
            template=template.replace(key,"{}")
        for key in ("__EDIT_CELLS__","__CHASE_LANES__","__CELESTIC_LANES__","__NORTH_ROCK_EDGES__"):
            template=template.replace(key,"[]")
        fixture=(ROOT/"scripts/regions/SinnohF12D3Transaction.rb").read_text("utf-8")+"\n"+template+'''
class Game_Event
  attr_reader :calls
  def refresh
    @calls=(@calls || 0)+1
  end
end
class Game_Map
  attr_reader :map_id, :events, :switch_when_built
  attr_accessor :need_refresh
  def setup(id)
    @map_id=id
    @switch_when_built=$game_self_switches[[id,301,"A"]]
    @events={301=>Game_Event.new}
  end
end
class Scene_Map
  def createSpritesets; :scene; end
end
class Game_Player; end
module BlueSinnohF12DIntegrated
  def self.state; $barrier_state; end
end
raise unless BlueSinnohF12DIntegrated.bind_pages!
class Game_Event
  alias event_indicator_e_refresh refresh
  def refresh; event_indicator_e_refresh; end
end
$game_self_switches=Hash.new(false)
$game_map=Game_Map.new
$barrier_state={"current"=>"SINNOH","sinnoh_f12d_quest"=>%w[PASTORIA ROUTE_213 VALOR_BATTLE],
  "sinnoh_f12d3_quest"=>%w[SECRETPOTION_RECEIVED]}
$game_self_switches[[482,301,"A"]]=true
$game_map.setup(482)
raise "wrong page at load" if $game_map.switch_when_built
$barrier_state["sinnoh_f12d3_quest"] << "PSYDUCK_CLEARED"
raise unless Scene_Map.new.createSpritesets==:scene
raise unless $game_self_switches[[482,301,"A"]] && $game_map.need_refresh && $game_map.events[301].calls==1
Scene_Map.new.createSpritesets
raise unless $game_map.events[301].calls==1
'''
        run=subprocess.run([shutil.which("ruby"),"-"],input=fixture,capture_output=True,text=True,encoding="utf-8",timeout=30)
        self.assertEqual(run.returncode,0,run.stderr)

    def test_f12d_surf_pickup_candidate_uses_native_regional_receipt(self):
        source=(ROOT/"scripts/regions/SinnohF12DIntegrated.rb").read_text("utf-8")
        self.assertIn('BlueRegions.record_sinnoh_hm(next_s,"SURF",:HM03,next_bag,true)',source)
        self.assertIn('bag.quantity(:HM03)==0',source)
        self.assertIn('SINNOH_F12D_NATIVE_SURF_PICKUP_TRANSACTION_OK',source)
        self.assertIn('BlueSinnohF12DIntegrated.surf_permission',source)
        self.assertIn('Marshal.load(Marshal.dump([next_pair[:state],next_pair[:bag]]))',source)
        self.assertIn('surf_permission(s,borrowed,[candidate],candidate)==:hm',source)
        self.assertIn('surf_permission(saved,bag,[incompatible],incompatible)==:pokemon',source)
        self.assertIn('surf_step_allowed?(s,borrowed,[candidate],false,a,b,true)',source)
        self.assertIn('SURF_ROUTES.length==2',source)
        workflow=(ROOT/".github/workflows/kanto-pilot-check.yml").read_text("utf-8")
        for marker in ("SINNOH_F12D_NATIVE_SURF_PICKUP_TRANSACTION_OK",
                       "SINNOH_F12D_NATIVE_LAKE_SURF_TERRAIN_REFERENCE_OK",
                       "SINNOH_F12D_NATIVE_SURF_MAP_COLLISION_OK",
                       "SINNOH_F12D_NATIVE_SURF_MAP_COLLISION_MAP",
                       "SINNOH_F12D_NATIVE_SURF_SHORE_JUMP_MAP",
                       "SINNOH_F12D_NATIVE_SURF_FULL_ROUTE_MAP"):
            self.assertIn(marker,workflow)
        self.assertIn('2*row["steps"]',workflow)
        self.assertIn('$expected.shore',workflow)
        self.assertIn('$expected.steps',workflow)
        self.assertIn('pickup.get("runtime_route_count")==len(surf_maps)',workflow)
        self.assertIn('$collision.Count -ne 1 -or $shore.Count -ne 1',workflow)

    def test_f12d_lake_surf_path_requires_water_mode_and_never_opens_dry_graph(self):
        import sinnoh_f12d_integrated as i
        self.assertEqual(i.lake_surface_mode(((0,),(0,)),(0,)),"walk")
        for tag in (5,6):
            self.assertEqual(i.lake_surface_mode(((15,),(tag,)),(0,)),"surf")
        for shape,pri in ((((15,),(0,)),(0,)),(((15,),(16,)),(0,)),
                          (((15,0),(6,0)),(0,1)),(((15,),(6,)),(1,))):
            self.assertIsNone(i.lake_surface_mode(shape,pri))
        modes={(0,0):"walk",(1,0):"surf",(2,0):"walk"}
        self.assertIsNone(i.lake_surface_path(modes,(0,0),(2,0)))
        self.assertEqual(i.lake_surface_path(modes,(0,0),(2,0),True),[(0,0),(1,0),(2,0)])
        self.assertIsNone(i.lake_surface_path(modes,(0,0),(1,0),True))
        del modes[(1,0)]
        self.assertIsNone(i.lake_surface_path(modes,(0,0),(2,0),True))

    def test_f12d_empty_lake_alignment_requires_unique_physical_interval(self):
        import sinnoh_f12d_integrated as integrated
        build=lambda offset: (offset,)
        self.assertEqual(integrated.unique_empty_lake_alignment([3,4],[0,1],build,lambda r:r==(3,)),((3,),1))
        self.assertEqual(integrated.unique_empty_lake_alignment([3,4],[0,1],build,lambda r:True),(None,3))
        self.assertEqual(integrated.unique_empty_lake_alignment([3],[0],build,lambda r:False),(None,0))
        self.assertEqual(integrated.unique_empty_lake_alignment([], [0],build,lambda r:True),(None,0))

    def test_f12d_accepts_a_serialized_lake_sequence_that_requires_surf(self):
        import sinnoh_f12d_integrated as integrated

        mid=500
        mapping={"SINNOH_ROUTE_201":mid}
        tiles=copy.deepcopy(self.tiles)
        tiles[1].attrs.update({"@passages":j11c.table1([0,0,15]),
            "@terrain_tags":j11c.table1([0,0,5]),"@priorities":j11c.table1([0,0,0])})
        world=read_marshal(self.empty["Data/Map442.rxdata"],"SYNTHETIC_LAKE")
        world.attrs.update({"@width":5,"@height":2,"@tileset_id":1,"@events":{}})
        def map_bytes(second_row):
            cells=[1,2,1,1,1]+second_row+[0]*20
            world.attrs["@data"]=RubyData("Table",struct.pack("<5I30H",3,5,2,3,30,*cells))
            return serialize(world)

        path="Data/Map500.rxdata"
        data={path:map_bytes([0]*5),"Data/Tilesets.rxdata":serialize(tiles),
            "PBS/map_connections.txt":b"","Data/map_connections.dat":serialize([])}
        seed=(mid,0,0)
        locations={key:{"map_id":mid,"stand":[x,0]} for x,key in enumerate(integrated.ORDER,2)}
        routes={mid:[[0,0,"walk"],[1,0,"surf"],[2,0,"walk"]]}
        geometry={"maps":{"test":{"map_id":mid,"start":[0,0],"goal":[2,0],"water_steps":1,
            "surf_candidate":True,"path_sha256":integrated.witness_hash([[0,0],[1,0],[2,0]]),
            "path_geometry_sha256":integrated.witness_hash([
                (((0,),(0,)),(0,)),(((15,),(5,)),(0,)),(((0,),(0,)),(0,))])}}}

        def recover(blobs,proof=geometry,paths=routes):
            with patch.object(integrated.tp,"build",return_value=[]):
                return integrated.recover_lake_seams(blobs,mapping,{},ROOT,{"edge_candidates":[]},
                    seed,locations,(),{},proof,paths)[2]

        report=recover(data)
        self.assertEqual(report["reason"],"complete_original_sequence_fixture_proved")
        self.assertTrue(report["serialized_legs"]["VALOR"]["return"])
        self.assertFalse(report["serialized_legs"]["VALOR"]["dry_forward"])
        self.assertEqual(recover(data,{},{})["reason"],"complete_original_sequence_not_proved")
        bypass={**data,path:map_bytes([1]*5)}
        self.assertEqual(recover(bypass)["reason"],"serialized_original_sequence_not_proved")
        occupied,_=integrated.add_event(data,mid,(1,0),"OCCUPIED_WATER","")
        self.assertEqual(recover(occupied)["reason"],"complete_original_sequence_not_proved")

        changed_tiles=copy.deepcopy(tiles)
        changed_tiles[1].attrs["@terrain_tags"]=j11c.table1([0,0,6])
        with self.assertRaisesRegex(ValueError,"F12D_SURF_WITNESS_TERRAIN"):
            recover({**data,"Data/Tilesets.rxdata":serialize(changed_tiles)})

    def test_f12d_conditional_surf_uses_actual_shores_not_portal_endpoints(self):
        import sinnoh_f12d_integrated as i
        # Endpoints may be automatic portal arrival components. They cannot
        # stand in for the two dry shores that are actually jumped between.
        route=[[0,0,"walk"],[1,0,"walk"],[2,0,"surf"],[3,0,"surf"],
               [4,0,"walk"],[5,0,"walk"]]
        index={529:{(0,0):8,(1,0):1,(4,0):2,(5,0):9}}
        rows=i.conditional_surf_shores({529:route},index,{(529,0,0),(529,5,0)})
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["components"],[1,2])
        self.assertEqual(rows[0]["from"],[1,0])
        self.assertEqual(rows[0]["to"],[4,0])
        self.assertEqual(rows[0]["reason"],"matched_aquatic_run")
        rows=i.conditional_surf_shores({529:route},index,{(529,4,0)})
        self.assertEqual(rows[0]["reason"],"occupied_shore_or_water")
        rows=i.conditional_surf_shores({529:route},{529:{(1,0):1}},set())
        self.assertEqual(rows[0]["reason"],"missing_dry_shore_component")
        with self.assertRaises(ValueError):
            i.conditional_surf_shores({529:[[0,0,"walk"],[2,0,"surf"],[3,0,"walk"]]},index,set())

    def test_f12d_valor_rock_npc_occupancy_preserves_terrain_and_blocks_cell(self):
        import sinnoh_f10b7_field_audit as g
        # NPC placement must be evaluated by component continuity, not fail
        # because the underlying ordinary Rock tile is occupied.
        self.assertTrue(g.valor_rock_mask_allowed(False,True,False,False))
        self.assertTrue(g.valor_rock_mask_allowed(False,True,False,True))
        masks={(0,0):0,(1,0):0,(2,0):0}
        ix,groups=g.index_components(set(masks)-{(1,0)},masks)
        self.assertNotIn((1,0),ix)
        self.assertNotEqual(ix[(0,0)],ix[(2,0)])
        self.assertFalse(g.valor_rock_mask_allowed(True,True,False,True))
        self.assertFalse(g.valor_rock_mask_allowed(True,True,True,False))
        self.assertTrue(g.valor_rock_mask_allowed(True,True,True,True))
        self.assertTrue(g.valor_rock_mask_allowed(True,False,False,False))

    def test_f12d_lake_reference_repairs_are_exact_and_reciprocal(self):
        import sinnoh_f12d_integrated as i
        import sinnoh_f10b7_field_audit as g
        stale={25:{"@width":20,"@height":15},26:{"@width":20,"@height":15}}
        self.assertEqual(i.original_lake_reference_destination(214,6,(45,22,26,45,6,0,0),stale),215)
        self.assertEqual(i.original_lake_reference_destination(215,2,(46,6,25,46,22,0,0),stale),214)
        self.assertEqual(i.original_lake_reference_destination(216,2,(46,6,25,46,22,0,0),stale),25)
        with self.assertRaises(ValueError):i.original_lake_reference_destination(214,6,(45,22,26,44,6,0,0),stale)
        with self.assertRaises(ValueError):i.original_lake_reference_destination(215,2,(46,6,25,46,22,0,0),{25:{"@width":64,"@height":56}})
        self.assertEqual(g.ORIGINAL_LAKE_EVENT_CONTRACTS[214,6,215],(45,22,45,6))
        self.assertEqual(g.ORIGINAL_LAKE_EVENT_CONTRACTS[215,2,214],(46,6,46,22))
        self.assertEqual(g.ORIGINAL_LAKE_EVENT_CONTRACTS[195,2,196],(10,2,44,42))
        self.assertEqual(g.ORIGINAL_LAKE_EVENT_CONTRACTS[196,1,195],(44,43,10,3))
        self.assertIn((196,195),g.ORIGINAL_LAKE_PAIRS)
        source=(ROOT/"scripts/regions/sinnoh_f12d_integrated.py").read_text("utf-8")
        self.assertIn("exact_existing_verity_forward_preserved",source)
        self.assertIn("source_contract_coordinates_unproved",source)

    def test_f12d_preserved_lake_transfer_uses_exact_geometry_not_fade(self):
        import sinnoh_f12d_integrated as i
        from build_johto_events import ruby,event_page
        page=event_page(warp=(451,10,3),touch=True)
        page.attrs["@through"]=True
        event=ruby("RPG::Event",id=1,name=b"Existing return",x=44,y=43,pages=[page])
        expected=(44,43,451,10,3,8,1)
        got=i.preserved_lake_transfer([event],447,{},expected)
        self.assertIsNotNone(got)
        self.assertEqual(got[:5],expected[:5])
        self.assertIsNone(i.preserved_lake_transfer([event],447,{},(44,43,451,11,3,8,1)))
        self.assertIsNone(i.preserved_lake_transfer([event,event],447,{},expected))
        page.attrs["@through"]=False
        self.assertIsNone(i.preserved_lake_transfer([event],447,{},expected))

    def test_f12d_northern_original_rock_never_opens_mask_or_special_terrain(self):
        import sinnoh_f12d_integrated as i
        rock=((0,),(4,))
        self.assertTrue(i.original_rock_shape(rock,rock,(0,),(0,)))
        self.assertFalse(i.original_rock_shape(rock,((1,),(4,)),(0,),(0,)))
        self.assertFalse(i.original_rock_shape(rock,rock,(1,),(0,)))
        self.assertFalse(i.original_rock_shape(((0,),(5,)),((0,),(5,)),(0,),(0,)))
        self.assertFalse(i.original_rock_shape(((0,),(4,)),((0,),(0,)),(0,),(0,)))

    def test_f12d_northern_original_transfer_requires_pinned_donor_contract(self):
        import sinnoh_f10b7_field_audit as g
        import sinnoh_f12d_integrated as i
        self.assertEqual(g.NORTH_LAKE_DONOR_EVENTS,{(82,82,156),(156,1,82)})
        self.assertIsNone(g.original_lake_contract((82,82,156)))
        self.assertIsNone(g.original_lake_contract((82,81,156),{(82,81,156):(1,2,3,4)}))
        report={"candidate_records":[{"source_id":82,"event_id":82,"target_source_ids":[156],"from":[500,1,2],"to":[480,3,4]}]}
        receipt=i.north_portal_contracts(report)
        self.assertEqual(receipt,{(82,82,156):(1,2,3,4)})
        self.assertEqual(g.original_lake_contract((82,82,156),receipt),(1,2,3,4))
        self.assertIsNone(g.original_lake_contract((156,1,82),receipt))
        self.assertEqual(g.original_lake_contract((214,6,215),receipt),(45,22,45,6))
        source=(ROOT/"scripts/regions/sinnoh_f12d_integrated.py").read_text("utf-8")
        self.assertIn("for key in ORDER if full_lake_sequence else ():",source)
        self.assertIn("complete_bidirectional_sequence_required",source)

    def test_f12d_integrated_missing_item_and_player_methods(self):
        import tempfile
        import hashlib
        from pathlib import Path
        import sinnoh_f12d_integrated as i
        import sinnoh_f12d3_secretpotion_catalogue as c
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp);(base/"PBS").mkdir()
            (base/"PBS/items.txt").write_text("[POTION]\nName = Potion\nPocket = 1\n","utf-8")
            delta,report=c.prepare_missing(base,{})
            self.assertEqual(set(delta),{c.FRAGMENT})
            self.assertTrue(report["authored_candidate"])
            self.assertIn(b"Flags = KeyItem",delta[c.FRAGMENT])
            self.assertFalse((base/c.FRAGMENT).exists())
            self.assertEqual(c.prepare_missing(base,{c.FRAGMENT:c.DEFINITION})[0],{})
            (base/"PBS/items.txt").write_bytes(c.DEFINITION)
            self.assertEqual(c.prepare_missing(base,{})[0],{})
        raw=b"  def move_generic(dir)\n    nil\n  end"
        expected={"move_generic":hashlib.sha1(raw).hexdigest()}
        self.assertEqual(i.player_method_receipt(raw,expected),{"move_generic":"match"})
        self.assertEqual(i.player_method_receipt(raw.replace(b"nil",b"true"),expected),{"move_generic":"different"})

    def test_f12d_integrated_two_player_declarations_in_load_order(self):
        import hashlib
        import zlib
        import sinnoh_f12d_integrated as i
        move=b"  def move_generic(dir)\n    nil\n  end"
        turn=b"  def turn_generic(dir)\n    nil\n  end"
        expected={"move_generic":hashlib.sha1(move).hexdigest(),"turn_generic":hashlib.sha1(turn).hexdigest()}
        first=b"class Game_Player < Game_Character\n"+move+b"\n"+turn+b"\nend"
        second=b"class Game_Player\n"+move.replace(b"nil",b"true")+b"\nend\nclass Other\n"+turn.replace(b"nil",b"true")+b"\nend"
        effective,history,decls=i.effective_player_receipt([(4,first),(19,second)],expected)
        self.assertEqual(effective,{"move_generic":"different","turn_generic":"match"})
        self.assertEqual([q["script_index"] for q in history["move_generic"]],[4,19])
        self.assertEqual([q["script_index"] for q in history["turn_generic"]],[4])
        self.assertEqual(len(decls),2)
        rows=[[4,b"base",zlib.compress(first)],[19,b"extension",zlib.compress(second)]]
        receipt=i.engine_reference_rows(rows,{"game_player":"0"*40})
        self.assertEqual(receipt["game_player_script_count"],2)
        self.assertEqual(len(receipt["game_player_methods"]),14)
        self.assertFalse(receipt["reference_match"])
        self.assertFalse(receipt["plugin_overrides_verified"])
        self.assertFalse(receipt["local_engine_native_verified"])

    def test_f12d_integrated_noncollinear_four_vertex_cut(self):
        import sinnoh_f12d3_celestic_cut as c
        # Four disjoint lanes with staggered eligible positions; no straight
        # four-cell barrier can satisfy this synthetic geometry.
        cells={(x,y) for x in range(7) for y in (1,3,5,7)}
        ingress={(0,y) for y in (1,3,5,7)}
        exits={(6,y) for y in (1,3,5,7)}
        eligible={(2,1),(3,3),(4,5),(2,7)}
        self.assertEqual(c.cuts(cells,ingress,exits,eligible),[])
        self.assertEqual(c.minimum_vertex_cut(cells,ingress,exits,eligible),eligible)
        self.assertEqual(c.integrated_cuts(cells,ingress,exits,eligible)[0][1],tuple(sorted(eligible)))
        self.assertIsNone(c.minimum_vertex_cut(cells,ingress,exits,eligible-{(2,1)}))
        cells|={(x,9) for x in range(7)}
        self.assertIsNone(c.minimum_vertex_cut(cells,ingress|{(0,9)},exits|{(6,9)},eligible|{(3,9)}))

    def test_f12d_integrated_assets_engine_and_transient_retry(self):
        import io
        import struct
        import zlib
        from urllib.error import URLError
        import sinnoh_f12d_assets as a
        import sinnoh_f12d_integrated as i
        import sinnoh_source_download as dl
        sprites=a.build()
        self.assertEqual(len(sprites),5)
        self.assertEqual(len(set(sprites.values())),5)
        for raw in sprites.values():
            self.assertEqual(raw[:8],b"\x89PNG\r\n\x1a\n")
            self.assertEqual(struct.unpack_from(">II",raw,16),(128,128))
        code=b"reference"
        row=[1,b"reference",zlib.compress(code)]
        refs={"example":i.git_blob_id(code)}
        self.assertTrue(i.engine_reference_rows([row],refs)["reference_match"])
        self.assertFalse(i.engine_reference_rows([row,row],refs)["reference_match"])
        self.assertFalse(i.engine_reference_rows([row],{"example":"0"*40})["reference_match"])
        self.assertFalse(i.engine_reference_rows([row],refs)["local_engine_native_verified"])
        out=io.BytesIO();attempts=[];pauses=[]
        def fetch(kind,stream):
            attempts.append(kind);stream.write(b"partial" if len(attempts)==1 else b"verified")
            if len(attempts)==1:raise URLError("transient")
        dl.retry_download("maps",out,fetch=fetch,pause=pauses.append)
        self.assertEqual(out.getvalue(),b"verified")
        self.assertEqual(attempts,["maps","maps"])
        self.assertEqual(pauses,[1])
        # A runner may lose connectivity to the author redirect for a full
        # minute. Spread bounded retries without retaining partial bytes.
        out=io.BytesIO();attempts=[];pauses=[]
        def unavailable(kind,stream):
            attempts.append(kind);stream.write(b"partial")
            raise URLError("transient")
        with self.assertRaises(URLError):
            dl.retry_download("maps",out,fetch=unavailable,pause=pauses.append)
        self.assertEqual(attempts,["maps"]*5)
        self.assertEqual(pauses,[1,8,24,45])
        self.assertEqual(out.getvalue(),b"partial")
        attempts=[];pauses=[]
        def invalid(kind,stream):
            attempts.append(kind)
            raise ValueError("DOWNLOAD_SHA256_MISMATCH")
        with self.assertRaises(ValueError):
            dl.retry_download("maps",io.BytesIO(),fetch=invalid,pause=pauses.append)
        self.assertEqual(attempts,["maps"])
        self.assertEqual(pauses,[])

    def test_f12d_integrated_authorial_paths_and_lake_contracts(self):
        import sinnoh_f12d3_canonical_network as n
        import sinnoh_f12d_integrated as i
        a=(80,1,1);b=(80,2,1);c=(80,3,1);d=(80,2,2)
        parents={b:(a,(),"local"),c:(b,(),"local"),d:(b,(),"local")}
        plan=n.authorial_path_plan({c,d},parents,lambda p:int(p==b),lambda p:True)
        self.assertEqual(plan[2],{b})
        self.assertIsNone(n.authorial_path_plan({c,d},parents,lambda p:int(p==b),lambda p:False))
        types={"GALACTIC_ADMIN"};species={"GOLBAT","BRONZOR","TOXICROAK","PURUGLY"}
        self.assertEqual(i.lake_contract("VALOR",types,species,set())["name"],"Saturn")
        self.assertEqual(i.lake_contract("VERITY",types,species,set())["name"],"Mars")
        self.assertEqual(i.lake_contract("ACUITY",set(),set(),set())["kind"],"scene")
        self.assertIsNone(i.lake_contract("VALOR",types,species,{("GALACTIC_ADMIN","Saturn",15001)}))
        self.assertIsNone(i.lake_contract("VERITY",types,{"GOLBAT"},set()))
        if shutil.which("ruby"):
            code=(ROOT/"scripts/regions/SinnohF12D3Transaction.rb").read_text("utf-8")+"\n"+(ROOT/"scripts/regions/SinnohF12DIntegrated.rb").read_text("utf-8").replace("__LOCATIONS__","{}").replace("__SPECS__","{}").replace("__EDIT_CELLS__","[[473,1,1]]").replace("__CHASE_LANES__","[[472,1,0,473,1,31]]").replace("__CELESTIC_LANES__","[[473,0,14,458,3,4]]").replace("__SURF_ROUTES__","{}").replace("__NORTH_ROCK_EDGES__","[]").replace("__SURF_DRY_PORTALS__","{}")
            fixture=code+'''\ns={"current"=>"SINNOH","sinnoh_f12d_quest"=>%w[PASTORIA ROUTE_213 VALOR_BATTLE],"sinnoh_f12d3_quest"=>%w[SECRETPOTION_RECEIVED PSYDUCK_CLEARED]}\nm=BlueSinnohF12DIntegrated\nraise unless m.lake_allowed?(s,"VALOR",["MINE"])\nraise if m.lake_allowed?(s,"VERITY",["MINE"])\nraise if m.lake_allowed?(s,"VALOR",[])\ns[m::LAKE_LEDGER]=%w[VALOR VERITY]\nraise if m.lake_allowed?(s,"ACUITY",["MINE"])\nraise unless m.lake_allowed?(s,"ACUITY",["MINE","ICICLE"])\ns=Marshal.load(Marshal.dump(s))\nraise unless m.lake_allowed?(s,"ACUITY",["MINE","ICICLE"])\nraise if m.movement_allowed?(nil,[473,2,1],[473,1,1])\nraise if m.movement_allowed?(nil,[472,1,0],[473,1,31])\nraise if m.movement_allowed?(nil,[473,0,14],[458,3,4])\nraise unless m.movement_allowed?(s,[473,0,14],[458,3,4])\nraise unless m.movement_allowed?(nil,[473,2,1],[473,2,2])\n'''
            # Pass the full fixture via stdin; Windows process command-line
            # length is not a supported transport for a growing Ruby module.
            run=subprocess.run([shutil.which("ruby"),"-"],input=fixture,capture_output=True,text=True,encoding="utf-8",timeout=30)
            self.assertEqual(run.returncode,0,run.stderr)

    def test_f12d3_rock_network_rejects_perimeter_and_attributes_edits(self):
        import sinnoh_f12d3_canonical_network as n
        args=[(4,5),(10,10),(3225,0,0),(462,0,0),((0,),(4,)),((0,),(4,)),0,0,".",False,False]
        self.assertTrue(n.rock_network_match(*args))
        for index,value in ((0,(0,5)),(0,(9,5)),(2,(3226,0,0)),(3,(462,1,0)),(4,((0,),(7,))),(5,((4,),(4,))),(6,1),(7,1),(8,"#"),(9,True),(10,True)):
            other=list(args);other[index]=value
            self.assertFalse(n.rock_network_match(*other))
        a,b,c=(80,1,2),(80,1,3),(116,4,5)
        rows=n.edit_attribution({a,b,c},lambda p:p==b,{a})
        self.assertEqual(sum(x["count"] for x in rows),3)
        self.assertIn({"source_id":80,"kind":"full_wall","location":"seam_endpoint","count":1},rows)
        self.assertIn({"source_id":80,"kind":"directional","location":"interior","count":1},rows)

    def test_f12d3_rock_frontier_is_exact_and_never_converts_terrain(self):
        import sinnoh_f12d3_canonical_network as n
        args=[(57,25),(3225,0,0),(462,0,0),((0,),(4,)),((0,),(4,)),0,0,".",False,False]
        self.assertTrue(n.rock_frontier_match(*args))
        for index,value in ((0,(57,28)),(1,(3226,0,0)),(2,(462,1,0)),(3,((0,),(7,))),(4,((4,),(4,))),(5,1),(6,1),(7,"#"),(8,True),(9,True)):
            other=list(args);other[index]=value
            self.assertFalse(n.rock_frontier_match(*other))

    def test_f12d3_special_terrain_mask_only_diagnostic_never_opens_blocked_cells(self):
        import sinnoh_f12d3_canonical_network as n
        dry=((0,),(0,));special=((0,),(7,));blocked=((4,),(7,))
        self.assertEqual(n.guard_cell_kind(dry,dry,"."),"ordinary")
        self.assertEqual(n.guard_cell_kind(special,special,"."),"special_unverified")
        self.assertIsNone(n.guard_cell_kind(blocked,blocked,"."))
        self.assertIsNone(n.guard_cell_kind(special,dry,"."))
        self.assertIsNone(n.guard_cell_kind(special,special,"#"))
        self.assertIsNone(n.guard_cell_kind(special,special,".",occupied=True))
        self.assertIsNone(n.guard_cell_kind(special,special,".",protected=True))
        a,b,c,z=(0,0),(1,0),(2,0),(3,0)
        adj={a:[b],b:[a,c],c:[b,z],z:[c]}
        kinds={a:"ordinary",b:"special_unverified",c:"ordinary"}
        report=n.guard_local_paths({a:(2,1,3,10)},{c,z},lambda q:adj[q],kinds.get)
        self.assertEqual(report[0]["cost"],[1,2,1,3,12])
        self.assertEqual(report[0]["special_cells"],[list(b)])
        self.assertIsNone(report[1]["cost"])

    def test_f12d3_canonical_frontier_reports_shared_blocker(self):
        import sinnoh_f12d3_canonical_network as n
        a,b,c=(116,0,0),(116,1,0),(116,2,0)
        adj={a:[b],b:[a,c],c:[b]}
        report=n.frontier_summary({a},{c},lambda q:adj[q],lambda q:"protected")
        self.assertEqual(report["overlap"],0)
        self.assertEqual(report["shared_boundary_count"],1)
        self.assertEqual(report["shared_boundary"],[{"position":list(b),"reason":"protected"}])
        self.assertEqual(report["forward_counts"],{"protected":1})
        self.assertEqual(report["reverse_counts"],{"protected":1})

    def test_f12d3_original_network_uses_component_edges_not_map_names(self):
        import sinnoh_f12d3_original_network as n
        a,b,c,e=(1,0),(2,0),(2,1),(3,0)
        r=(1,"E",0,2,"W",0);s=(2,"E",0,3,"W",0)
        d,p=n.component_paths({a:{(b,r,False)},c:{(e,s,False)}},[a])
        self.assertNotIn(e,d)
        self.assertEqual(d[b],(1,1))
        d,p=n.component_paths({a:{(b,r,False)},b:{(e,s,True)}},[a])
        self.assertEqual(d[e],(1,2))
        self.assertEqual(len(n.trace(e,p)),2)

    def test_f12d3_directional_network_preserves_forbidden_edges(self):
        import sinnoh_f12d3_dry_network as n
        dry=((0,),(0,));partial=((2,),(0,));wall=((15,),(0,));special=((2,),(1,))
        self.assertTrue(n.dry_partial(partial,partial))
        self.assertFalse(n.dry_partial(wall,wall))
        self.assertFalse(n.dry_partial(special,special))
        self.assertFalse(n.dry_partial(partial,dry))
        self.assertFalse(n.permitted_step(partial,dry,(-1,0),True,False))
        self.assertTrue(n.permitted_step(partial,dry,(1,0),True,False))
        shapes={(0,1):dry,(1,1):partial,(2,1):dry}
        after={q:dry for q in shapes}
        self.assertFalse(n.new_dry_edges_allowed(shapes,after,{(1,1)},{(1,1)},set()))
        self.assertTrue(n.new_dry_edges_allowed(shapes,after,{(1,1)},{(1,1)},{(0,1)}))

    def test_f12d3_dry_network_requires_connected_approaches(self):
        import sinnoh_f12d3_dry_network as n
        nodes={(1,0,0):0,(1,1,0):1,(2,0,0):0}
        edges={(1,0,0):[(1,1,0)],(1,1,0):[(1,0,0),(2,0,0)],(2,0,0):[(1,1,0)]}
        d,p=n.search([(1,0,0)],lambda q:edges[q],nodes.get)
        self.assertEqual(d[(2,0,0)],(1,2))
        self.assertEqual(n.trace((2,0,0),p),[(1,0,0),(1,1,0),(2,0,0)])
        d,p=n.search([(1,0,0)],lambda q:edges[q],lambda q:None if q==(1,1,0) else nodes.get(q))
        self.assertNotIn((2,0,0),d)
        self.assertIsNone(n.endpoint((2,0,0),d,p,0,[(1,1,0)]))
        self.assertEqual(n.endpoint((1,1,0),d,p,1,[(1,0,0)]),((1,1),[(1,0,0),(1,1,0)]))

    def test_f12d3_dry_recovery_minimizes_edits_and_protects_terrain(self):
        import sinnoh_f12d3_dry_recovery as d
        dry=((0,),(0,));wall=((15,),(0,));water=((15,),(1,))
        shapes={(x,1):dry for x in range(5)}
        shapes[2,1]=wall
        dist,prev=d.path_search(shapes,shapes,{(0,1)},set(),set(),(5,3))
        self.assertEqual(dist[4,1],(1,4))
        self.assertEqual(d.witness((4,1),prev,shapes)[1],[(2,1)])
        for occupied,protected in (({(2,1)},set()),(set(),{(2,1)})):
            dist,_=d.path_search(shapes,shapes,{(0,1)},occupied,protected,(5,3))
            self.assertNotIn((4,1),dist)
        src=dict(shapes);src[2,1]=water
        dist,_=d.path_search(shapes,src,{(0,1)},set(),set(),(5,3))
        self.assertNotIn((4,1),dist)

    def test_f12d3_celestic_cut_rejects_bypass_and_protected_positions(self):
        import sinnoh_f12d3_celestic_cut as c
        cells={(x,y) for x in range(5) for y in range(4)}
        line={(2,y) for y in range(4)}
        self.assertEqual(c.cuts(cells,{(0,0)},{(4,0)},line),[(8,tuple(sorted(line)))])
        self.assertEqual(c.cuts(cells|{(x,4) for x in range(5)},{(0,0)},{(4,0)},line),[])
        self.assertEqual(c.cuts(cells,{(0,0)},{(4,0)},line-{(2,0)}),[])
        self.assertEqual(c.cuts(cells,{(0,0),(4,1)},{(4,0)},line),[])

    def test_f12d3_alternate_reserves_both_sides_and_component_continuity(self):
        import sinnoh_f12d3_alternate_route212 as a
        dims={1:(4,4),2:(4,4),3:(4,4)}
        self.assertTrue(a.reserved((1,"E",0,2,"W",0),[(3,"E",0,2,"W",0)],dims))
        self.assertFalse(a.reserved((1,"E",0,2,"W",0),[(3,"E",0,2,"W",5)],dims))
        self.assertEqual(a.offsets({2,3},{0,1}),[1,2,3])
        self.assertEqual(a.reachable({(1,0):{(2,0)},(2,1):{(3,0)}},{(1,0)}),{(1,0),(2,0)})

    def test_f12d3_future_topology_reserves_full_intervals(self):
        import sinnoh_f12d3_authored_offset as a
        dims={80:(98,87),219:(64,67),126:(104,72),223:(134,38)}
        candidates=[{"offset_east":0,"offset_west":49,"reaches_segment2":True,
            "lanes":[{"east_y":2,"west_y":51},{"east_y":3,"west_y":52}]}]
        competitors=[[126,"W",0,80,"E",0],[223,"E",0,219,"W",34]]
        edges=[{"source_record":competitors[0],"matching_walkable_axes":[45,46]},
               {"source_record":competitors[1],"matching_walkable_axes":[12,13,14,15,16]}]
        report=a.competing_side_report(candidates,competitors,dims,edges)
        self.assertEqual(len(report),1)
        self.assertFalse(report[0]["activation_allowed"])
        self.assertTrue(all(x["geometric_overlap"] for x in report[0]["competing_sides"]))
        self.assertTrue(all(x["dry_overlap"]==[] for x in report[0]["competing_sides"]))
        unknown=a.competing_side_report(candidates,competitors,dims,[])
        self.assertFalse(unknown[0]["activation_allowed"])
        self.assertTrue(all(x["dry_overlap"] is None for x in unknown[0]["competing_sides"]))

    def test_f12d3_all_aligned_lanes_are_counted(self):
        import sinnoh_f12d3_gated_alignment as g
        row=(1,"E",0,2,"W",1)
        self.assertEqual(g.all_lanes(row,{1:{(2,0):0,(2,1):0},2:{(0,1):0,(0,2):0}},
            {1:(3,3),2:(3,3)}),[(0,(2,0),(0,1)),(1,(2,1),(0,2))])

    def test_f12d3_topology_is_not_walk_witness(self):
        import sinnoh_f12d3_expanded_evidence as f
        self.assertEqual(f.topology_path({1:{2},2:{3}}, {1},3),[1,2,3])
        self.assertIsNone(f.topology_path({1:{2}}, {1},3))

    def test_f12d_exact_edge_axes_and_source_walkability(self):
        import sinnoh_f12d_seams as seams
        self.assertEqual(list(seams.aligned_axes("E",1,(64,67),"W",0,(102,70))),list(range(66)))
        self.assertEqual(list(seams.aligned_axes("N",32,(102,70),"S",0,(64,56))),list(range(64)))
        self.assertEqual(seams.point(0,"E",1,(64,67)),(63,1))
        self.assertEqual(seams.point(0,"W",0,(102,70)),(0,0))
        self.assertEqual(seams.point(63,"N",32,(102,70)),(95,0))
        self.assertEqual(seams.point(63,"S",0,(64,56)),(63,55))
        self.assertEqual(list(seams.aligned_axes("E",100,(3,3),"W",0,(3,3))),[])
        plain={"in_bounds":True,"terrain_tags":[0],"passage_masks":[0],"ordinary_walkable":True}
        grass={"in_bounds":True,"terrain_tags":[0,2],"passage_masks":[0,0],"ordinary_walkable":True}
        wall={"in_bounds":True,"terrain_tags":[0],"passage_masks":[4],"ordinary_walkable":False}
        water={"in_bounds":True,"terrain_tags":[7],"passage_masks":[0],"ordinary_walkable":False}
        self.assertTrue(seams.lane_allowed(plain,grass,plain,grass,False,False))
        self.assertFalse(seams.lane_allowed(plain,grass,plain,grass,True,False))
        self.assertFalse(seams.lane_allowed(plain,grass,plain,grass,False,True))
        self.assertFalse(seams.lane_allowed(wall,plain,plain,plain,False,False))
        self.assertFalse(seams.lane_allowed(water,plain,water,plain,False,False))
        self.assertFalse(seams.lane_allowed(plain,plain,grass,plain,False,False))

    def test_f12d_pastoria_requires_exact_144_map_baseline(self):
        import sinnoh_f12d_pastoria_preview as d
        self.assertEqual(d.ORDER,("PASTORIA","ROUTE_213","VALOR_BATTLE"))
        self.assertEqual(d.TEAM,(("CROAGUNK",31),))
        with self.assertRaisesRegex(ValueError,"F12D_REQUIRES_144_BASELINE"):
            d.preview({}, {}, {}, ROOT)
        with self.assertRaisesRegex(ValueError,"F12D_REQUIRES_144_BASELINE"):
            d.audit({}, {}, Path("missing"))
        
    @unittest.skipUnless(shutil.which("ruby"),"Requires Ruby runtime")
    def test_f12d_ruby_order_gates_and_victory(self):
        source=(ROOT/"scripts/regions/SinnohF12D.rb").read_text("utf-8").replace(
            "__F12D_LOCATIONS__", '{"PASTORIA"=>[462,3,3],"ROUTE_213"=>[490,3,3],"VALOR_BATTLE"=>[528,3,3]}').replace(
            "__F12D_SPEC__", '["GALACTIC_GRUNT","Grunt",14001,528,[["CROAGUNK",31]]]')
        fixture=r'''
module BlueSinnohF12C3
  ORDER=%w[GRUNT_1 GRUNT_2 GRUNT_3 JUPITER RESCUE BICYCLE]
  def self.state; $private ? $state : nil; end
  def self.history(s); s["jupiter"]; end
  def self.mars_complete?(s); true; end
end
module BlueRegions
  def self.local_achievements(s,region); $badges; end
end
module BlueKantoTitle
  def self.sinnoh_experimental_barry_compiled?; $compiled; end
end
module BlueSinnohF10B
  def self.valid_team?(spec); $valid && spec[4]==[["CROAGUNK",31]]; end
end
module BlueSinnohPilot
  def self.profile_error(*args); raise args.last; end
end
module BlueCampaign
  module Teams; end
  def self.active?; $scaled; end
end
class Battle
  prepend BlueCampaign::Teams
end
module TrainerBattle
  def self.start_core(*args)
    raise "wrong identity" unless args==[[:GALACTIC_GRUNT,"Grunt",14001]]
    $calls+=1
    $result
  end
end
def _INTL(s); s; end
def pbMessage(s); end
Mon=Struct.new(:hp) { def egg?; false; end }
$player=Struct.new(:party).new([Mon.new(10)])
$game_player=Struct.new(:x,:y).new(3,4)
$game_map=Struct.new(:map_id).new(462)
$game_temp=Struct.new(:waiting_trainer,:battle_rules).new(nil,{})
$private=true;$compiled=true;$valid=true;$scaled=true;$calls=0;$result=2
$state={"jupiter"=>[]};$badges=[]
load ARGV[0]
m=BlueSinnohF12D
raise "unearned" if m.interact("PASTORIA")
$state["jupiter"]=BlueSinnohF12C3::ORDER
raise "badge missing" if m.interact("PASTORIA")
$badges=["FEN"]
$compiled=false
raise "compile missing" if m.interact("PASTORIA")
$compiled=true
$game_map.map_id=528
raise "out of order" if m.interact("VALOR_BATTLE")
$game_map.map_id=462
raise "pastoria" unless m.interact("PASTORIA")
$game_map.map_id=490
raise "route" unless m.interact("ROUTE_213")
$game_map.map_id=528
$scaled=false
raise "unscaled battle" if m.interact("VALOR_BATTLE")
$scaled=true
$valid=false
raise "invalid team" if m.interact("VALOR_BATTLE")
$valid=true
raise "defeat accepted" if m.interact("VALOR_BATTLE")
raise "defeat persisted" unless $state[m::LEDGER]==m::ORDER.first(2)
$result=1
raise "win rejected" unless m.interact("VALOR_BATTLE")
raise "not saved" unless $state[m::LEDGER]==m::ORDER
$state=Marshal.load(Marshal.dump($state))
raise "repeat rejected" unless m.interact("VALOR_BATTLE")
raise "duplicate battle" unless $calls==2
$private=false
raise "outside QA" if m.interact("VALOR_BATTLE")
puts "F12D_ORDER_GATES_VICTORY_FIXTURE_OK"
'''
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"F12D.rb";path.write_text(source,encoding="utf-8")
            result=subprocess.run(["ruby","-e",fixture,str(path)],capture_output=True,text=True,encoding="utf-8")
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn("F12D_ORDER_GATES_VICTORY_FIXTURE_OK",result.stdout)

    def test_f12c3_requires_geometry_and_preserves_candidate_scope(self):
        import sinnoh_f12c3_jupiter_candidate as j
        self.assertEqual([r[0] for r in j.ROWS],["GRUNT_1","GRUNT_2","GRUNT_3","JUPITER","RESCUE","BICYCLE"])
        self.assertEqual(j.ROWS[3][3],[["ZUBAT",21],["SKUNTANK",23]])
        for role in ("galactic_jupiter","galactic_rescue","galactic_grunt"):
            self.assertEqual(j.pv.dims(j.npc.authored_sheet(role)),(128,128))
        self.assertNotEqual(j.npc.authored_sheet("galactic_jupiter"),j.npc.authored_sheet("galactic_rescue"))
        delta,report,plugin=j.build({}, {}, {}, {}, set(),set(),set(),set(),ROOT)
        self.assertFalse(delta)
        self.assertFalse(plugin)
        self.assertEqual(report["reason"],"requires_valid_144_map_preview")
        self.assertFalse(report["runtime_install_enabled"])

    def test_f12c4_install_blocked_without_baseline_and_mars(self):
        import sinnoh_f12c4_install as install
        self.assertEqual(len(install.ALL),144)
        blobs={"unchanged":b"x"}
        result,mapping,components,report,plugin=install.append(blobs,{}, {}, {}, {},Path("unused"),ROOT,{})
        self.assertIs(result,blobs)
        self.assertFalse(plugin)
        self.assertFalse(report["runtime_install_enabled"])
        self.assertEqual(report["reason"],"requires_140_baseline")

    def test_f11a_gym_contract_and_collision_guards(self):
        import sinnoh_f11a_gym as g
        self.assertEqual(len(g.roster(ROOT)),8)
        self.assertEqual(g.exact_leader_type({"LEADER_ROARK"}),"LEADER_ROARK")
        self.assertIsNone(g.exact_leader_type({"HIKER"}))
        self.assertIsNone(g.exact_leader_type({"LEADER_ROARK","LEADER_Roark"}))
        self.assertEqual(g.allocate({"a":442},{443},{444:None}),445)
        self.assertIsNone(g.allocate({},set(range(442,600)),{}))
        self.assertEqual(g.pv.dims(g.tileset_png()),(256,32))

    @unittest.skipUnless(shutil.which("ruby"),"Requires Ruby runtime")
    def test_f11a_ruby_only_confirmed_victory_awards_local_badge_once(self):
        source=(ROOT/"scripts/regions/SinnohF11A.rb").read_text("utf-8").replace(
            "__F11A_SPEC__", '["LEADER_ROARK","Roark",11001,580,[["GEODUDE",12],["ONIX",12],["CRANIDOS",14]]]')
        fixture=r'''
module BlueSinnohExperimental
  def self.private_copy?; $private; end
end
module BlueSinnohPilot
  def self.regional_state; $state; end
  def self.profile_error(*args); raise args.last; end
end
module BlueRegions
  def self.valid_sinnoh_badges?(s);s["current"]=="SINNOH" && s["badges"].is_a?(Array);end
  def self.local_achievements(s,r);s["badges"];end
  def self.award(s,r,b);return false if s["badges"].include?(b);s["badges"] << b;true;end
end
module BlueKantoTitle
  def self.sinnoh_experimental_barry_compiled?;true;end
end
module BlueCampaign
  module Teams;end
  def self.active?; $campaign;end
end
class Battle;prepend BlueCampaign::Teams;end
module BlueStory
  def self.regional_first_boss?(a);a.first.trainer_type=="LEADER_ROARK";end
end
module BlueSinnohF10B
  def self.valid_team?(s);$compiled;end
end
module TrainerBattle
  def self.start_core(*args);$calls+=1;$outcome;end
end
def _INTL(s);s;end
def pbMessage(s);end
Mon=Struct.new(:hp) {def egg?;false;end}
$player=Struct.new(:party).new([Mon.new(10)])
$game_map=Struct.new(:map_id).new(580)
$game_temp=Struct.new(:waiting_trainer,:battle_rules).new(nil,{})
$private=true;$campaign=true;$compiled=true;$calls=0
$state={"current"=>"SINNOH","badges"=>[],"native"=>[false],"hm"=>[]}
load ARGV[0]
[2,3,nil].each do |result|
  $outcome=result
  raise "invalid award" if BlueSinnohF11A.battle
end
raise "mutated" unless $state["badges"].empty?
$compiled=false;$outcome=1
raise "uncompiled" if BlueSinnohF11A.battle
$compiled=true;$campaign=false
raise "unscaled" if BlueSinnohF11A.battle
$campaign=true
raise "win" unless BlueSinnohF11A.battle
raise "badge" unless $state["badges"]==["COAL"]
raise "native changed" unless $state["native"]==[false] && $state["hm"].empty?
before=$calls
raise "repeat" unless BlueSinnohF11A.battle
raise "duplicate" unless $calls==before && $state["badges"]==["COAL"]
$private=false
raise "outside QA" if BlueSinnohF11A.battle
puts "F11A_LOCAL_BADGE_WIN_ONLY_OK"
'''
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"F11A.rb";path.write_text(source,encoding="utf-8")
            result=subprocess.run(["ruby","-e",fixture,str(path)],capture_output=True,text=True,encoding="utf-8")
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn("F11A_LOCAL_BADGE_WIN_ONLY_OK",result.stdout)

    def test_f10c_authored_sheets_and_safe_placement(self):
        import sinnoh_f10c_npcs as n
        self.assertEqual(n.pv.dims(n.authored_sheet("route_resident")),(128,128))
        self.assertNotEqual(n.authored_sheet("route_resident"),n.authored_sheet("interior_resident"))
        self.assertEqual(n.authored_sheet("route_resident"),n.authored_sheet("route_resident"))
        points={(x,y) for x in range(4) for y in range(4)}
        self.assertTrue(n.safe_cell(points,(1,1),set(),set()))
        self.assertFalse(n.safe_cell(points,(1,1),{(1,2)},set()))
        self.assertFalse(n.safe_cell(points,(1,1),set(),{(2,1)}))
        self.assertFalse(n.safe_cell({(0,0),(1,0),(2,0)},(1,0),set(),set()))

    @unittest.skipUnless(shutil.which("ruby"),"Requires Ruby runtime")
    def test_f10c_ruby_dialogue_scoped_and_no_save_mutation(self):
        source=(ROOT/"scripts/regions/SinnohF10C.rb").read_text("utf-8").replace(
            "__F10C_ROWS__", '[["F10C_42_28",[469,1028,["Olá!","Boa viagem!"]]]]')
        fixture=r'''
module BlueSinnohExperimental
  def self.private_copy?; $private; end
end
module BlueSinnohPilot
  def self.regional_state; $state; end
  def self.profile_error(*args); raise args.last; end
end
def _INTL(s);s;end
def pbMessage(s);$messages << s;end
$private=true;$state={"existing"=>[1,2]};$messages=[]
$game_map=Struct.new(:map_id).new(469)
load ARGV[0]
before=Marshal.dump($state)
raise "talk rejected" unless BlueSinnohF10C.talk("F10C_42_28")
raise "messages" unless $messages==["Olá!","Boa viagem!"]
raise "state mutated" unless Marshal.dump($state)==before
raise "unknown key" if BlueSinnohF10C.talk("unknown")
$game_map.map_id=474
raise "wrong map" if BlueSinnohF10C.talk("F10C_42_28")
$game_map.map_id=469;$private=false
raise "outside QA" if BlueSinnohF10C.talk("F10C_42_28")
raise "extra messages" unless $messages.length==2
puts "F10C_DIALOGUE_SCOPE_OK"
'''
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"F10C.rb";path.write_text(source,encoding="utf-8")
            result=subprocess.run(["ruby","-e",fixture,str(path)],capture_output=True,text=True,encoding="utf-8")
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn("F10C_DIALOGUE_SCOPE_OK",result.stdout)

    def test_f10b8_directional_passage_requires_both_bits(self):
        import sinnoh_f10b7_field_audit as g
        self.assertTrue(g.step_allowed(8,0,(1,0)))
        self.assertFalse(g.step_allowed(8,0,(0,-1)))
        self.assertFalse(g.step_allowed(0,8,(0,1)))
        self.assertFalse(g.step_allowed(4,0,(1,0)))
        self.assertFalse(g.step_allowed(0,2,(1,0)))
        self.assertFalse(g.step_allowed(15,0,(0,1)))
        points={(0,0),(1,0),(2,0)}
        index,groups=g.index_components(points,{(0,0):0,(1,0):4,(2,0):0})
        self.assertEqual(len(groups),2)
        self.assertEqual(index[(0,0)],index[(1,0)])
        self.assertNotEqual(index[(1,0)],index[(2,0)])
        self.assertEqual(g.directional_component(points,(2,0),{(0,0):0,(1,0):4,(2,0):0}),{(2,0)})

    def test_f10b8_reachable_cells_and_unknown_event_rejection(self):
        import sinnoh_f10b_trainers as f
        from build_johto_events import ruby
        index={10:{(0,0):0,(1,0):0,(4,4):1},11:{(2,2):0}}
        self.assertEqual(f.reached_cells(index,{(10,0)}),{(10,0,0),(10,1,0)})
        self.assertEqual(f.reached_cells(index,{(11,0)}),{(11,2,2)})
        event=ruby("RPG::Event",pages=[])
        self.assertFalse(f.ordinary_event_shape(event))
        self.assertEqual(set(f.F10B8_ORIGINS.values()),{"SINNOH_ROUTE_206","SINNOH_ETERNA_CITY"})
        self.assertNotIn((79,33),f.F10B8_ORIGINS)
        self.assertNotIn((80,1),f.F10B8_ORIGINS)

    def test_f10b7_component_closure_and_inert_gate_shapes(self):
        import sinnoh_f10b7_field_audit as g
        from build_johto_events import ruby
        points={(0,0),(1,0),(3,0),(3,1)}
        index,groups=g.index_components(points)
        self.assertEqual(len(groups),2)
        self.assertNotEqual(index[(0,0)],index[(3,0)])
        edges={(1,0):{(2,0)},(2,0):{(3,1)}}
        self.assertEqual(g.closure(edges,{(1,0)}),{(1,0),(2,0),(3,1)})
        self.assertNotIn((1,0),g.closure(edges,{(2,0)}))
        event=ruby("RPG::Event",pages=[ruby("RPG::Event::Page",list=[
            ruby("RPG::EventCommand",code=111,parameters=[12,b"PBDayNight.isMorning? && pbRockSmash"]),
            ruby("RPG::EventCommand",code=355,parameters=[b"pbMountBike; private_text_not_exported"]),
            ruby("RPG::EventCommand",code=101,parameters=[b"morning"])])])
        shape=g.gate_shape(event)
        self.assertEqual(shape[0]["script_gate_tokens"],{"rock_smash":1,"morning":1,"time":1,"bicycle":1})
        self.assertNotIn("private_text_not_exported",json.dumps(shape))
        self.assertEqual(shape[0]["conditional_types"],{12:1})

    def test_f10b6_authored_sheet_png_integrity_and_animation(self):
        import sinnoh_f10b_trainers as f
        import zlib
        raw=f.kath_authored_sprite()
        self.assertEqual(raw,f.kath_authored_sprite())
        self.assertEqual(f.pv.dims(raw),(128,128))
        i=8;idat=b"";tags=[]
        while i<len(raw):
            length=struct.unpack_from(">I",raw,i)[0]
            tag=raw[i+4:i+8];data=raw[i+8:i+8+length]
            self.assertEqual(struct.unpack_from(">I",raw,i+8+length)[0],zlib.crc32(tag+data)&0xffffffff)
            tags.append(tag)
            if tag==b"IDAT":idat+=data
            i+=12+length
        self.assertEqual(tags,[b"IHDR",b"IDAT",b"IEND"])
        decoded=zlib.decompress(idat)
        self.assertEqual(len(decoded),128*(1+128*4))
        rows=[decoded[y*513+1:(y+1)*513] for y in range(128)]
        self.assertTrue(all(decoded[y*513]==0 for y in range(128)))
        sheets=[]
        for fy in range(4):
            frames=[]
            for fx in range(4):
                frame=b"".join(row[fx*128:(fx+1)*128] for row in rows[fy*32:(fy+1)*32])
                self.assertTrue(any(frame[i]==255 for i in range(3,len(frame),4)))
                self.assertTrue(any(frame[i]==0 for i in range(3,len(frame),4)))
                frames.append(frame)
            self.assertGreaterEqual(len(set(frames)),3)
            sheets.append(frames[0])
        self.assertEqual(len(set(sheets)),4)

    def test_f10b5_access_witness_requires_actual_entry_and_non_cut_cell(self):
        import sinnoh_f10b_trainers as f
        points={(0,0),(1,0),(0,1),(1,1),(5,5),(6,5),(5,6),(6,6)}
        self.assertIsNone(f.witness_component(points,[("QA_EXISTING_ARRIVAL",(0,0))],(5,5))[0])
        witness,reached=f.witness_component(points,[("EXISTING_STATIC_PORTAL",(6,6))],(5,5))
        self.assertEqual(witness["entry"],[6,6])
        self.assertEqual(len(reached),4)
        self.assertIsNone(f.witness_component({(0,0),(1,0),(2,0)},[("QA_EXISTING_ARRIVAL",(0,0))],(1,0))[0])
        self.assertIsNone(f.witness_component(points,[("EXISTING_STATIC_PORTAL",(5,4))],(5,5))[0])
        self.assertIsNone(f.witness_component(points,[("EXISTING_STATIC_PORTAL",(6,6))],(4,5))[0])

    def test_f10b5_local_art_rejects_ambiguous_and_invalid_files(self):
        import sinnoh_f10b_trainers as f
        raw=b"\x89PNG\r\n\x1a\n"+struct.pack(">I",13)+b"IHDR"+struct.pack(">II",256,256)+b"\x08\x06\x00\x00\x00"+b"\x00"*4
        with tempfile.TemporaryDirectory() as td:
            base=Path(td);folder=base/"Graphics"/"Characters";folder.mkdir(parents=True)
            (folder/"trainer_BIRDKEEPER_F.png").write_bytes(raw)
            data,provenance,labels=f.strict_local_art(base,"BIRDKEEPER")
            self.assertEqual(data,raw)
            self.assertEqual(provenance,"CLASS_EQUIVALENT_LOCAL_VERIFIED_FILENAME")
            (folder/"trainer_BIRDKEEPER.png").write_bytes(raw)
            self.assertIsNone(f.strict_local_art(base,"BIRDKEEPER")[0])
            (folder/"trainer_BIRDKEEPER_F.png").unlink()
            (folder/"trainer_BIRDKEEPER.png").write_bytes(b"not png")
            self.assertIsNone(f.strict_local_art(base,"BIRDKEEPER")[0])

    def test_f10b3_sean_explicit_variant_and_kath_alias(self):
        import io,zipfile
        import sinnoh_f10b_trainers as f
        from build_johto_events import ruby
        raw=b"\x89PNG\r\n\x1a\n"+struct.pack(">I",13)+b"IHDR"+struct.pack(">II",256,256)+b"\x08\x06\x00\x00\x00"+b"\x00"*4
        def archive(names):
            b=io.BytesIO()
            with zipfile.ZipFile(b,"w") as z:
                for name in names:z.writestr(f.pv.OW_ROOT+name,raw)
            b.seek(0)
            return zipfile.ZipFile(b)
        e=ruby("RPG::Event",pages=[])
        with archive([]) as donor,archive(f.SEAN_ART) as ow:
            self.assertIsNone(f.resolve_sprite(donor,ow,e,"BLACKBELT")[0])
            data,kind,labels=f.resolve_sprite(donor,ow,e,"BLACKBELT",selected_variant=f.SEAN_ART[0])
            self.assertEqual(data,raw)
            self.assertEqual(kind,"CLASS_EQUIVALENT_PROJECT_SELECTED")
            self.assertIsNone(f.resolve_sprite(donor,ow,e,"BLACKBELT",selected_variant=f.SEAN_ART[1])[0])
        with archive([]) as donor,archive([*f.SEAN_ART,"NPC_009_Black_Belt.png"]) as ow:
            self.assertIsNone(f.resolve_sprite(donor,ow,e,"BLACKBELT",selected_variant=f.SEAN_ART[0])[0])
        event=ruby("RPG::Event",pages=[ruby("RPG::Event::Page",list=[
            ruby("RPG::EventCommand",code=111,parameters=[12,b'pbTrainerBattle(PBTrainers::BIRDKEEPER,"Kath",_I("Lost"))'])])])
        self.assertIsNone(f.identity(event,79,2)[0])
        spec,why=f.identity(event,79,3)
        self.assertIsNone(why)
        self.assertEqual(spec[1],"Kath")
        self.assertEqual(spec[3],[("NOCTOWL",34)])
        self.assertIsNone(f.identity(event,42,3)[0])

    def test_f10b_identity_and_connectivity(self):
        import sinnoh_f10b_trainers as f
        from build_johto_events import ruby
        def event(script,code=111):
            return ruby("RPG::Event",pages=[ruby("RPG::Event::Page",list=[
                ruby("RPG::EventCommand",code=code,parameters=[12,script])])])
        spec,why=f.identity(event(b'pbTrainerBattle(PBTrainers::HIKER,"Kevin",_I("Lost"))'),42)
        self.assertIsNone(why)
        self.assertEqual(spec[1],"Kevin")
        self.assertEqual(len(spec[3]),4)
        self.assertIsNone(f.identity(event(b'TrainerBattle.start(:HIKER,"Fake")'),42)[0])
        self.assertIsNone(f.identity(event(b'TrainerBattle.start(:HIKER,"Kevin")',101),42)[0])
        self.assertIsNone(f.identity(event(b'TrainerBattle.start(:HIKER,"Kevin"); TrainerBattle.start(:HIKER,"Justin")'),42)[0])
        self.assertIsNone(f.identity(event(b'TrainerBattle.start(:CAMPER,"Anthony")'),42)[0])
        self.assertFalse(f.non_cut({(0,0),(1,0),(2,0)},(1,0)))
        self.assertTrue(f.non_cut({(0,0),(1,0),(0,1),(1,1)},(0,0)))

    def test_f10a_inert_event_classification(self):
        import sinnoh_f10a_inventory as f
        def obj(**attrs):
            return RubyObject("fixture",{"@"+k:v for k,v in attrs.items()})
        condition=obj(switch1_valid=False,switch2_valid=False,variable_valid=False,self_switch_valid=False)
        def ev(codes,name=b"NPC",trigger=0,cond=condition,sprite=b"fixture"):
            page=obj(condition=cond,move_type=0,trigger=trigger,graphic=obj(character_name=sprite),
                     list=[obj(code=c,indent=0,parameters=p) for c,p in codes])
            return obj(name=name,pages=[page],x=1,y=1)
        dialogue=f.classify(ev([(101,[b"PRIVATE_TEXT"]),(0,[])]))
        self.assertEqual(dialogue["kind"],"simple_dialogue_candidate")
        self.assertNotIn("PRIVATE_TEXT",json.dumps(dialogue))
        trainer=f.classify(ev([(355,[b"pbTrainerBattle(:LASS, 'PRIVATE_NAME')"]),(0,[])]))
        self.assertEqual(trainer["kind"],"trainer_candidate")
        self.assertNotIn("PRIVATE_NAME",json.dumps(trainer))
        self.assertEqual(f.classify(ev([(201,[0,2,3,4,2,0]),(0,[])]))["kind"],"transfer_or_story")
        self.assertEqual(f.classify(ev([(101,[]),(0,[])],trigger=3))["kind"],"other_sprite_event")
        self.assertEqual(f.classify(ev([(101,[]),(0,[])],sprite=b""))["kind"],"other_event")
        self.assertEqual(f.classify(ev([(355,[b"give_item()"]),(0,[])]))["kind"],"other_sprite_event")
        self.assertEqual(f.classify(ev([(101,[]),(0,[])],cond=obj(switch1_valid=True)))["kind"],"other_sprite_event")
        self.assertEqual(f.classify(ev([(0,[])],name=b"Trainer(3)"))["kind"],"trainer_candidate")

    def test_f09d_relative_weights_preserve_slots_and_reject_invalid_species(self):
        f=exp.f09d_relative
        table={"rate":21,"slots":[(20,"STARLY",2,4),(45,"BIDOOF",2,4)]}
        self.assertIsNone(f.validate_relative("Land",table,{"STARLY","BIDOOF"}))
        self.assertEqual(f.validate_relative("Land",table,{"STARLY"}),"missing_local_species")
        self.assertEqual(f.validate_relative("Land",{"rate":21,"slots":[(65,"ROTOM",4,5)]},{"ROTOM"}),"special_species")
        self.assertEqual(f.validate_relative("Land",{"rate":21,"slots":[(0,"STARLY",4,5)]},{"STARLY"}),"invalid_slot")
        self.assertEqual(f.validate_relative("Land",{"rate":0,"slots":[(65,"STARLY",4,5)]},{"STARLY"}),"invalid_rate")
        self.assertEqual(f.validate_relative("PokeRadar",table,{"STARLY","BIDOOF"}),"unsupported_method")
        self.assertEqual(table["slots"],[(20,"STARLY",2,4),(45,"BIDOOF",2,4)])
        self.assertEqual(len(f.gaps({"X":{"methods":["CaveMorning","CaveNight"]}})),1)
        self.assertEqual(f.gaps({"X":{"methods":["CaveMorning","CaveNight","Cave"]}}),[])

    def test_f09c_exact_proportions_no_rounding(self):
        f=exp.f09c_refinement
        table={"rate":21,"slots":[(20,"STARLY",2,4),(30,"BIDOOF",2,4)]}
        self.assertEqual(f.exact_weights(table),{"rate":21,"slots":[(40,"STARLY",2,4),(60,"BIDOOF",2,4)]})
        self.assertEqual(table["slots"][0][0],20)
        self.assertIsNone(f.exact_weights({"rate":21,"slots":[(1,"STARLY",2,4),(2,"BIDOOF",2,4)]}))
        self.assertIsNone(f.exact_weights({"rate":21,"slots":[(0,"STARLY",2,4)]}))
        self.assertIsNone(f.exact_weights({"rate":21,"slots":[]}))
        self.assertIsNone(f.exact_weights({"rate":21,"slots":[(101,"STARLY",2,4)]}))

    def test_f09b_parser_and_append_preserve_tables(self):
        f=exp.f09b_original
        raw=b"[004]\nLand,21\n    100,STARLY,2,4\n"
        tables,issues=f.parse(raw)
        self.assertFalse(issues)
        self.assertIsNone(f.valid_table("Land",tables[(4,0)]["methods"]["Land"],{"STARLY"}))
        self.assertEqual(f.valid_table("Land",tables[(4,0)]["methods"]["Land"],set()),"missing_local_species")
        self.assertEqual(f.valid_table("Land",{"rate":21,"slots":[(100,"ROTOM",10,10)]},{"ROTOM"}),"special_species")
        self.assertEqual(f.valid_table("Land",{"rate":21,"slots":[(90,"STARLY",2,4)]},{"STARLY"}),"weight_total_not_100")
        legacy,_=f.parse(b"[004]\n25,10,10\nLand\nSTARLY,2,4\n")
        self.assertTrue(legacy[(4,0)]["invalid"])
        duplicate,_=f.parse(raw+b"Land,21\n    100,STARLY,2,4\n")
        self.assertTrue(duplicate[(4,0)]["invalid"])
        out=f.append_methods(raw,{(4,0):b"LandNight,21\n    100,STARLY,3,4\n",(5,0):b"Cave,21\n    100,GEODUDE,4,5\n"})
        new,_=f.parse(out)
        self.assertEqual(new[(4,0)]["methods"]["Land"],tables[(4,0)]["methods"]["Land"])
        self.assertIn("LandNight",new[(4,0)]["methods"])
        self.assertIn("Cave",new[(5,0)]["methods"])
        self.assertEqual(out.count(b"[004]"),1)

    def test_f09_reference_and_authorial_weights(self):
        f=exp.f09_encounters
        refs=f.reviewed()
        self.assertEqual(len(f.BALANCE),14)
        self.assertEqual(sum(row[0] for row in f.slots(["A","B","C"],4,7)),100)
        self.assertEqual(f.slots(["A","B","C"],4,7),[(34,"A",4,7),(33,"B",4,7),(33,"C",4,7)])
        self.assertTrue(all(sym in refs for sym in f.BALANCE))
        ids={k:442+i for i,k in enumerate(sorted(exp.f08c_expansion.ALL))}
        mid=ids["SINNOH_ROUTE_203"]
        raw=b"[002]\nLand,21\n    100,PIDGEY,5\n"
        mons=set(refs["ROUTE_203"]["reference_species"])
        out,coverage,report=f.build(raw,{},ids,{mid:["gg",".."]},mons)
        self.assertTrue(out.startswith(raw))
        self.assertEqual(coverage["SINNOH_ROUTE_203"]["methods"],["Land"])
        self.assertEqual(report["new_tables"],1)
        self.assertEqual(f.build(raw,{},ids,{mid:[".."]},mons)[2]["new_tables"],0)
        self.assertEqual(f.build(raw,{},ids,{mid:["gg"]},set())[2]["new_tables"],0)
        with self.assertRaisesRegex(ValueError,"COLLISION"):
            f.build(raw+("[%03d]\n"%mid).encode("ascii"),{},ids,{mid:["gg"]},mons)

    def test_f08c_append_only_capacity(self):
        c=exp.f08c_expansion
        old={k:442+i for i,k in enumerate(sorted(exp.interior_expansion.ALL))}
        full=c.allocate(old,{2,570})
        self.assertEqual(len(full),131)
        self.assertEqual({k:full[k] for k in old},old)
        self.assertNotIn(570,full.values())
        with self.assertRaisesRegex(ValueError,"INSUFFICIENT"):
            c.allocate(old,set(range(569,600)))
        with self.assertRaisesRegex(ValueError,"PRIOR"):
            c.allocate(old,{442})

    def test_f07_capacity_and_save_namespace_append_only(self):
        city=exp.city_expansion
        route=exp.route_expansion
        natural=exp.natural_expansion
        interior=exp.interior_expansion
        old={k:442+i for i,k in enumerate(sorted(city.OLD))}
        full=natural.allocate(route.allocate(city.allocate(old,{2}),{2}),{2})
        occupied={2,550,551,600,700}
        extended=interior.allocate(full,occupied)
        self.assertEqual(len(extended),127)
        self.assertEqual({k:extended[k] for k in full},full)
        self.assertFalse(set(extended.values())&occupied)
        self.assertEqual(len(interior.rows()),36)
        with self.assertRaisesRegex(ValueError,"INSUFFICIENT"):
            interior.allocate(full,set(range(533,600)))
        with self.assertRaisesRegex(ValueError,"PRIOR"):
            interior.allocate(full,{next(iter(full.values()))})
        token="abc123abc123"
        folder=self.proj/exp.REPO_OUTPUT/(exp.QA_DIR+"-"+token)
        folder.mkdir(parents=True)
        profile=exp.namespace(token)
        files={"Data/Map%03d.rxdata"%mid:("map-%s"%mid).encode() for mid in full.values()}
        data={"schema":1,"region":"SINNOH","mode":exp.MODE,"profile_token":token,
              "main_game_modified":False,"personal_saves_copied":False,
              "mapids":full,"base_mapinfos_sha256":"a"*64,"save_profile":profile,
              "file_sha256":{k:exp.sha(v) for k,v in files.items()}}
        (folder/"sinnoh-experimental-qa.json").write_text(json.dumps(data))
        (folder/"mkxp.json").write_text(json.dumps(profile))
        self.assertEqual(exp.compatible_save_token(self.proj,extended,"a"*64,files),token)
        self.assertIsNone(exp.compatible_save_token(self.proj,extended,"b"*64,files))
        key=next(iter(files))
        self.assertIsNone(exp.compatible_save_token(self.proj,extended,"a"*64,{**files,key:b"changed"}))
        bad=dict(extended);a,b=list(full)[:2];bad[a],bad[b]=bad[b],bad[a]
        self.assertIsNone(exp.compatible_save_token(self.proj,bad,"a"*64,files))

    def test_f06_capacity_and_save_namespace_append_only(self):
        city=exp.city_expansion
        route=exp.route_expansion
        natural=exp.natural_expansion
        old={k:442+i for i,k in enumerate(sorted(city.OLD))}
        full=route.allocate(city.allocate(old,{2}),{2})
        occupied={2,518,519,600,700}
        extended=natural.allocate(full,occupied)
        self.assertEqual(len(extended),91)
        self.assertEqual({k:extended[k] for k in full},full)
        self.assertFalse(set(extended.values())&occupied)
        self.assertTrue(any(mid>517 for mid in extended.values()))
        with self.assertRaisesRegex(ValueError,"INSUFFICIENT"):
            natural.allocate(full,set(range(498,600)))
        with self.assertRaisesRegex(ValueError,"PRIOR"):
            natural.allocate(full,{next(iter(full.values()))})
        token="abc123abc123"
        folder=self.proj/exp.REPO_OUTPUT/(exp.QA_DIR+"-"+token)
        folder.mkdir(parents=True)
        profile=exp.namespace(token)
        files={"Data/Map%03d.rxdata"%mid:("map-%s"%mid).encode() for mid in full.values()}
        data={"schema":1,"region":"SINNOH","mode":exp.MODE,"profile_token":token,
              "main_game_modified":False,"personal_saves_copied":False,
              "mapids":full,"base_mapinfos_sha256":"a"*64,"save_profile":profile,
              "file_sha256":{k:exp.sha(v) for k,v in files.items()}}
        (folder/"sinnoh-experimental-qa.json").write_text(json.dumps(data))
        (folder/"mkxp.json").write_text(json.dumps(profile))
        self.assertEqual(exp.compatible_save_token(self.proj,extended,"a"*64,files),token)
        self.assertIsNone(exp.compatible_save_token(self.proj,extended,"b"*64,files))
        key=next(iter(files))
        self.assertIsNone(exp.compatible_save_token(self.proj,extended,"a"*64,{**files,key:b"changed"}))
        bad=dict(extended);a,b=list(full)[:2];bad[a],bad[b]=bad[b],bad[a]
        self.assertIsNone(exp.compatible_save_token(self.proj,bad,"a"*64,files))

    def test_f05_save_namespace_and_route_segments(self):
        city=exp.city_expansion
        route=exp.route_expansion
        old={k:442+i for i,k in enumerate(sorted(city.OLD))}
        prior=city.allocate(old,{2})
        full=route.allocate(prior,{2})
        self.assertEqual(len(full),56)
        self.assertEqual({k:full[k] for k in prior},prior)
        self.assertEqual(len(route.extra_destinations()),6)
        with self.assertRaises(ValueError):route.allocate(prior,set(range(464,518)))
        token="abc123abc123"
        folder=self.proj/exp.REPO_OUTPUT/(exp.QA_DIR+"-"+token)
        folder.mkdir(parents=True)
        profile=exp.namespace(token)
        files={"Data/Map%03d.rxdata"%mid:("map-%s"%mid).encode() for mid in prior.values()}
        data={"schema":1,"region":"SINNOH","mode":exp.MODE,"profile_token":token,
              "main_game_modified":False,"personal_saves_copied":False,
              "mapids":prior,"base_mapinfos_sha256":"a"*64,"save_profile":profile,
              "file_sha256":{k:exp.sha(v) for k,v in files.items()}}
        (folder/"sinnoh-experimental-qa.json").write_text(json.dumps(data))
        (folder/"mkxp.json").write_text(json.dumps(profile))
        self.assertEqual(exp.compatible_save_token(self.proj,full,"a"*64,files),token)
        self.assertIsNone(exp.compatible_save_token(self.proj,full,"b"*64,files))
        key=next(iter(files))
        self.assertIsNone(exp.compatible_save_token(self.proj,full,"a"*64,{**files,key:b"changed"}))
        bad=dict(full);a,b=list(prior)[:2];bad[a],bad[b]=bad[b],bad[a]
        self.assertIsNone(exp.compatible_save_token(self.proj,bad,"a"*64,files))

    def test_f04_save_namespace_append_only(self):
        city=exp.city_expansion
        old={k:442+i for i,k in enumerate(sorted(city.OLD))}
        new=city.allocate(old,{2})
        self.assertEqual(len(new),22)
        self.assertEqual({k:new[k] for k in old},old)
        with self.assertRaises(ValueError):city.allocate(old,set(range(452,518)))
        with self.assertRaises(ValueError):city.allocate(old,{442})
        token="abc123abc123"
        folder=self.proj/exp.REPO_OUTPUT/(exp.QA_DIR+"-"+token)
        folder.mkdir(parents=True)
        profile=exp.namespace(token)
        files={"Data/Map%03d.rxdata"%mid:("map-%s"%mid).encode() for mid in old.values()}
        data={"schema":1,"region":"SINNOH","mode":exp.MODE,"profile_token":token,
              "main_game_modified":False,"personal_saves_copied":False,
              "mapids":old,"base_mapinfos_sha256":"a"*64,"save_profile":profile,
              "file_sha256":{k:exp.sha(v) for k,v in files.items()}}
        (folder/"sinnoh-experimental-qa.json").write_text(json.dumps(data))
        (folder/"mkxp.json").write_text(json.dumps(profile))
        self.assertEqual(exp.compatible_save_token(self.proj,new,"a"*64,files),token)
        self.assertIsNone(exp.compatible_save_token(self.proj,new,"b"*64,files))
        self.assertIsNone(exp.compatible_save_token(self.proj,new,"a"*64,{}))
        key=next(iter(files))
        self.assertIsNone(exp.compatible_save_token(self.proj,new,"a"*64,{**files,key:b"changed"}))
        bad=dict(new);a,b=list(old)[:2];bad[a],bad[b]=bad[b],bad[a]
        self.assertIsNone(exp.compatible_save_token(self.proj,bad,"a"*64,files))

    def test_save_namespace_reused_only_for_compatible_private_manifest(self):
        token="abc123abc123"
        work=self.proj/exp.REPO_OUTPUT
        folder=work/(exp.QA_DIR+"-"+token)
        folder.mkdir(parents=True)
        profile=exp.namespace(token)
        data={"schema":1,"region":"SINNOH","mode":exp.MODE,"profile_token":token,
              "main_game_modified":False,"personal_saves_copied":False,
              "mapids":self.mapping,"base_mapinfos_sha256":"a"*64,"save_profile":profile}
        (folder/"sinnoh-experimental-qa.json").write_text(json.dumps(data))
        (folder/"mkxp.json").write_text(json.dumps(profile))
        self.assertEqual(exp.compatible_save_token(self.proj,self.mapping,"a"*64),token)
        self.assertIsNone(exp.compatible_save_token(self.proj,self.mapping,"b"*64))
        self.assertIsNone(exp.compatible_save_token(self.proj,{"OTHER":442},"a"*64))
        (folder/"mkxp.json").write_text(json.dumps({"dataPathApp":"MAIN"}))
        self.assertIsNone(exp.compatible_save_token(self.proj,self.mapping,"a"*64))

    def test_route201_pbs_uses_allocated_ids_and_preserves_base(self):
        path=self.base/"PBS/encounters.txt"
        original=b"[002]\nLand,21\n    100,PIDGEY,5\n"
        path.write_bytes(original)
        actual=exp.private_visual.route201_encounters(self.base,self.mapping)
        self.assertTrue(actual.startswith(original))
        self.assertIn(("[%03d] # Route 201"%self.mapping["SINNOH_ROUTE_201"]).encode(),actual)
        self.assertIn(b"50,STARLY,2,3",actual)
        self.assertIn(b"50,BIDOOF,2,3",actual)
        self.assertEqual(path.read_bytes(),original)
        path.write_bytes(("[%03d,1]\n"%self.mapping["SINNOH_ROUTE_201"]).encode())
        with self.assertRaisesRegex(ValueError,"BASE_ENCOUNTER_ID_COLLISION"):
            exp.private_visual.route201_encounters(self.base,self.mapping)

    @unittest.skipUnless(shutil.which("ruby"),"Requires Ruby runtime")
    def test_lab_reward_once_and_starter_visibility_persist(self):
        script=r'''
load ARGV[0]
def _INTL(s,*args); s; end
def pbMessage(*args); end
Global=Struct.new(:blue_regions)
Player=Struct.new(:has_pokedex)
Map=Struct.new(:map_id,:events)
Event=Struct.new(:name,:hidden) do
  def refresh; self.hidden=true; end
  def erase; self.hidden=true; end
end
class Bag
  attr_accessor :capacity,:count
  def initialize; @capacity=true; @count=2; end
  def quantity(item); @count; end
  def can_add?(item,n); @capacity; end
  def add(item,n); @count+=n; true; end
  def remove(item,n); @count-=n; true; end
end
flags={"mother_intro"=>true,"barry_intro"=>true,"rowan_briefcase_seen"=>true,
       "starter_received"=>true,"starter"=>"TURTWIG","rival_fought"=>true}
state={"version"=>1,"initial"=>"SINNOH","current"=>"SINNOH","sinnoh_pilot"=>flags}
$PokemonGlobal=Global.new(state);$player=Player.new(false);$bag=Bag.new
$game_map=Map.new(442,{1=>Event.new("SN_BALL_TURTWIG",false),
  2=>Event.new("SN_BALL_CHIMCHAR",false),3=>Event.new("SN_BALL_PIPLUP",false),
  4=>Event.new("SN_NPC_ROWAN_BRIEFCASE",false)})
$game_self_switches={}
raise "gate open too soon" if BlueSinnohPilot.route202_allowed?
raise "hide failed" unless BlueSinnohPilot.hide_starter_balls
raise "wrong events hidden" unless $game_self_switches.keys.sort==[[442,1,"B"],[442,2,"B"],[442,3,"B"]] && !$game_map.events[4].hidden
$bag.capacity=false
raise "reward granted with full bag" if BlueSinnohPilot.lab_reward
raise "failed grant advanced story" if $player.has_pokedex || BlueSinnohPilot.route202_allowed? || $bag.count!=2
$bag.capacity=true
raise "reward failed" unless BlueSinnohPilot.lab_reward && $bag.count==7 && $player.has_pokedex
raise "gate remains locked" unless BlueSinnohPilot.route202_allowed?
BlueSinnohPilot.lab_reward
raise "duplicate reward" unless $bag.count==7
# Serialized regional flags retain entitlement even after spending the balls.
$PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
$bag.count=0
raise "gate relocked after spending items" unless BlueSinnohPilot.route202_allowed?
BlueSinnohPilot.lab_reward
raise "duplicate after reload" unless $bag.count==0
puts "SINNOH_LAB_REWARD_AND_STARTER_HIDE_OK"
'''
        proc=subprocess.run([shutil.which("ruby"),"-e",script,str(ROOT/"scripts/regions/SinnohPilot.rb")],
                            text=True,capture_output=True,timeout=30)
        self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
        self.assertIn("SINNOH_LAB_REWARD_AND_STARTER_HIDE_OK",proc.stdout)

    def test_expanded_profile_only_runs_after_map_initialization(self):
        code=exp.experiment_plugin([442,10,8],"abc123abc123",True,True,story_profile=True).decode()
        self.assertNotIn("pbChangePlayer(",code)
        self.assertIn("bedroom autorun",code)
        source=(ROOT/"scripts/regions/SinnohPilot.rb").read_text("utf-8")
        self.assertIn("pbTrainerName",source)
        self.assertIn('state["sinnoh_profile_complete"] = true',source)
        self.assertIn('["Lucas", "Dawn"]',source)

    def test_private_connection_plan_rejects_missing_duplicate_and_blocked_edges(self):
        pv=exp.private_visual
        raw=b"194,N,2,193,S,0\n193,E,0,192,W,4\n192,N,0,191,S,6\n"
        rows=pv.parse_connections(raw)
        components={s:{(x,y) for x in range(w) for y in range(h)}
                    for s,(_,_,(w,h)) in pv.DONOR.items()}
        self.assertEqual(len(pv.connection_plan(self.mapping,components,rows)),3)
        for bad in (rows[:-1],rows+[rows[0]]):
            with self.assertRaisesRegex(ValueError,"SOURCE_CONNECTION_MISSING_OR_DUPLICATE"):
                pv.connection_plan(self.mapping,components,bad)
        components["SINNOH_TWINLEAF_TOWN"]={(18,1)}
        with self.assertRaisesRegex(ValueError,"SOURCE_CONNECTION_NO_REACHABLE_SEAM"):
            pv.connection_plan(self.mapping,components,rows)

    def test_private_connection_merge_rejects_collision_with_existing_map_ids(self):
        pv=exp.private_visual
        (self.base/"Data/map_connections.dat").write_bytes(serialize([[self.ids[0],b"N",0,2,b"S",0]]))
        (self.base/"PBS/map_connections.txt").write_bytes(b"")
        with self.assertRaisesRegex(ValueError,"BASE_CONNECTION_ID_COLLISION"):
            pv.merge_connections(self.base,[],self.mapping)

    def test_private_interior_layouts_are_complete_and_in_range(self):
        pv=exp.private_visual
        self.assertEqual(len(pv.INTERIOR_SIZES),4)
        for symbol,(w,h) in pv.INTERIOR_SIZES.items():
            cells=pv.interior_cells(symbol)
            self.assertEqual(len(cells),w*h*3)
            self.assertTrue(all(384<=t<7880 for t in cells[:w*h]))
            self.assertTrue(all(t==0 or 384<=t<7880 for t in cells))
            self.assertGreater(len(set(cells)),25)
            self.assertGreater(sum(t!=0 for t in cells[w*h:]),10)

    def test_private_archives_are_hash_pinned_and_not_extracted(self):
        pv=exp.private_visual
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"Sinnoh Maps.zip";path.write_bytes(b"not the original")
            with self.assertRaisesRegex(ValueError,"ARCHIVE_SHA256_MISMATCH"):
                pv.verified_archive(path,"maps")

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="sinnoh-experimental-synthetic-")
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.base=self.root/"baseline"
        self.proj=self.root/"source"
        self.base.mkdir();self.proj.mkdir()
        for path in ("Game.exe","Game.ini","mkxp.json","Data/MapInfos.rxdata",
                     "Data/Tilesets.rxdata","Data/System.rxdata","Data/Scripts.rxdata"):
            p=self.base/path
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(b"synthetic test only")
        for dirname in ("Audio","Fonts","Graphics","PBS","Plugins"):
            (self.base/dirname).mkdir()
        (self.base/"Game.ini").write_text("Title=TEST BASE\n",encoding="utf-8")
        (self.base/"mkxp.json").write_text('{"windowTitle":"main","dataPathApp":"BASE_APP","dataPathOrg":"BASE_ORG"}')
        (self.base/"Data/Map002.rxdata").write_bytes(b"base map, do not modify")
        (self.base/"Saves").mkdir()
        (self.base/"Saves/File A.rxdata").write_bytes(b"personal save fixture")
        (self.base/"Data/File A.rxdata").write_bytes(b"personal save Data fixture")
    def reject(self,fn):
        with self.assertRaises((ValueError,OSError,TypeError,KeyError)):fn()

    def test_01_original_scene_count_and_names(self):
        self.assertEqual(set(exp.all_scenes()),set(MAPS))
    def test_02_nine_source_maps_generated_in_memory(self):
        self.assertEqual(len([x for x in self.empty if x.startswith("Data/Map") and x not in ("Data/MapInfos.rxdata",)]),9)
    def test_03_24_events_statically_placed(self):
        self.assertEqual(len(self.events),24)
        self.assertEqual(len({e["key"] for e in self.events}),24)
    def test_04_all_16_warps_have_target_map_ids_and_arrivals(self):
        warps=[x for x in self.events if x["kind"]=="warp"]
        self.assertEqual(len(warps),16)
        self.assertTrue(all(x["destination_map_id"]==self.mapping[x["destination"]] for x in warps))
    def test_05_five_handlers_three_ball_events(self):
        self.assertEqual(sum(x["kind"]=="handler" for x in self.events),5)
        self.assertEqual(sum(x["kind"]=="starter_ball" for x in self.events),3)
    def test_06_no_duplicate_coordinates_per_map(self):
        for symbol in MAPS:
            coords=[tuple(x["position"]) for x in self.events if x["map"]==symbol]
            self.assertEqual(len(coords),len(set(coords)))
    def test_07_all_event_positions_reachable_in_generated_geometry(self):
        sc=exp.all_scenes()
        for row in self.events:
            self.assertIn(tuple(row["position"]),exp.component(sc[row["map"]]))
    def test_08_all_warp_arrivals_reachable_and_not_events(self):
        sc=exp.all_scenes()
        used={symbol:{tuple(e["position"]) for e in self.events if e["map"]==symbol} for symbol in MAPS}
        for row in self.events:
            if row["kind"]=="warp":
                self.assertIn(tuple(row["arrival"]),exp.component(sc[row["destination"]]))
                self.assertNotIn(tuple(row["arrival"]),used[row["destination"]])
    def test_09_start_inside_bedroom_not_on_event(self):
        self.assertIn(self.start,exp.component(exp.all_scenes()["SINNOH_PLAYER_BEDROOM"]))
        self.assertNotIn(self.start,[tuple(r["position"]) for r in self.events if r["map"]=="SINNOH_PLAYER_BEDROOM"])
    def test_10_all_nine_event_maps_have_native_rpg_event_objects(self):
        for symbol,mid in self.mapping.items():
            map_obj=read_marshal(self.ready["Data/Map%03d.rxdata"%mid],"M")
            self.assertEqual(map_obj.name,"RPG::Map")
            self.assertGreater(len(map_obj.attrs["@events"]),0)
            for event in map_obj.attrs["@events"].values():
                self.assertEqual(event.name,"RPG::Event")
    def test_11_all_source_layers_unchanged_after_event_compile(self):
        for s,mid in self.mapping.items():
            src=read_marshal(self.empty["Data/Map%03d.rxdata"%mid],"SRC")
            out=read_marshal(self.ready["Data/Map%03d.rxdata"%mid],"OUT")
            self.assertEqual(src.attrs["@data"].data,out.attrs["@data"].data)
            self.assertEqual(src.attrs["@tileset_id"],out.attrs["@tileset_id"])
    def test_12_events_are_not_human_reviewed_or_native_proven(self):
        self.assertTrue(all(e["model_reachable"] is True for e in self.events))
        self.assertTrue(all(e["human_reviewed"] is False and e["native_engine_verified"] is False for e in self.events))
    def test_13_no_write_during_event_generation(self):
        exp.compile_events(self.empty,self.mapping)
        self.assertFalse((self.root/".blue-work").exists())
    def test_14_client_r07_only_finds_free_ids(self):
        with patch.object(exp,"native_map_ids",return_value={2,443,445,447}):
            ids,mapping,occupied=exp.select_ids(self.base,self.infos)
        self.assertEqual(len(ids),9)
        self.assertTrue(set(ids).isdisjoint(occupied))
    def test_15_client_r07_never_declares_independent_authorization(self):
        self.assertFalse(self.meta["r07_globally_approved"])
    def test_16_reject_r07_without_nine_free_ids(self):
        with patch.object(exp,"native_map_ids",return_value=set(range(442,514))):
            self.reject(lambda:exp.select_ids(self.base,self.infos))
    def test_17_reject_duplicate_id_or_overlay_collision(self):
        self.reject(lambda:j11c.candidate_ids({442},set(),self.ids))
    def test_18_svg_and_png_assets_do_not_include_official_downloads(self):
        self.assertNotIn("requests.get",Path(exp.__file__).read_text())
        self.assertNotIn("urllib.request",Path(exp.__file__).read_text())
    def test_19_original_npc_sprite_is_a_valid_128px_png(self):
        blob=exp.sprite_png("NPC")
        self.assertTrue(blob.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertEqual(struct.unpack_from(">II",blob,16),(128,128))
    def test_20_original_ball_sprite_is_independent_of_npc(self):
        self.assertNotEqual(exp.sha(exp.sprite_png("NPC")),exp.sha(exp.sprite_png("BALL")))
    def test_21_sprites_decode_to_rgba_with_actual_drawing(self):
        for kind in ("NPC","BALL"):
            blob=exp.sprite_png(kind)
            off=8;stream=b""
            while off<len(blob):
                size=struct.unpack_from(">I",blob,off)[0]
                tag=blob[off+4:off+8]
                data=blob[off+8:off+8+size]
                self.assertEqual(zlib.crc32(tag+data)&0xffffffff,struct.unpack_from(">I",blob,off+8+size)[0])
                if tag==b"IDAT":stream+=data
                off+=size+12
            pixels=zlib.decompress(stream)
            self.assertEqual(len(pixels),128*(128*4+1))
            self.assertGreater(sum(x!=0 for x in pixels),500)
    def test_22_reject_invalid_sprite_type(self):
        self.reject(lambda:exp.sprite_png("PikachuOfficial"))
    def test_23_save_namespace_has_distinct_app_and_org(self):
        config,ini,profile=exp.runtime_config(self.base,"abc123abc123")
        self.assertNotEqual(profile["dataPathApp"],"BASE_APP")
        self.assertEqual(json.loads(config)["dataPathApp"],profile["dataPathApp"])
        self.assertIn(profile["title"],ini.decode())
    def test_24_reject_explicit_save_path_in_mkxp(self):
        (self.base/"mkxp.json").write_text('{"savePath":"C:/Users/Other/Saves","windowTitle":"X"}')
        self.reject(lambda:exp.runtime_config(self.base,"abc123abc123"))
    def test_25_reject_missing_game_ini_title(self):
        (self.base/"Game.ini").write_text("Library=RGSS104E.dll")
        self.reject(lambda:exp.runtime_config(self.base,"abc123abc123"))
    def test_26_no_save_files_in_snapshot(self):
        files=exp.scan_source(self.base)
        self.assertNotIn("Data/File A.rxdata",files)
        self.assertFalse(any("Saves" in x for x in files))
    def test_private_copy_excludes_foreign_one_shot_requests(self):
        requests=["blue-verify-request.txt","BLUE-BATTLE-LAB-REQUEST.TXT","blue-reference-export-request.txt"]
        for name in requests:(self.base/"Data"/name).write_bytes(b"base request")
        files=exp.scan_source(self.base)
        self.assertFalse(any(p.casefold() in exp.PRIVATE_EXCLUDED_REQUESTS for p in files))
        report={"profile_token":"abc123abc123","mapids":{},"save_profile":{},"file_sha256":{}}
        dest=exp.install_copy(self.base,{},report,self.proj)
        for name in requests:
            self.assertEqual((self.base/"Data"/name).read_bytes(),b"base request")
            self.assertFalse((dest/"Data"/name).exists())

    def test_27_only_expected_root_files_are_copied(self):
        (self.base/"private-secrets.txt").write_text("do not copy")
        files=exp.scan_source(self.base)
        self.assertNotIn("private-secrets.txt",files)
        self.assertIn("Game.exe",files)
    def test_28_reject_game_file_symlinks(self):
        try:(self.base/"Graphics"/"bad.txt").symlink_to(self.base/"Game.exe")
        except (OSError,NotImplementedError):self.skipTest("Windows runner has no symlink privilege")
        self.reject(lambda:exp.scan_source(self.base))
    def test_29_scanning_existing_game_does_not_modify_base(self):
        before={p:p.read_bytes() for p in self.base.rglob("*") if p.is_file()}
        exp.scan_source(self.base)
        self.assertTrue(all(p.read_bytes()==blob for p,blob in before.items()))
    def test_30_private_copy_only_alters_destination(self):
        token="abc123abc123"
        data={"Data/Map442.rxdata":b"test QA map",
              "Data/MapInfos.rxdata":b"test mapinfos",
              "mkxp.json":b'{"dataPathApp":"Sinnoh-QA-abc123abc123"}'}
        report={"profile_token":token,"mapids":{"TEST":442},
                "save_profile":{"dataPathApp":"Sinnoh-QA-abc123abc123"},
                "file_sha256":{p:exp.sha(raw) for p,raw in data.items()}}
        path=exp.install_copy(self.base,data,report,self.proj)
        self.assertTrue((path/"Game.exe").exists())
        self.assertEqual((self.base/"Data/MapInfos.rxdata").read_bytes(),b"synthetic test only")
        self.assertFalse((path/"Saves").exists())
        self.assertTrue((path/"INICIAR_SINNOH_EXPERIMENTAL.bat").exists())
    def test_31_never_overwrite_old_private_copy(self):
        report={"profile_token":"abc123abc123","mapids":{},
                "save_profile":{},"file_sha256":{}}
        outputs={"mkxp.json":b"QA"}
        exp.install_copy(self.base,outputs,report,self.proj)
        self.reject(lambda:exp.install_copy(self.base,outputs,report,self.proj))
    def test_32_reject_output_collision_with_real_map(self):
        report={"profile_token":"abc123abc123","mapids":{},
                "save_profile":{},"file_sha256":{}}
        self.reject(lambda:exp.install_copy(self.base,{"Data/Map002.rxdata":b"override"},report,self.proj))
    def test_33_reject_output_in_game_source_tree(self):
        report={"profile_token":"abc123abc123","mapids":{},
                "save_profile":{},"file_sha256":{}}
        self.reject(lambda:exp.install_copy(self.base,{"mkxp.json":b"qa"},report,self.base))
    def test_34_compiler_includes_barry_native_three_version_check(self):
        source=Path(exp.__file__).read_text()
        self.assertIn("GameData::Trainer.exists?",source)
        self.assertIn("sinnoh-experimental-compile-error.txt",source)
    def test_35_experimental_game_start_has_sinnoh_scope(self):
        data=exp.experiment_plugin([442,10,8],"abcdef123456").decode()
        self.assertIn('BlueRegions.new_state("SINNOH")',data)
        self.assertIn("start_map_id = START[0]",data)
        self.assertIn("abc",exp.experiment_plugin([442,10,8],"abc123abc123").decode())
    def test_36_public_pilot_status_remains_zero(self):
        x=json.loads((ROOT/"data/regions/sinnoh-playable-progress.json").read_text())
        self.assertEqual(x["status"],"PILOT_NOT_INSTALLED_NOT_PLAYABLE")
        self.assertEqual(x["native_windows_cases_executed"]+x["native_android_cases_executed"],0)
        self.assertFalse(x["main_game_modified"])

    def test_37_blues_story_managed_game_subfolder_can_make_private_qa_copy(self):
        # Real Blue-Story layout: project/game is the read-only input;
        # project/.blue-work is the ONLY destination. Old overlap guard
        # incorrectly rejected every user installation in this layout.
        project=self.root/"managed-BlueStory"
        game=project/"game"
        game.mkdir(parents=True)
        for relative in ("Game.exe","Game.ini","mkxp.json","Data/MapInfos.rxdata",
                         "Data/Tilesets.rxdata","Data/Scripts.rxdata","Data/System.rxdata"):
            dst=game/relative
            dst.parent.mkdir(parents=True,exist_ok=True)
            dst.write_bytes(b"synthetic original - never changed")
        saves=game/"Saves"/"File A.rxdata"
        saves.parent.mkdir()
        saves.write_bytes(b"private synthetic save")
        data={"Data/Map442.rxdata":b"synthetic QA map",
              "Data/MapInfos.rxdata":b"synthetic QA infos",
              "mkxp.json":b'{"dataPathApp":"SinnohQA"}'}
        report={"profile_token":"a1b2c3d4e5f6","mapids":{"QA":442},
                "save_profile":{"dataPathApp":"SinnohQA"},
                "file_sha256":{k:exp.sha(v) for k,v in data.items()}}
        out=exp.install_copy(game,data,report,project)
        self.assertTrue((out/"INICIAR_SINNOH_EXPERIMENTAL.bat").is_file())
        self.assertTrue(out.is_relative_to(project/".blue-work"))
        self.assertEqual((game/"Data/MapInfos.rxdata").read_bytes(),
                         b"synthetic original - never changed")
        self.assertEqual(saves.read_bytes(),b"private synthetic save")
        self.assertFalse((out/"Saves").exists())
        self.assertEqual((out/"Data/Map442.rxdata").read_bytes(),b"synthetic QA map")

    def test_38_reject_any_other_nested_game_directory(self):
        project=self.root/"managed-BlueStory"
        game=project/"other-game"
        game.mkdir(parents=True)
        self.reject(lambda:exp.install_copy(game,{},{"profile_token":"aaa"},project))

    def test_39_reject_qa_workdir_inside_game_source(self):
        project=self.root/"custom-root"
        game=project/"game"
        game.mkdir(parents=True)
        # Even if a future layout points at the game's own directory,
        # direct copies into the source tree must never be accepted.
        self.reject(lambda:exp.install_copy(game,{},{"profile_token":"aaa"},game))

    def test_40_private_qa_only_updates_title_plugin_not_original(self):
        title=exp.QA_TITLE_PLUGIN
        original=b"legacy test menu - no new routing"
        source=b"updated standalone QA TitleKanto - project owned"
        installed=self.base/title
        installed.parent.mkdir(parents=True,exist_ok=True)
        installed.write_bytes(original)
        project_source=self.proj/"scripts/battle_polish/TitleKanto.rb"
        project_source.parent.mkdir(parents=True,exist_ok=True)
        project_source.write_bytes(source)
        outputs={title:source}
        report={"profile_token":"abc123abc123","mapids":{},
                "save_profile":{},"file_sha256":{title:exp.sha(source)}}
        qa=exp.install_copy(self.base,outputs,report,self.proj)
        self.assertEqual((qa/title).read_bytes(),source)
        self.assertEqual(installed.read_bytes(),original)
        self.assertFalse((qa/"Saves").exists())

    def test_41_reject_untrusted_title_plugin_replacement(self):
        title=exp.QA_TITLE_PLUGIN
        path=self.base/title
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b"legacy")
        project_source=self.proj/"scripts/battle_polish/TitleKanto.rb"
        project_source.parent.mkdir(parents=True,exist_ok=True)
        project_source.write_bytes(b"reviewed")
        report={"profile_token":"abc123abc123","mapids":{},
                "save_profile":{},"file_sha256":{}}
        self.reject(lambda:exp.install_copy(self.base,
                    {title:b"tampered or unrelated code"},report,self.proj))
        self.assertEqual(path.read_bytes(),b"legacy")

    def test_42_new_qa_pilot_uses_reviewed_title_source(self):
        script=(ROOT/"scripts/regions/install_sinnoh_experimental_windows.py").read_text("utf-8")
        self.assertIn('QA_TITLE_PLUGIN:(project/"scripts/battle_polish/TitleKanto.rb").read_bytes()',script)
        self.assertIn('QA_TITLE_PLUGIN="Plugins/ZZZZ Blue Story and Presentation/TitleKanto.rb"',script)
        self.assertIn('QA_TITLE_PLUGIN_OVERRIDE_NOT_TRUSTED',script)

    def test_43_map_only_bootstrap_never_uses_barry_marker_to_authorize_new_game(self):
        script=exp.experiment_plugin([442,10,8],"abc123abc123").decode()
        self.assertIn('BlueKantoTitle.sinnoh_experimental_maps_ready?',script)
        self.assertNotIn('raise "Sinnoh QA: compile o PBS de Barry antes de Novo Jogo"',script)
        self.assertIn('raise "Sinnoh QA: mapas ou perfil privado invalidos"',script)

    def test_44_barry_battle_remains_separately_restricted(self):
        src=(ROOT/"scripts/regions/SinnohPilot.rb").read_text("utf-8")
        self.assertIn('BlueKantoTitle.sinnoh_experimental_barry_compiled?',src)
        self.assertIn('BlueKantoTitle.sinnoh_experimental_maps_ready?',src)
        self.assertIn('all_rival_versions_valid?',src)
        self.assertIn('compiled_rival_valid?',src)

    def test_45_private_launcher_does_not_block_map_testing_when_barry_missing(self):
        root=self.root/"qa-bat-test"
        game=root/"game"
        project=root
        game.mkdir(parents=True)
        (game/"Game.exe").write_bytes(b"synthetic Game.exe")
        (game/"Game.ini").write_text("Title=synthetic game\n")
        (game/"mkxp.json").write_text('{"windowTitle":"synthetic"}')
        (game/"Data").mkdir()
        (game/"Data/MapInfos.rxdata").write_bytes(b"original")
        for fname in ("Tilesets.rxdata","Scripts.rxdata","System.rxdata"):
            (game/"Data"/fname).write_bytes(b"synthetic")
        (game/"Data/Map002.rxdata").write_bytes(b"main map")
        report={"profile_token":"abc123abc123","mapids":{},
                "save_profile":{},"file_sha256":{}}
        qa=exp.install_copy(game,{},report,project)
        launcher=(qa/"INICIAR_SINNOH_EXPERIMENTAL.bat").read_text("utf-8")
        self.assertIn("Apenas EXPLORACAO dos 9 mapas QA.",launcher)
        self.assertIn("Batalha contra Barry bloqueada",launcher)
        self.assertNotIn("nao iniciar Novo Jogo",launcher)
        self.assertNotIn("pause",launcher.lower())
        self.assertNotIn("exit /b 2",launcher)
        self.assertEqual((game/"Data/MapInfos.rxdata").read_bytes(),b"original")

    def test_46_pristine_tilesets_are_included_in_manifest_hashes(self):
        # No system game or native map/saves are needed for this contract.
        source=Path(exp.__file__).read_text("utf-8")
        self.assertIn('final["Data/sinnoh-experimental-tilesets-pristine.bin"]=final["Data/Tilesets.rxdata"]',source)
        self.assertIn('sha(content) for path,content in final.items()',source)
        self.assertIn('File.delete("Data/sinnoh-experimental-compile-request.txt")',source)
        content=b"RPG Tilesets synthetic fixture, exact byte preservation"
        report={"profile_token":"abc123abc123","mapids":{},
                "save_profile":{},"file_sha256":{}}
        outputs={"Data/Tilesets.rxdata":content,
                 "Data/sinnoh-experimental-tilesets-pristine.bin":content}
        qa=exp.install_copy(self.base,outputs,report,self.proj)
        self.assertEqual((qa/"Data/Tilesets.rxdata").read_bytes(),content)
        self.assertEqual((qa/"Data/sinnoh-experimental-tilesets-pristine.bin").read_bytes(),content)
        self.assertNotEqual((qa/"Data/Tilesets.rxdata").stat().st_ino,
                            (qa/"Data/sinnoh-experimental-tilesets-pristine.bin").stat().st_ino)

if __name__=="__main__":
    unittest.main()
