# Source contract only. Simulated UI responses do not count as a native battle, reward, or map install.
require "digest"
require "json"

class << self
  def need(ok, message)
    raise message unless ok
  end
end

raw=File.binread("kalos-provenance/scripts/regions/KalosCamphrier.rb")
need(Digest::SHA1.hexdigest("blob #{raw.bytesize}\0" + raw)=="85f1dedce1adfc6a88ee8a5b76690b84cd0c6907",
     "unexpected official Camphrier callback source")
bridge=File.binread("kalos-provenance/scripts/regions/KalosRouteSeven.rb")
need(bridge.include?('RESULTS = {1 => "defeated", 4 => "caught"}.freeze'),"native bridge result contract moved")
load "kalos-provenance/scripts/regions/KalosCamphrier.rb"
load "kalos-provenance/scripts/regions/KalosRouteSeven.rb"

module BlueKalosOpening
  def self.flags; $story; end
  def self.regional_state; :qa; end
end

module BlueKalosPostViola
  def self.r04_open?; true; end
end

module BlueRegions
  def self.known?(region); region=="KALOS"; end
  def self.local_achievements(state, region); state==:qa && region=="KALOS" ? ["BUG"] : []; end
end

class << BlueKalosCamphrier
  def _INTL(text,*args); text; end
  def pbMessage(text); end
  def pbConfirmMessage(text); true; end
end

Actor=Struct.new(:id,:map_id,:name,:x,:y)
Map=Struct.new(:map_id,:events)
Hero=Struct.new(:post) do
  def pbFacingEvent(_force); post; end
end

c=BlueKalosCamphrier
r=BlueKalosRouteSeven
$story={"viola_defeated"=>true,"sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR"}
need(!c.butler && !c.shauna(:west) && !r.bridge_open?,"puzzle or bridge opened before keeper")
$story["shabboneau_briefed"]=true
need(!c.butler && !c.tracks(:east) && !r.bridge_open?,"loan or bridge opened prematurely")
need(c.shauna(:west) && !c.tracks(:west) && c.tracks(:east),"first Shauna/track pair changed")
need(!c.butler && !r.bridge_open?,"first Furfrou stage opened bridge")
need(c.shauna(:east) && !c.tracks(:east) && c.tracks(:west),"second Shauna/track pair changed")
need($story["furfrou_found"]==true && c.butler && !c.butler &&
     $story["palace_flute_loan"]==true && !r.bridge_open?,"loan is not unique or bypasses Snorlax")
$bag=Object.new
actor=Actor.new(402,5106,"KALOS_SHAUNA_WEST",7,14)
$game_map=Map.new(5106,{402=>actor})
$game_player=Hero.new(actor)
need(c.cut_context?($story,$game_map,$game_player,$bag),"old Cut actor no longer admitted")
actor.x,actor.y=14,65
need(!c.cut_context?($story,$game_map,$game_player,$bag),"known Cut relocation blocker resolved; update receipt")
puts "MAPID_KALOS_PARFUM_PROGRESS_SOURCE_OK "+JSON.generate(
  keeper_required:true, stages:2, loan_once:true, loan_opens_bridge:false,
  cut_old:[7,14], cut_draft:[14,65], cut_relocation_needed:true,
  tested_in_game:false, mounted:false, installed:false)
