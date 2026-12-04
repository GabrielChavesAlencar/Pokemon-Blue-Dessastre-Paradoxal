# Headless test: actual pinned source methods, synthetic stand-ins for the engine only.
require ARGV.fetch(0)
require ARGV.fetch(1)
require_relative "../mapid_lab/sinnoh_physical_prologue_combined"

module BlueRegionStart
  def self.select_and_prepare; end
  def self.with_new_game; end
end
Event=Struct.new(:name,:x,:y)
Standing=Struct.new(:x,:y,:direction)
World=Struct.new(:map_id,:events)
Team=Struct.new(:party)
NativeMon=Struct.new(:species,:level)
Metadata=Struct.new(:blue_regions)
QA=BlueMapIDSinnohPrologueQA
ROOT=BlueMapIDLabRegionalStart

def expect(ok, message)
  raise message unless ok
end

def _INTL(text,*args)
  args.each_with_index { |v,i| text=text.gsub("{#{i+1}}",v.to_s) }
  text
end

def pbMessage(text)
  $messages << text
end

def pbConfirmMessage(text)
  $confirmations << text
  $nested << QA.ball(*$current) if $reenter
  $game_player.direction=2 if $move_during_confirmation
  $decision
end

def pbAddPokemonSilent(species, level)
  $added_calls << [species,level]
  $player.party << NativeMon.new($corrupt ? :RATTATA : species,level)
  $engine_obj=$player.party.last
  true
end

ROOT.singleton_class.prepend(Module.new do
  def record_prologue_starter!(region,mon)
    $received_objects << mon
    return false if $record_failure==:before
    result=super(region,mon)
    return false if $record_failure==:after
    result
  end
end)
expect(ROOT.enable!, "actual root marker API was not enabled")

def touch(key,id)
  row=(QA::ACTORS[key]||QA::BALLS[key]).first(3)
  $game_map=World.new(row[0],{id=>Event.new(key,row[1],row[2])})
  $game_player=Standing.new(row[1],row[2]+1,8)
  $current=[key,id]
  if QA::ACTORS.key?(key)
    QA.actor(key,id)
  else
    QA.ball(key,id)
  end
end

def reset(profile)
  region=profile==:visitor ? "HOENN" : "SINNOH"
  record={"version"=>1,"initial"=>region,"current"=>"SINNOH"}
  # Modeling the positive persisted result of real MapID fresh profile; no
  # preloaded S13 flags or pre-promoted stage for any scenario.
  record[ROOT::PROLOGUE]={"version"=>1,"region"=>"SINNOH","phase"=>"pending"} unless profile==:legacy
  $PokemonGlobal=Metadata.new(record)
  $player=Team.new([])
  $messages,$confirmations,$added_calls,$nested,$received_objects=[[],[],[],[],[]]
  $decision=true
  $reenter=$move_during_confirmation=$corrupt=false
  $record_failure=nil
  $engine_obj=nil
end

def progress
  expect(touch("SN_NPC_MOTHER",2), "native source Mother callback missing")
  expect(touch("SN_NPC_BARRY_INTRO",2), "native source Barry callback missing")
  expect(touch("SN_NPC_ROWAN_BRIEFCASE",3), "native source Rowan callback missing")
end

def no_grant
  expect($player.party.empty?&&ROOT.prologue_pending?("SINNOH"),"did not restore party/marker")
  expect($PokemonGlobal.blue_regions["sinnoh_pilot"]==
         {"mother_intro"=>true,"barry_intro"=>true,"rowan_briefcase_seen"=>true},"did not restore exact S13")
end

QA::BALLS.each_key.with_index(4) do |key,id|
  reset(:fresh)
  expect(touch(key,id)==:denied&&$confirmations.empty?,"ball bypasses real S13")
  expect(!touch("SN_NPC_BARRY_INTRO",2),"Barry bypasses Mother")
  progress
  $decision=false
  expect(touch(key,id)==:declined&&$added_calls.empty?,"decline mutated party")
  no_grant
  $decision=true
  $reenter=true
  expect(touch(key,id)==:starter_recorded&&$nested==[:already_busy],"reentrant physical choice duplicated")
  expected=QA::BALLS.fetch(key)[-1]
  expect($added_calls==[[expected,5]]&&$player.party.length==1&&$player.party.first.equal?($engine_obj)&&
         $received_objects.length==1&&$received_objects.first.equal?($engine_obj),"wrong actual unique object/level")
  expect(ROOT.prologue_in_progress?("SINNOH")&&!ROOT.prologue_pending?("SINNOH")&&
         $PokemonGlobal.blue_regions[ROOT::PROLOGUE]["starter"]==expected.to_s,"root marker not exact")
  QA::BALLS.each_key.with_index(4) { |target,j| expect(touch(target,j)==:denied,"post-grant replay") }
  expect($added_calls.size==1,"duplicate append")
end

key=QA::BALLS.keys.first
[:legacy,:visitor].each do |profile|
  reset(profile)
  expect(!touch("SN_NPC_MOTHER",2)&&touch(key,4)==:denied&&$confirmations.empty?&&$added_calls.empty?,
         "legacy/visitor escaped marker")
end
[:before,:after].each do |failure|
  reset(:fresh)
  progress
  previous=$PokemonGlobal.blue_regions[ROOT::PROLOGUE]
  $record_failure=failure
  expect(touch(key,4)==:record_failed,"root failure accepted")
  no_grant
  expect($PokemonGlobal.blue_regions[ROOT::PROLOGUE].equal?(previous),"marker was replaced rather than restored")
  $record_failure=nil
  expect(touch(key,4)==:starter_recorded,"retry did not recover after rollback")
end
reset(:fresh)
progress
$move_during_confirmation=true
expect(touch(key,4)==:context_changed&&$added_calls.empty?,"moved away during confirmation")
no_grant

reset(:fresh)
progress
existing=NativeMon.new(:RATTATA,7)
$player.party << existing
expect(touch(key,4)==:party_not_empty&&$player.party==[existing]&&$added_calls.empty?,"nonempty party damaged")

reset(:fresh)
progress
$corrupt=true
expect(touch(key,4)==:grant_failed&&$received_objects.empty?,"wrong species reached root")
no_grant

puts "MAPID_SINNOH_PHYSICAL_STARTER_SOURCE_TRANSACTION_OK variants=3 decline=3 reentry=3 legacy=1 visitor=1 root_rollback=2 context_change=1 nonempty_party=1 wrong_species=1 native=0 installed=0"
