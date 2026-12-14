# Exercise the real bridge against the compiled scratch tree, but not Game.exe.
world_arg,activation_arg=ARGV
load File.expand_path("galar_g02_windows_rail_ruby_assets.rb",__dir__)
require_relative "../../scripts/regions/GalarRoute2RailBridge"
world=File.realpath(world_arg)
staging=File.realpath(activation_arg)
load File.join(world,"Runtime/GalarRailEngineEnvelope.rb")
load File.join(world,"Runtime/GalarOpeningAssetWitness.rb")
class Game_Event
  def refresh; end
end
class Game_SelfSwitches
  def [](key); false; end
end
class Scene_Map
  def transfer_player; end
end
module EventHandlers
  @seen={}
  def self.add(group,key,fn)
    raise "duplicate adapter" if @seen.key?([group,key])
    @seen[[group,key]]=fn
  end
  def self.attached; @seen.keys;end
end
paths={world:world,activation:staging}
read=->(area,path){
  dir=paths.fetch(area)
  f=File.join(dir,path)
  raise "unsafe scratch path" unless File.file?(f)&&!File.symlink?(f)&&
     File.realpath(f).start_with?(dir+File::SEPARATOR)
  File.binread(f)
}
w=read.call(:world,"receipt.json"); a=read.call(:activation,"receipt.json")
reviewed=JSON.parse(w)
ready=false
loaded=[]
verify=->(maps,digest,pin){
  maps.size==4&&[maps[:city][:id],maps[:wild_hall][:id]]==[7001,7099]&&
    digest==JSON.parse(a)["rail"]&&pin==reviewed["files"]["Runtime/rail-world-audit.json"]
}
opts={root:world,read:read,world:w,world_pin:Digest::SHA256.hexdigest(w),activation:a,
  activation_pin:Digest::SHA256.hexdigest(a),
  engine_load:->(name,source){loaded<<name;eval(source,TOPLEVEL_BINDING,name,1);true},
  decode:->(bytes){Marshal.load(bytes)},isolated:-> { true },opening_ready:-> {ready},world_live:verify}
ck(!BlueGalarRoute2RailBridge.prepare(**opts.merge(activation_pin:"0"*64))&&loaded.empty?,"invalid pin accepted")
tampered=->(area,path){read.call(area,path)+(path=="GalarRoute2Session.rb" ? "\n# changed" : "")}
ck(!BlueGalarRoute2RailBridge.prepare(**opts.merge(read:tampered))&&loaded.empty?,"altered script accepted")
arm=BlueGalarRoute2RailBridge.prepare(**opts)
ck(arm.is_a?(Proc)&&loaded.empty?&&arm.call==false&&loaded.empty?,"armed before opening ready")
ready=true
ck(arm.call==true&&loaded.size==10&&loaded.uniq.size==10,"exact coordinated mount rejected")
ck(BlueGalarRoute2Story.active&&BlueGalarFirstRailJourney.active&&
  EventHandlers.attached.sort==[[:on_enter_map,:blue_galar_station_leon_refresh],
  [:on_leave_map,:blue_galar_native_first_rail]].sort,"missing real observer adapters")
ck(!BlueGalarFirstRailJourney.active.traveled?&&arm.call==false,"fabricated arrival or double mount")
puts "MAPID_GALAR_G02_ROUTE2_RAIL_HOST_BRIDGE_OK contacts=5 observers=2 tamper_refused=true native=false"
