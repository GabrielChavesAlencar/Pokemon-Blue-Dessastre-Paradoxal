module PaldeaTreasureHunt
  module A
    STORE=:@story
    def self.current_state(world); world.instance_variable_get(STORE) || {}; end
  end
  module F
    def self.owner?(map,event,id,name); map.events[id].equal?(event) && event.name==name; end
  end
  def self.briefed?(world); world.instance_variable_get(:@briefed); end
end
module EventHandlers
  def self.add(*); end
end
# INSERT Data/MapIDAsado.rb
class AsadoTest
  def assert(value); raise "assertion #{$checks}" unless value; $checks+=1; end
  def refute(value); assert(!value); end
  def assert_equal(expected,actual); assert(expected==actual); end
  def assert_nil(actual); assert(actual.nil?); end
  Q=PaldeaAsadoTitan
  Actor=Struct.new(:name,:x,:y)
  Map=Struct.new(:map_id,:events)
  def setup
    @world=Object.new
    @world.instance_variable_set(:@briefed,true)
    @seen=[]
    @edition=:Scarlet
    @heals=0
  end

  def act(role, result:1, share:true, map:8034, confuse:false, race:false)
    a=Actor.new(Q::LABELS.fetch(role),5,6)
    Q.run(global:@world,map:Map.new(map,{3=>a}),event:confuse ? a.dup : a,id:3,step:role,
          edition:@edition,battle:->(phase,row) {
            @seen<<[phase,*row]
            @world.instance_variable_set(Q::A::STORE,{"other"=>true}.freeze) if race
            result
          },feed:->(ride) { @seen<<ride; share },heal:-> { @heals+=1 })
  end

  def test_variant_order_reload_and_defeat
    assert_equal :wrong_owner,act(:first,map:8004)
    assert_equal :wrong_owner,act(:first,confuse:true)
    assert_equal :earlier_phase_required,act(:pursuit)
    refute Q.access?(@world)
    @world.instance_variable_set(:@briefed,false)
    assert_equal :briefing_required,act(:first)
    @world.instance_variable_set(:@briefed,true)
    assert_equal :unfinished,act(:first,result:0)
    assert_equal :lost_retry,act(:first,result:2)
    assert_equal 1,@heals
    refute Q.stage(@world)
    assert_equal :pursuit,act(:first)
    @world=Marshal.load(Marshal.dump(@world))
    assert_equal :already_done,act(:first)
    assert_equal :earlier_phase_required,act(:meal)
    assert_equal :lost_retry,act(:pursuit,result:2)
    refute Q.access?(@world)
    assert_equal :herba_room,act(:pursuit)
    assert Q.access?(@world)
    refute Q.glide_receipt?(@world)
    assert_equal :unfinished,act(:meal,share:false)
    assert_equal :complete,act(:meal)
    assert Q.glide_receipt?(@world)
    assert_equal :already_done,act(:meal)
    assert_equal :KORAIDON,@seen.last
    assert_equal :GREAT_TUSK,@seen[0][1]
    assert_equal 2,@heals
  end

  def test_violet_uses_iron_treads_scovillain_and_miraidon
    @edition=:Violet
    assert_equal :pursuit,act(:first)
    assert_equal :herba_room,act(:pursuit)
    assert_equal :complete,act(:meal)
    assert_equal [:pursuit,:IRON_TREADS,:QUARKDRIVE,[:RAPIDSPIN,:IRONHEAD,:KNOCKOFF,:STOMPINGTANTRUM],:MIRAIDON],@seen[1]
    assert_equal :MIRAIDON,@seen.last
    assert_equal [:SCOVILLAIN,:CHLOROPHYLL,[:FIREFANG,:RAZORLEAF,:SCARYFACE,:HEADBUTT]],Q::PARTNER
  end

  def test_refuses_unknown_edition_or_concurrent_state_change
    @edition=:Other
    assert_equal :bad_edition,act(:first)
    @edition=:Violet
    assert_equal :unfinished,act(:first,race:true)
    assert_nil Q.stage(@world)
    assert Q::A.current_state(@world)["other"]
  end
end


$checks=0
AsadoTest.instance_methods(false).grep(/^test_/).each do |m|
  suite=AsadoTest.new
  suite.setup
  suite.send(m)
end
puts "ASADO_TITAN_OK #{$checks}"
module GameData
  module Species
    def self.exists?(name); !name.nil?; end
  end
  module TerrainTag
    T=Struct.new(:id_number,:land_wild_encounters,:shows_grass_rustle,:deep_bush,:can_surf,:ice,:ledge)
    def self.get(n); T.new(n,true,false,false,false,false,false); end
  end
end
class PokemonEncounters; end
# INSERT Data/MapIDHabitat.rb
$PokemonGlobal=Struct.new(:surfing).new(false)
$game_player=Struct.new(:x,:y).new(0,0)
$game_map=Struct.new(:map_id,:width,:height).new(8034,116,50)
def $game_map.terrain_tag(*); GameData::TerrainTag.get(241); end
plan=MAPID_HABITATS.fetch("maps")
H=BluePaldeaHabitat
H.bind!(MAPID_HABITATS,terrain_number:241,edition:-> { $edition },daypart:-> { $period },
        map_digest:->(mid) { plan.find { |row| row["map_id"]==mid }.fetch("map_sha256") })
sand=plan.find { |row| row["map_id"]==8034 }
hab=sand["habitats"].first
count=0
H::EDITIONS.product(H::SEASONS).each do |version,period|
  $edition=version
  $period=period
  rows=H.dex_methods(8034,H.dex_variant).fetch(:Land)
  raise "edition" unless rows.any? { |row| row[1]==:STONJOURNER }==(version=="scarlet")
  hab.fetch("cells").each do |x,y|
    $game_player.x,$game_player.y=x,y
    raise "wild table mismatch" unless H.here==[:Land,17,rows]
    count+=1
  end
  sand.fetch("reserved").each do |x,y|
    $game_player.x,$game_player.y=x,y
    raise "unprotected transit" if H.here
  end
end
raise "cell count" unless count==296
puts "ASADO_HABITAT_OK #{count}"
