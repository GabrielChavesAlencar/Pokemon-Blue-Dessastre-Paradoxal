module BlueMapIDComposedQA
  def self.fire_plasma_speech
    actor=$game_map.events.values.find { |e| e.name=="Ghetsis BW1 QA" }
    cue=$game_map.events.values.find { |e| e.name=="Discurso Plasma BW1 QA" }
    require!(actor && actor.character_name=="NPC_FRLG_Mr_Fuji" && [actor.x,actor.y]==[18,15],
             "native Ghetsis actor missing")
    require!(cue && cue.trigger==1 && [cue.x,cue.y]==[18,16],"native plaza cue missing")
    start_door({"event"=>cue.id,"source"=>4005,"threshold"=>[18,16]})
    interpreter=start_interpreter(cue.id)
    snapshot=Marshal.dump([$player.party,$bag,$PokemonStorage,$stats])
    deadline=System.uptime+3
    while interpreter.running?
      interpreter.update
      require!(!$game_temp.player_transferring && System.uptime<deadline,"plaza speech did not finish safely")
      Graphics.update if interpreter.running?
    end
    require!(Marshal.dump([$player.party,$bag,$PokemonStorage,$stats])==snapshot,"plaza speech caused a battle or reward")
  end

  def self.run_bianca
    profile=File.realpath(ENV.fetch("BLUE_MAPID_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    require!(Dir.empty?(saves),"scratch save directory is not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    Game.initialize
    Game.set_up_system
    config=load_data("Data/blue-mapid-un02-native-config.dat")
    infos=load_data("Data/MapInfos.rxdata")
    require!(infos.is_a?(Hash) && infos.size==215 && infos[4078]&.parent_id==4002,"wrong private map index")
    edges=config.fetch("edges").to_h { |e| [e.values_at("source","destination"),e] }
    path=[[4005,4006],[4006,4005]]
    require!(edges.size==14 && path.all? { |edge| edges.key?(edge) },"wrong Accumula door topology")
    $data_system.start_map_id=4005
    $data_system.start_x=24
    $data_system.start_y=9
    Game.start_new
    require!(position==[4005,24,9] && !$DEBUG,"wrong focused Accumula start")
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    $bag=PokemonBag.new
    require!($bag.add(:POKEBALL,2),"could not seed reference bag item")
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,{})
    canal={"partner"=>"SNIVY","reading"=>true,"reported"=>false}
    $PokemonGlobal.blue_unova_opening_qa=canal.dup
    $blue_plasma_native_lines=[]
    def BlueUnovaPlasmaSpeech.pbMessage(line)
      $blue_plasma_native_lines << line
    end
    receipts=[]
    (1..3).each do |visit|
      File.binwrite(File.join(profile,"stage.txt"),"focused plaza visit #{visit}")
      receipts << cross(scene,edges.fetch(path[0]))
      require!($game_map.events.values.any? { |event| event.name=="deliver_report" &&
               [event.x,event.y]==[10,4] },"Canal report post disappeared")
      receipts << cross(scene,edges.fetch(path[1]))
      if visit==2
        # Inject the previously verified Center introduction only in this focused test.
        BlueUnovaBiancaScene.progress[BlueUnovaPlasmaSpeech::PREVIOUS]=true
      elsif visit==3
        $PokemonGlobal,$bag=Marshal.load(Marshal.dump([$PokemonGlobal,$bag]))
      end
      fire_plasma_speech
      state=BlueUnovaBiancaScene.progress
      if visit==1
        require!($blue_plasma_native_lines.empty? && state.empty?,"speech happened before Center")
      else
        require!($blue_plasma_native_lines==BlueUnovaPlasmaSpeech::LINES &&
                 state=={BlueUnovaPlasmaSpeech::PREVIOUS=>true,BlueUnovaPlasmaSpeech::DONE=>true},
                 "speech absent, repeated or unlocked N early")
      end
      require!($PokemonGlobal.blue_unova_opening_qa==canal && $bag.quantity(:POKEBALL)==2,"speech changed Canal or inventory")
    end
    require!(position==[4005,18,16] && Dir.empty?(saves),"wrong final plaza position or save written")
    rows=receipts.map { |r| [r.fetch("from"),*r.fetch("to"),r.fetch("steps")].join(",") }
    File.binwrite(File.join(profile,"bianca-native.txt"),([ENV.fetch("BLUE_MAPID_NONCE")]+rows).join("\n"))
  ensure
    scene.dispose if scene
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
  BlueMapIDComposedQA.run_bianca
rescue Exception => e
  note=([e.class.to_s,e.message]+Array(e.backtrace).first(10)).join("\n")
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"stage.txt"),note)
  warn note
  exit! 1
end
exit
