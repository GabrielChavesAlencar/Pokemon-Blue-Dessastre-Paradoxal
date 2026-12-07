module BlueUnovaVictoryRoadNeutral
  MID=4074
  BADGES=%w[TRIO BASIC INSECT BOLT QUAKE JET FREEZE LEGEND].freeze
  def self.open?(x,y)
    return false if $DEBUG || !$game_map || $game_map.map_id!=MID || !$game_player ||
      [$game_player.x,$game_player.y]!=[x,y]
    state=BlueUnovaFennelCut.regional_state
    state && (BADGES-BlueRegions.local_achievements(state,"UNOVA")).empty?
  end
end

module BlueUnovaVictoryRoadNeutralQA
  QA=BlueMapIDComposedQA
  LINKS=[
    [[16,32],[25,34]],[[24,35],[15,32]],[[35,24],[46,25]],
    [[45,26],[34,24]],[[57,13],[47,7]],[[46,8],[56,13]]
  ].each_with_index.map { |(at,to),i|
    {"source"=>4074,"destination"=>4074,"event"=>i+1,"threshold"=>at,"arrival"=>to}
  }.freeze
  def self.closed
    QA.start_door(LINKS[0])
    it=QA.start_interpreter(1)
    max=System.uptime+4
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<max,"Victory Road accepted an unearned badge path")
      Graphics.update if it.running?
    end
    QA.require!(QA.position==[4074,16,32],"unqualified entrance moved the player")
    QA.step(4)
  end
  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-victory-road-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-victory-road-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4074) && ![4040,4041,4045,4055].any? { |n| infos.key?(n) },
      "fixture mounted more than Victory Road")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4074,8,44]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    badges=BlueUnovaVictoryRoadNeutral::BADGES
    badges.first(7).each { |badge| QA.require!(BlueRegions.award(state,"UNOVA",badge),"missing antecendent badge") }
    closed
    QA.require!(BlueRegions.award(state,"UNOVA","LEGEND"),"couldn't prepare final badge")
    state["current"]="SINNOH"
    closed
    state["current"]="UNOVA"
    traversals=[0,2,4].map { |i| QA.cross(scene,LINKS.fetch(i)) }
    QA.path_to([55,1]).each { |move| QA.step(move) }
    QA.require!(QA.position==[4074,55,1] && [2,4,6,8].none? { |m| $game_map.passableStrict?(55,0,m) },
      "an actual League doorway opened prematurely")
    $PokemonGlobal.blue_regions=BlueRegions.new_state("UNOVA")
    [5,3,1].each { |i| traversals<<QA.cross(scene,LINKS.fetch(i)) }
    QA.path_to([8,44]).each { |move| QA.step(move) }
    QA.require!(traversals.size==6 && traversals.all? { |proof| proof.fetch("steps")>0 } &&
      QA.position==[4074,8,44] && Dir.empty?(saves),"missing safe return in Victory Road")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n3:3:2|6|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaVictoryRoadNeutralQANoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaVictoryRoadNeutralQANoModal)
  PluginManager.runPlugins
  BlueUnovaVictoryRoadNeutralQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
