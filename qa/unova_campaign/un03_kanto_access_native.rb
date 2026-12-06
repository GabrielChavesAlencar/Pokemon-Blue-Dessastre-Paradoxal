module BlueUnovaKantoAccessQA
  def self.prove(profile)
    helper=BlueMapIDComposedQA
    saves=File.realpath(File.join(profile,"saves"))
    helper.require!(Dir.empty?(saves),"scratch save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    helper.require!(infos.size==210 && [4066,4067,4018].all? { |id| infos.key?(id) } &&
                    ![4040,4047,4002,4078].any? { |id| infos.key?(id) },"scratch map index mismatch")
    all=load_data("Data/blue-unova-un03-access.dat")
    layout=all.to_h { |door| [door.values_at("source","destination"),door] }
    journey=[4066,4067,4066,4018,4066]
    helper.require!(layout.size==4,"wrong scratch access graph")
    $data_system.start_map_id=4066
    $data_system.start_x=12
    $data_system.start_y=26
    Game.start_new
    helper.require!(helper.position==[4066,12,26] && !$DEBUG,"wrong scratch spawn")
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    lengths=journey.each_cons(2).map do |src,dst|
      door=layout.fetch([src,dst])
      row=helper.cross(scene,door)
      helper.require!(helper.position==[dst,*door.fetch("arrival")] &&
                       $game_player.direction==door.fetch("facing") &&
                       !$game_map.events.values.any?(&:starting),"incorrect arrival or portal loop")
      row.fetch("steps")
    end
    helper.require!(helper.position==[4066,34,10] && Dir.empty?(saves),"scratch return or saves changed")
    File.binwrite(File.join(profile,"proof.txt"),[ENV.fetch("BLUE_MAPID_NONCE"),lengths.join(",")].join("\n"))
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaKantoAccessNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaKantoAccessNoModal)
  PluginManager.runPlugins
  BlueUnovaKantoAccessQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  warn e.full_message
  exit! 1
end
exit
