"""Generate exact Map7011 pickup/mirror code for the reviewed detached opening."""
from hashlib import sha1,sha256
import json,os,sys,subprocess
from pathlib import Path

def need(ok,e):
    if not ok:raise ValueError(e)

def raw(p,git):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<100000,"unsafe historic source")
    content=p.read_bytes()
    need(sha1(b"blob "+str(len(content)).encode()+b"\0"+content).hexdigest()==git,"unexpected historic source "+p.name)
    return content

def replace(t,a,b):
    need(t.count(a)==1,"historical authored gate/source anchor missing")
    return t.replace(a,b,1)

def compile_source(history,gate_history,mirror_sha,outputs):
    root=Path(__file__).resolve().parents[2]
    need(os.getenv("GITHUB_ACTIONS")=="true" and outputs.parent.is_dir() and not outputs.exists() and
         not outputs.resolve().is_relative_to(root),"require fresh isolated Actions output")
    need(len(mirror_sha)==64 and all(ch in "0123456789abcdef" for ch in mirror_sha),"wrong exact map pin")
    s=raw(history/"qa/mapid_lab/galar_g02a_route01_native_events.rb",
          "ff82bbbe9e96b6a4d5bfd30f2bd92b83b6850773").decode("utf8")
    p=raw(history/"scripts/regions/GalarRoute01Pickups.rb",
          "5aa8e54e8bbe1c6c928dab0f0b4073227ebc2ceb").decode("utf8")
    g=raw(gate_history/"scripts/regions/GalarRoute01PostWealdSourceGate.rb",
          "150cd7285f7d73eee42b8a1ee212c4ea278d13d4")
    coordinates=(["7011",mirror_sha,"south_potion,7261,21,20,21,19,2","east_paralyze_heal,7262,25,12,26,12,4"])
    binding=sha256("\n".join(coordinates).encode()).hexdigest()
    p=replace(p,"  REVISION_PINS = {}.freeze",f'  REVISION_PINS = {{"{mirror_sha}"=>"{binding}"}}.freeze')
    p=replace(p,'      require "digest"\n','')
    p=replace(p,'      Digest::SHA256.hexdigest(([MAP_ID,@revision] + rows).join("\\n"))',
                '      BlueGalarRoute01NativePages.digest_binding(([MAP_ID,@revision] + rows).join("\\n"))')
    a='  # The external host pins final serialized Map7011 and exact authored binding.'
    entry='''  # Accept only a signed assembled map and exactly the same five complete
  # native event structures as the reviewed page recipe, not an ID subset.
  def adopt_compiled!(raw,role,revision:,binding_sha256:,verify_disk:,digest:,scope_ready:)
    return false if @plane || @live || ![verify_disk,digest,scope_ready].all?{|p|p.is_a?(Proc)} ||
      !raw.is_a?(RPG::Map) || !role || !verify_disk.call(raw,role,revision)
    return false unless BlueGalarRoute01Pickups::REVISION_PINS[revision]==binding_sha256 &&
      raw.events.keys.sort==ALL_IDS.sort && role.id==raw.tileset_id
    bare=Marshal.load(Marshal.dump(raw))
    bare.events.clear
    @scope_ready,@digest_binding=scope_ready,digest
    @adopted=raw
    prepare!(bare,role,expected_role_slot:raw.tileset_id,verify_preimage:proc{|map,g,_,_|
      map.equal?(bare)&&g.equal?(role)&&verify_disk.call(raw,role,revision)==true})
    return false unless raw.events.all?{|id,event|event_signature(event)==@canonical_events[id]}
    bind!(revision:revision,binding_sha256:binding_sha256,
      verify_mounted:proc{|mid,rev,plane,pages|
        mid==MAP && rev==revision && raw.equal?(@adopted) && @plane==plane && @pages==pages &&
          verify_disk.call(raw,role,revision)==true})
    true
  rescue StandardError
    false
  end

  def digest_binding(bytes)
    result=@digest_binding&.call(bytes)
    raise "candidate Route 1 binding digest unavailable" unless result.is_a?(String) && result.match?(/\\A[0-9a-f]{64}\\z/)
    result
  end

  def bound?
    @live==true
  end

'''
    s=replace(s,a,entry+a)
    s=replace(s,"      @live && rev==revision", "      @live && @scope_ready&.call==true && rev==revision")
    s=replace(s,"    @live && $game_map && $game_map.map_id==MAP",
          '    @live && @scope_ready&.call==true && $game_map && $game_map.map_id==MAP &&\n'
          '      defined?(BlueRegions) && BlueRegions.snapshot&.fetch("current",nil)=="GALAR"')
    s=replace(s,'      $game_self_switches[[MAP,b[:id],"A"]]=shown\n      $game_self_switches[[MAP,b[:id],"B"]]=shown && BlueGalarRoute01Pickups.picked_up?(key)',
          '      mirror([MAP,b[:id],"A"],shown)\n      mirror([MAP,b[:id],"B"],shown && BlueGalarRoute01Pickups.picked_up?(key))')
    s=replace(s,'    FLOCK.each_key{|id|$game_self_switches[[MAP,id,"A"]]=stage==:detour}',
                '    FLOCK.each_key{|id|mirror([MAP,id,"A"],stage==:detour)}')
    s=replace(s,'  def event_signature(value,depth=0)',
          '  def mirror(key,value)\n    $game_self_switches[key]=value unless $game_self_switches[key]==value\n  end\n\n'
          '  def event_signature(value,depth=0)')
    outputs.mkdir()
    files={"GalarRoute01NativePages.rb":s.encode(),"GalarRoute01Pickups.rb":p.encode(),
         "GalarRoute01PostWealdSourceGate.rb":g}
    for n,v in files.items():
        f=outputs/n;f.write_bytes(v)
        subprocess.run(["ruby","-c",str(f)],check=True,timeout=20)
    (outputs/"receipt.json").write_text(json.dumps({"map":7011,"map_sha256":mirror_sha,"binding_sha256":binding,
        "event_ids":[7261,7262,7263,7264,7265],"files":{k:sha256(v).hexdigest() for k,v in files.items()},
        "mirrors_only_changed_flags":True,"lifecycle_gate_required":True,"native":False,"installer":False},
        sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G01B_ROUTE1_ITEM_MIRROR_SOURCE_OK pages=5 unchanged_flags_preserved=true native=false")

if __name__=="__main__":
    compile_source(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],Path(sys.argv[4]))
