# Detached proof using unchanged Journey code, not an installed engine.
require_relative "kalos_campaign_k11_legendary_state"
require_relative "../scripts/battle_polish/Journey"
require_relative "../qa/kalos_campaign/k11_journey_witness"
module BlueCampaign
  def self.active?; $campaign; end
  def self.wild_level; 63; end
end
module BlueStory
  def self.enabled?; $story; end
  def self.cap; 52; end
  def self.adjust(mon, cap)
    raise "wrong cap" unless cap == 52
    $story_calls += 1
    copy = Marshal.load(Marshal.dump(mon))
    copy.species = $replace_with if $replace_with
    $during_policy.call if $during_policy
    copy
  end
end
EffectiveMon = Struct.new(:species, :level, :effects) do
  def reset_moves; effects << :moves; end
  def calc_stats; effects << :stats; end
  def heal; effects << :heal; end
end
def attempt_fixture(primary="XERNEAS")
  local=setup
  $campaign=true
  $story=false
  $story_calls=0
  $replace_with=nil
  $during_policy=nil
  check(BlueKalosFlareLegendary.choose(primary),"fixture choice refused")
  [BlueKalosFlareLegendary.record(local), EffectiveMon.new(primary.to_sym,50,[])]
end

witness=KalosK11JourneyWitnessFixture
state=BlueKalosFlareLegendary
row, source=attempt_fixture
$player.party << EffectiveMon.new(:XERNEAS,60,[])
[:ko, :run].zip([1,3]).each do |case_name, decision|
  result=witness.run(source) do |foe|
    check(!foe.equal?(source) && foe.species==source.species && foe.level==63 &&
          foe.effects==[:moves,:stats,:heal],"policy clone missing (#{case_name})")
    decision
  end
  check(result==:retry && row["climax"].nil? && row["pending_review"].nil?,
        "normal failure jumped or locked climax (#{case_name})")
end
result=witness.run(source) { |foe| $player.party << foe; 4 }
check(result==:captured && row["climax"]=="XERNEAS" && source.level==50 && source.effects.empty?,
      "real Journey effective party capture failed or source mutated")
check(witness.run(source) { raise "duplicate battle" }==:blocked, "duplicate climax accepted")

row, source=attempt_fixture("YVELTAL")
$story=true
$player.party=Array.new(6) { EffectiveMon.new(:PIKACHU,50,[]) }
result=witness.run(source) do |foe|
  check(!foe.equal?(source) && foe.level==63,"story policy bypassed")
  $PokemonStorage.container.slots[1]=foe
  4
end
check(result==:captured && $story_calls==1 && row["climax"]=="YVELTAL","effective Box custody not accepted")
BlueKalosOpening.flags[BlueKalosLeagueHall::ARCHIVE]={
  "schema"=>1,"source"=>BlueKalosLeagueHall::SOURCE,"az_native_win"=>false,
  "party"=>[{"species"=>"PIKACHU","form"=>0,"level"=>63}]
}
second=EffectiveMon.new(:XERNEAS,55,[])
check(witness.run(second) { |foe| $PokemonStorage.container.slots[0]=foe; 4 }==:captured &&
      row["revisit"]=="XERNEAS" && !state.species_here,"same-site Hall revisit could not finish")

[[:source, :review], [:clone, :review], [:nothing, :review], [:swap, :review]].each do |fake, expected|
  row, source=attempt_fixture
  observed=witness.run(source) do |foe|
    case fake
    when :source then $player.party << source
    when :clone then $player.party << foe.dup
    when :swap then $PokemonStorage.container=Container.new([foe,nil])
    end
    4
  end
  check(observed==expected && row["climax"].nil? && row["pending_review"]=="climax",
        "accepted unverified custody #{fake}")
end

row, source=attempt_fixture
$story=true; $replace_with=:PIKACHU
check(witness.run(source) { raise "battle played with wrong selected species" }==:blocked &&
      $story_calls==1 && row["climax"].nil? && !row["pending_review"],
      "a species replacement was bypassed or granted")
$replace_with=nil
$during_policy=-> { $game_player=$game_player.dup }
check(witness.run(source) { raise "battle played outside initial actor" }==:blocked &&
      row["climax"].nil?, "between-layer context change accepted")
$during_policy=nil
$player.party=Array.new(6) { EffectiveMon.new(:PIKACHU,50,[]) }
$PokemonStorage.container.slots.fill(EffectiveMon.new(:PIKACHU,50,[]))
check(witness.run(source) { raise "full capacity" }==:blocked && row["climax"].nil?,
      "full inventory allowed a battle into capture")

row, source=attempt_fixture
$campaign=false
check(witness.run(source) { |foe| check(foe.equal?(source),"noncampaign was cloned"); $player.party << foe; 4 }==:captured &&
      row["climax"]=="XERNEAS" && source.level==50, "campaign-independent behavior altered")

row, source=attempt_fixture
begin
  witness.run(source) { |foe| $player.party << foe; raise "fixture engine interrupted" }
rescue RuntimeError => e
  raise unless e.message == "fixture engine interrupted"
end
check(row["climax"].nil? && row["pending_review"]=="climax","interruption advanced or enabled retry")

# The ordinary unaffected path still applies the project's original scaling.
$story=true; $replace_with=:PIKACHU
ordinary=EffectiveMon.new(:YVELTAL,20,[])
original_only=Class.new do
  attr_reader :foe
  def initialize(*args); @foe=args.fetch(2).fetch(0); end
  prepend BlueJourney::WildTeams
end
regular=original_only.new(nil,[],[ordinary],nil,nil).foe
check(regular.species==:PIKACHU && regular.level==63 && regular.effects==[:moves,:stats,:heal] &&
      ordinary.species==:YVELTAL && ordinary.level==20,
      "default Journey encounters changed")
puts "KALOS_K11_JOURNEY_WITNESS_FIXTURE_OK original_policy=unchanged effective_party_box_revisit=passed counterfeit_and_full=denied physical_binding=absent"
