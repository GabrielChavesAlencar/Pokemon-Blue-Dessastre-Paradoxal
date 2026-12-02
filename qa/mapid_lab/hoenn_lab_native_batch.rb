# Hoenn Lab: native terrain seam; no scripted warps or story events.
module BlueMapIDComposedQA
  def self.need(ok,text); raise text unless ok; end
  def self.position; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.cross(from,to,d)
    original = $map_factory
    need(position == from && !pbMapInterpreter.running? && !$game_temp.player_transferring,"seam start")
    need($game_player.passable?(from[1],from[2],d),"stock geometry edge blocked #{from}")
    $game_player.move_generic(d,true)
    t = System.uptime + 4
    while $game_player.moving?
      Graphics.update
      Input.update
      $game_player.update
      need(System.uptime < t,"animation timeout")
    end
    $scene.updateMaps
    $scene.updateSpritesets
    Graphics.update
    need(position == to && $map_factory.equal?(original) && !pbMapInterpreter.running? &&
      !$game_temp.player_transferring,"native joined geography expected #{to}, saw #{position}")
  end
  def self.pair(a,b,d,back)
    if $scene.respond_to?(:dispose)
      $scene.dispose
    end
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y = a
    Game.start_new
    need(position == a && !$game_player.through && !$DEBUG,"geometry QA start drift")
    $scene.createSpritesets
    Graphics.transition(0)
    cross(a,b,d)
    cross(b,a,back)
  end
  def self.dive_move(pkmn)
    need(pkmn && pkmn.hasMove?(:DIVE) &&
         pbCanUseHiddenMove?(pkmn,:DIVE,false),"stock Dive eligibility refused certified point")
    need(pbUseHiddenMove(pkmn,:DIVE),"stock Dive callback refused")
  end
  def self.stage(profile,text)
    File.binwrite(File.join(profile,"stage.txt"),text)
  end
  def self.run
    profile=File.realpath(ENV.fetch("BLUE_MAPID_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    need(File.dirname(saves).downcase == profile.downcase,"scratch profile drift")
    Game.initialize
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    need(Settings::LANGUAGES.size <= 1,"native language selector not supported")
    Game.set_up_system
    mode=ENV.fetch("BLUE_MAPID_HOENN_HR03_MODE")
    xy=ENV.fetch("BLUE_MAPID_HOENN_HR03_POINT").split(",").map { |n| Integer(n) }
    need(xy.size==2 && xy.all? { |x| x>=0 },"invalid source point")
    slot=SaveData.get_full_path("File A")
    need(File.dirname(File.expand_path(slot)).downcase==saves.downcase &&
         File.basename(slot)=="File A.rxdata","not a controlled slot")
    if mode=="reload"
      stage(profile,"cold reload under Rota 124")
      need(Dir.children(saves)==["File A.rxdata"] && !File.symlink?(slot),"unexpected cold reload slot")
      need(GameData::MapMetadata.try_get(2002)&.dive_map_id==2003,"extended Dive metadata did not persist")
      SaveData.mark_values_as_unloaded
      Game.load(SaveData.read_from_file(slot))
      $scene.createSpritesets
      Graphics.transition(0)
      need(position==[2003,*xy] && $PokemonGlobal.diving && !$PokemonGlobal.surfing &&
           $player.money==124 && $player.party.first.hasMove?(:DIVE),
           "cold reload map, vehicle or save state differs")
      stage(profile,"native resurfacing after cold reload")
      dive_move($player.party.first)
      need(position==[2002,*xy] && !$PokemonGlobal.diving && $PokemonGlobal.surfing,"native resurface failed")
      File.binwrite(File.join(profile,"surface.txt"),[ENV.fetch("BLUE_MAPID_NONCE"),2002,*xy,1].join(","))
      return
    end
    need(mode=="seed" && Dir.empty?(saves),"need an empty owned profile for seed")
    stage(profile,"compile exact Hoenn seam")
    data="Data/map_connections.dat"
    legacy=load_data(data)
    expected=[[2000,"N",0,2001,"S",0]]
    ids=[2000,2001,2002,2003]
    need(legacy.is_a?(Array) && (legacy.flat_map { |r|r.values_at(0,3) } & ids).empty?,"legacy graphs overlap")
    Compiler.send(:compile_connections,"Data/blue-lab-hr02b-connections.txt")
    read=load_data(data)
    need(read==expected,"compiled seam mismatch")
    save_data(legacy+read,data)
    MapFactoryHelper.clear
    stage(profile,"native Hoenn Littleroot to Route 101 and back")
    pair([2000,10,0],[2001,10,19],8,2)
    [2002,2003].each do |id|
      stage(profile,"native load of Route 124 terrain #{id}")
      world=load_data(sprintf("Data/Map%03d.rxdata",id))
      $map_factory.setup(id)
      need($game_map.map_id==id && world.events.empty? &&
           [$game_map.width,$game_map.height]==[world.width,world.height],
           "Route 124 mapped terrain identity failed")
    end
    need(Dir.empty?(saves),"geometry proof produced save")
    stage(profile,"compile authentic remapped DiveMap without changing existing maps")
    original=GameData::MapMetadata::DATA.dup
    need(!original.key?(2002) && !original.key?(2003) &&
         original.values.none? { |m| m.dive_map_id==2003 },"foreign Dive target already present")
    Compiler.send(:compile_map_metadata,"Data/blue-lab-hr03-metadata.txt")
    compiled=GameData::MapMetadata::DATA.dup
    need(compiled.keys.sort==[2002,2003] && compiled[2002].dive_map_id==2003 &&
         compiled[2003].dive_map_id.nil?,"native compiler parsed different Dive link")
    GameData::MapMetadata::DATA.replace(original.merge(compiled))
    GameData::MapMetadata.save
    GameData::MapMetadata.load
    need(GameData::MapMetadata::DATA.keys.sort==(original.keys+[2002,2003]).sort &&
         original.all? { |id,m| Marshal.dump(GameData::MapMetadata.get(id))==Marshal.dump(m) },
         "existing map metadata changed")
    stage(profile,"native submerged transfer")
    $scene.dispose if $scene.respond_to?(:dispose)
    $data_system.start_map_id=2002
    $data_system.start_x,$data_system.start_y=xy
    Game.start_new
    need(position==[2002,*xy] && $game_player.terrain_tag.can_dive &&
         !($PokemonGlobal.diving || $PokemonGlobal.surfing),"not original deep water")
    $player.badges.replace(Array.new(16,true))
    pkmn=Pokemon.new(:WAILMER,40)
    pkmn.learn_move(:DIVE)
    $player.party.replace([pkmn])
    $player.money=124
    $PokemonGlobal.surfing=true
    pbUpdateVehicle
    $scene.createSpritesets
    Graphics.transition(0)
    dive_move(pkmn)
    need(position==[2003,*xy] && $PokemonGlobal.diving && !$PokemonGlobal.surfing,"native Dive did not load the correct bottom")
    need(Game.save("File A",safe:true) && File.file?(slot) && File.size(slot)>100,
         "submerged save failed")
    File.binwrite(File.join(profile,"terrain.txt"),
      [ENV.fetch("BLUE_MAPID_NONCE"),2000,2001,2000,2002,2003,*xy,1].join(","))
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueMapIDNativeNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueMapIDNativeNoModal)
  PluginManager.runPlugins
  BlueMapIDComposedQA.run
rescue Exception => e
  note=([e.class.to_s,e.message]+Array(e.backtrace).first(8)).join("\n")
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"stage.txt"),note)
  warn note
  exit! 1
end
exit
