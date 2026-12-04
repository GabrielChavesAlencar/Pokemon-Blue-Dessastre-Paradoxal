# Ruby policy tests use doubles only. Never Game.exe evidence.
require_relative "../mapid_lab/sinnoh_physical_prologue_scene"

def assert(message, value)
  raise message unless value
end

g=BlueMapIDSinnohPrologueDraft
module BlueMapIDLabRegionalStart
  class << self
    attr_accessor :initial_region, :marker
  end
  def self.prologue_pending?(region)
    return @marker if region == "SINNOH" && @initial_region == "SINNOH"
    false
  end
  def self.record_prologue_starter!(*)
    raise "Detached runtime must never grant"
  end
end
root=BlueMapIDLabRegionalStart
$game_map=Struct.new(:map_id).new(3005)
root.initial_region="SINNOH"
root.marker=nil
assert("legacy stays neutral", g.lake_entry_allowed? && g.rowan_contact(3)==:not_fresh_sinnoh)
root.initial_region="HOENN"
root.marker=true
assert("visiting trainer stays neutral", g.lake_entry_allowed? && g.rowan_contact(3)==:not_fresh_sinnoh)
root.initial_region="SINNOH"
root.marker=true
assert("fresh gate remains closed", !g.lake_entry_allowed? && g.rowan_contact(3)==:waiting_for_s13)
g::BALLS.each_key.with_index(4) do |key,id|
  assert("not executable without physical S13 receipt", g.ball_contact(key,id)==:waiting_for_s13)
  assert("wrong callback event cannot delegate", g.ball_contact(key,id+1)==:wrong_map_or_event)
  assert("requires Rowan", g.offer_decision(key,pending:true,s13:true,rowan:false,completed:false)==:waiting_for_rowan)
  assert("no final provider in draft", g.offer_decision(key,pending:true,s13:true,rowan:true,completed:false)==:candidate_only_no_provider)
  assert("explicitly reject replay", g.offer_decision(key,pending:true,s13:true,rowan:true,completed:true)==:already_received)
  root.marker=false
  assert("root pending cleared denies repeat", g.ball_contact(key,id)==:not_fresh_sinnoh)
  root.marker=true
end
$game_map.map_id=3009
assert("wrong map cannot delegate", g.rowan_contact(3)==:wrong_map_or_event)
assert("arbitrary species cannot be selected", g.offer_decision("SN_BALL_RATTATA",pending:true,s13:true,rowan:true,completed:false)==:not_a_ball)
puts "MAPID_SINNOH_PHYSICAL_SCENE_POLICY_OK balls=3 legacy=1 visitor=1 replay_denied=1 grants=0 native=0"
