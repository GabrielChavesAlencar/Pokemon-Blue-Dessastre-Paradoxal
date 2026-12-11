# Runs only in source QA. The revised method is not installed or loaded by the game.
require_relative "kalos_parfum_progression_source"
provider=File.binread("kalos-provenance/scripts/regions/KalosCamphrier.rb")
old=<<~'CONTROL'
    !!(post && post.id == 402 && post.map_id == map.map_id &&
       post.name == "KALOS_SHAUNA_WEST" && [post.x, post.y] == [7, 14] &&
       actor.pbFacingEvent(true).equal?(post))
CONTROL
position=old.lines.map { |l| "    "+l }.join
# The exact method body is reviewed rather than matching a loose coordinate expression.
need(provider.scan(position).length==1,"Cut lookup anchor changed")
patch=<<~'RUBY'
    approved=if map.map_id != 5106 || !map.respond_to?(:width) || !map.respond_to?(:height)
      nil
    elsif [map.width,map.height] == [31,29]
      [7,14]
    elsif [map.width,map.height] == [81,108] && defined?(BlueKalosParfumSourceSeal) &&
          BlueKalosParfumSourceSeal.respond_to?(:verified_map?) &&
          BlueKalosParfumSourceSeal.verified_map?(map)
      [14,65]
    end
    !!(approved && post && post.id==402 && post.map_id==5106 &&
       post.name=="KALOS_SHAUNA_WEST" && [post.x,post.y]==approved &&
       actor.pbFacingEvent(true).equal?(post))
RUBY
fixed=provider.sub(position,patch.lines.map { |l| "    "+l }.join)
need(fixed!=provider,"did not create proposed source splice")
# Only the one exact method body is loaded in this mock process.
start=fixed.index("  def self.cut_context?")
finish=fixed.index("  def self.garden_cut_choice",start)
eval("module BlueKalosCamphrier\n"+fixed[start...finish]+"end\n",TOPLEVEL_BINDING,"approved Parfum Cut adapter proposal")
class Layout
  attr_accessor :map_id,:events,:width,:height
  def initialize(id,width,height,events)
    @map_id,@width,@height,@events=id,width,height,events
  end
end
module BlueKalosParfumSourceSeal
  class << self; attr_accessor :owned; end
  def self.verified_map?(map); map.equal?(owned); end
end

c=BlueKalosCamphrier
actor=$game_player.post
legacy=Layout.new(5106,31,29,{402=>actor})
$game_map=legacy
actor.x,actor.y=7,14
need(c.cut_context?($story,legacy,$game_player,$bag),"legacy event stopped working")
proposal=Layout.new(5106,81,108,{402=>actor})
$game_map=proposal
actor.x,actor.y=14,65
need(!c.cut_context?($story,proposal,$game_player,$bag),"unsealed draft unexpectedly admitted")
BlueKalosParfumSourceSeal.owned=proposal
need(c.cut_context?($story,proposal,$game_player,$bag),"sealed approved position refused")
count=0
[[:wrong_map,-> { proposal.map_id=5022 }],
 [:wrong_event,-> { actor.id=403 }],
 [:wrong_actor_map,-> { actor.map_id=5111 }],
 [:legacy_coords_on_draft,-> { actor.x,actor.y=7,14 }],
 [:different_focus,-> { $game_player.post=actor.dup }],
 [:foreign_layout,-> { BlueKalosParfumSourceSeal.owned=legacy }],
 [:already_claimed,-> { $story["parfum_cut_hm"]="HM01" }]].each do |name,change|
  proposal.map_id=5106
  actor.id,actor.map_id,actor.x,actor.y=402,5106,14,65
  BlueKalosParfumSourceSeal.owned=proposal
  $game_player.post=actor
  $story.delete("parfum_cut_hm")
  change.call
  need(!c.cut_context?($story,proposal,$game_player,$bag),"Cut rejected wrong context: #{name}")
  count+=1
end
puts "MAPID_KALOS_PARFUM_CUT_RELOCATION_CONTRACT_OK "+JSON.generate(
   legacy:[7,14],approved:[14,65],negative_cases:count,layout_seal_required:true,
   native:false,mounted:false,installer:false)
