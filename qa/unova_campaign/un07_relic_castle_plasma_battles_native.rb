module BlueUnovaUN07PlasmaBattleQA
  MAP=4046
  REGION_SOURCE="RELIC_CASTLE".freeze
  DATA=BlueUnovaUN07PlasmaBW1::RELIC
  ACTORS={
    b1_three:[[29,51],13],
    b2_pair:[[49,49],14],
    b2_garbo:[[54,47],15],
    b3_krok:[[61,28],16],
    b3_three:[[68,29],17],
    b4_watch_scrag:[[38,27],18],
    b4_trash_cat:[[46,23],19]
  }.freeze
end

module BlueUnovaRelicCastleNeutral
  MID=4046
  CUE="DRAGONSPIRAL_ALDER_SUGGESTED_RELIC_CASTLE".freeze
  def self.open?(x,y)
    return false if $DEBUG || !$game_map || $game_map.map_id!=MID || !$game_player ||
      [$game_player.x,$game_player.y]!=[x,y]
    state=BlueUnovaFennelCut.regional_state
    state && BlueRegions.local_achievements(state,"UNOVA").include?("FREEZE") &&
      state.fetch("field_events").fetch("UNOVA",[]).include?(CUE)
  end
end

module BlueUnovaRelicCastleNeutralQA
  QA=BlueMapIDComposedQA
  LINKS=[
    [[15,44],[24,53]],
    [[23,54],[14,44]],
    [[34,42],[45,54]],
    [[44,55],[33,42]],
    [[57,43],[57,34]],
    [[56,35],[56,43]],
    [[71,24],[36,30]],
    [[35,31],[70,24]],
    [[48,20],[20,13]],
    [[19,14],[47,20]],
    [[68,34],[6,30]],
    [[5,31],[67,34]],
  ].each_with_index.map { |(at,to),i|
    {"source"=>4046,"destination"=>4046,"event"=>i+1,"threshold"=>at,"arrival"=>to}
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
    QA.require!(QA.position==[4046,15,44],"unqualified entrance moved the player")
    QA.step(2)
  end
  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-relic-castle-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-relic-castle-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4046) && ![4040,4041,4045,4055].any? { |n| infos.key?(n) },
      "fixture mounted more than Victory Road")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4046,8,57]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","FREEZE"),"missing Freeze antecedent")
    flags=state.fetch("field_events")
    flags["UNOVA"]=[]
    closed
    flags["UNOVA"]=[BlueUnovaRelicCastleNeutral::CUE]
    state["current"]="SINNOH"
    closed
    state["current"]="UNOVA"
    e=BlueUnovaUN07PlasmaBattleQA
    e.setup_battles
    sections={0=>[:b1_three],2=>[:b2_pair,:b2_garbo],4=>[:b3_krok,:b3_three],6=>[:b4_watch_scrag,:b4_trash_cat]}
    first=e::ACTORS.keys.first
    visits=[0,2,4,10,11,6,8].map do |i|
      path=QA.cross(scene,LINKS.fetch(i))
      if i==0
        e.weak
        e.face(first)
        QA.require!($un07_plasma_results==[[first,2]] &&
          !flags["UNOVA"].include?(e.local_mark(first)),"Relic defeat incorrectly counted")
      end
      sections.fetch(i,[]).each { |name| e.win(name) }
      path
    end
    QA.path_to([30,4]).each { |move| QA.step(move) }
    QA.require!(QA.position==[4046,30,4] && flags["UNOVA"]==[BlueUnovaRelicCastleNeutral::CUE]+e::ACTORS.keys.map { |n| e.local_mark(n) } &&
      $un07_plasma_results==[[first,2]]+e::ACTORS.keys.map { |n| [n,1] },
      "Relic Castle route changed stone or story state")
    $PokemonGlobal.blue_regions=BlueRegions.new_state("UNOVA")
    [9,7,5,3,1].each { |i| visits<<QA.cross(scene,LINKS.fetch(i)) }
    QA.path_to([8,57]).each { |move| QA.step(move) }
    QA.require!(visits.size==12 && visits.all? { |proof| proof.fetch("steps")>0 } &&
      QA.position==[4046,8,57] && (Dir.children(saves)-["Auto 1.rxdata"]).empty?,"missing safe return in Relic Castle")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n7:1|12|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaRelicCastleNeutralQANoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaRelicCastleNeutralQANoModal)
  PluginManager.runPlugins
  BlueUnovaRelicCastleNeutralQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
