module BlueUnovaNeutralSageLandingsQA
  Q=BlueMapIDComposedQA
  CASES={
    "RELIC"=>[4046,[19,30],[[19,10],[31,13],[19,30]],nil],
    "R14_W"=>[4059,[7,26],[[15,22],[7,26]],[38,10]],
    "R14_E"=>[4059,[32,22],[[38,10],[32,22]],nil],
    "R18_W"=>[4063,[7,26],[[15,22],[7,26]],[38,13]],
    "R18_E"=>[4063,[32,22],[[38,13],[32,22]],nil]
  }.freeze

  def self.prove(profile)
    save=File.realpath(File.join(profile,"saves"))
    Q.require!(Dir.empty?(save),"neutral pilot did not start with an empty save directory")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,save.freeze)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    Q.require!(infos.size==210 && [4046,4059,4063].all? { |n| infos.key?(n) } && !infos.key?(4002),
      "wrong neutral Sage fixture index; do not mount or change Nuvema")
    mode=ENV.fetch("BLUE_UNOVA_SAGE_LAYOUT_MODE")
    mid,start,points,outer=CASES.fetch(mode)
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[mid,*start]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    Q.require!(Q.position==[mid,*start] && $game_map.events.empty?,"unexpected neutral spawn or a mounted sage")
    blocked=false
    if outer
      begin
        Q.path_to(outer)
      rescue RuntimeError=>e
        raise unless e.message.start_with?("Sem caminho no motor")
        blocked=true
      end
      Q.require!(blocked,"dry route crosses the channel without an HM")
    end
    steps=0
    points.each do |point|
      way=Q.path_to(point)
      Q.require!(!way.empty?,"neutral target path is empty")
      way.each { |direction| Q.step(direction) }
      steps+=way.length
      Q.require!(Q.position==[mid,*point],"walk did not reach target")
    end
    Q.require!($game_map.events.empty? && Dir.empty?(save),"neutral walk changed quest or save data")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n#{mode}|#{steps}|#{blocked ? 1 : 0}")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaNeutralSageLandingsQANoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaNeutralSageLandingsQANoModal)
  PluginManager.runPlugins
  BlueUnovaNeutralSageLandingsQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
