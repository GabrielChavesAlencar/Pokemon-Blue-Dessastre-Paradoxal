# Run with working directory set to a disposable copy of the game.
module RPG
  AudioFile = Struct.new(:name,:volume,:pitch)
end
module BlueMusic
  def self.entry(scope,key); $prefs[[scope,key]]; end
  def self.audio_for(scope,key); $manual&.clone; end
  def self.kanto_factory_pool?(option,row); row[1]=="factory"; end
  def self.trainer_category(trainer); trainer==:GYM ? "gym" : "trainer"; end
  def self.valid_track?(name); File.file?("Audio/BGM/"+name); end
  def self.apply_map(world); true; end
end
module MapIDRegional
  def self.current; $region; end
end
module PBDayNight
  def self.isNight?; $night; end
end
module BlueJohtoPilot
  def self.hgss_battle_audio(*); "stale"; end
end
def pbGetWildBattleBGM(*); RPG::AudioFile.new("native"); end
def pbGetWildVictoryBGM(*); RPG::AudioFile.new("native"); end
def pbGetTrainerBattleBGM(*); RPG::AudioFile.new("native"); end
def pbGetTrainerBattleBGMFromType(*); RPG::AudioFile.new("native"); end
def pbGetTrainerVictoryBGM(*); RPG::AudioFile.new("native"); end
def assert_audio(label,value)
  raise label unless value
  $checks+=1
end
$checks=0
$PokemonGlobal=Struct.new(:nextBattleBGM,:nextBattleVictoryBGM).new
$prefs={}
load ENV.fetch("REGION_MUSIC_TEST","Data/MapIDRegionMusic.rb")
assert_audio("old IDs",!BlueJohtoPilot.hgss_battle_audio("Johto"))
MapIDRegionMusic::TRACKS.each_key do |key|
  assert_audio("track #{key}",MapIDRegionMusic.audio(key))
end
MapIDRegionMusic::FIELD.each do |id,cue|
  world=Struct.new(:map_id).new(id)
  map=Struct.new(:autoplay_bgm,:bgm).new(false,RPG::AudioFile.new(""))
  world.instance_variable_set(:@map,map)
  BlueMusic.apply_map(world)
  assert_audio("field #{id}",map.autoplay_bgm && map.bgm.name==MapIDRegionMusic.audio(cue).name)
  map.bgm.name="script"
  BlueMusic.apply_map(world)
  assert_audio("script #{id}",map.bgm.name=="script")
  map.autoplay_bgm=false
  map.bgm.name=""
  $prefs[["map",id]]=[id,"mute"]
  BlueMusic.apply_map(world)
  assert_audio("mute #{id}",!map.autoplay_bgm)
  $prefs.clear
  next unless MapIDRegionMusic::DAY_ONLY.include?(cue)
  $night=true
  BlueMusic.apply_map(world)
  assert_audio("day only #{id}",!map.autoplay_bgm)
  $night=false
end
{"Johto"=>"HGSS","Sinnoh"=>"DPPT","Hoenn"=>"ORAS","Kalos"=>"XY","Alola"=>"SM","Galar"=>"SwSh"}.each do |region,prefix|
  $region=region
  assert_audio(region,pbGetTrainerBattleBGMFromType(:YOUNGSTER).name.start_with?(prefix+" "))
  assert_audio(region,pbGetTrainerBattleBGM([:YOUNGSTER]).name.start_with?(prefix+" "))
  if region!="Johto"
    assert_audio(region,pbGetTrainerVictoryBGM(:YOUNGSTER).name.start_with?("../../Audio/BGM/"+prefix))
  end
  next if %w[Alola Galar].include?(region)
  assert_audio(region,pbGetWildBattleBGM([]).name.start_with?(prefix+" "))
  assert_audio(region,pbGetWildVictoryBGM.name.start_with?("../../Audio/BGM/"+prefix))
  assert_audio(region,pbGetTrainerBattleBGMFromType(:GYM).name.include?("Gym Leader"))
end
$region="Johto"
assert_audio("rival",pbGetTrainerBattleBGMFromType(:BLUE_JOHTO_RIVAL).name.include?("138"))
assert_audio("Falkner",pbGetTrainerBattleBGMFromType(:BLUE_JOHTO_FALKNER).name.include?("143"))
$region="Sinnoh"
assert_audio("Barry",pbGetTrainerBattleBGMFromType(:BLUE_SINNOH_RIVAL).name.include?("029"))
%w[Johto Hoenn Sinnoh Kalos Alola Galar Unova Paldea].each do |region|
  $region=region
  $PokemonGlobal.nextBattleBGM=RPG::AudioFile.new("story")
  $PokemonGlobal.nextBattleVictoryBGM=RPG::AudioFile.new("win")
  assert_audio(region,pbGetWildBattleBGM([]).name=="story" && pbGetTrainerBattleBGM([]).name=="story")
  assert_audio(region,pbGetTrainerVictoryBGM([]).name=="win" && pbGetWildVictoryBGM.name=="win")
  $PokemonGlobal.nextBattleBGM=$PokemonGlobal.nextBattleVictoryBGM=nil
  $prefs[["global","trainer"]]=["trainer","custom"]
  $manual=RPG::AudioFile.new("custom")
  assert_audio(region,pbGetTrainerBattleBGM([]).name=="custom")
  $prefs.clear
end
["Kanto","Décadas","Kitakami","Unova","Paldea",nil].each do |region|
  $region=region
  assert_audio("preserve defaults",pbGetWildBattleBGM([]).name=="native" && pbGetTrainerBattleBGM([]).name=="native")
end
$region="Kitakami"
$game_map=Struct.new(:map_id).new(8063)
actor=Struct.new(:trainer_type,:name).new(:PALDEA_QA_CARMINE,"Carmine")
assert_audio("Carmine",pbGetTrainerBattleBGM([actor]).name=="Pokemon SV Carmine Battle.ogg")
assert_audio("double",pbGetTrainerBattleBGM([actor,actor]).name=="native")
$PokemonGlobal.nextBattleBGM=RPG::AudioFile.new("event")
assert_audio("Carmine event",pbGetTrainerBattleBGM([actor]).name=="event")
$PokemonGlobal.nextBattleBGM=nil
$game_map.map_id=8064
assert_audio("Carmine elsewhere",pbGetTrainerBattleBGM([actor]).name=="native")
puts "OK #{$checks} regional music checks"
