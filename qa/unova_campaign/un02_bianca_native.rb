# Appended to the pinned historic UR02 path/door helpers in the scratch Game.exe.
module BlueMapIDComposedQA
  def self.fire_story_cue
    e=$game_map.events.values.find { |event| event.name=="Cena BW1" }
    require!(e && e.trigger==1 && [e.x,e.y]==[7,5],"native Bianca cue missing")
    steps=start_door({"event"=>e.id,"source"=>4078,"threshold"=>[7,5]})
    runner=start_interpreter(e.id)
    deadline=System.uptime+3
    while runner.running?
      runner.update
      Graphics.update
      require!(System.uptime<deadline,"scene interpreter did not finish")
    end
    steps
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
    journey=[[4002,4001],[4001,4002],[4002,4003],[4003,4002],[4002,4078],[4078,4002]]
    journey += [[4002,4078],[4078,4002],[4002,4078],[4078,4002]]
    require!(edges.size==14 && journey.all? { |pair| edges.key?(pair) },"missing existing or new doors")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=config.fetch("spawn")
    Game.start_new
    require!(position==config.fetch("spawn") && !$DEBUG,"scratch Unova start changed")
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    receipts=[]
    walk_scene=0
    visits=0
    $blue_bianca_native_lines=[]
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,{})
    def BlueUnovaBiancaScene.pbMessage(line)
      # Observe calls without opening a modal waiting for player input.
      $blue_bianca_native_lines << line
    end
    journey.each do |from,to|
      File.binwrite(File.join(profile,"stage.txt"),"walking #{from}->#{to}")
      receipts << cross(scene,edges.fetch([from,to]))
      next unless to==4078
      require!(position==[4078,7,9] && $game_map.width==15 && $game_map.height==11,"Bianca interior geometry not loaded")
      require!($game_map.events.values.any? { |e| e.name=="Bianca BW1" && e.character_name=="NPC_B1W1_Bianca" } &&
               $game_map.events.values.any? { |e| e.name=="Pai de Bianca" && e.character_name=="NPC_FRLG_Gentleman" },
               "native actor art identities not loaded")
      visits+=1
      if visits==2
        BlueUnovaBiancaScene.progress[BlueUnovaBiancaScene::PREVIOUS]=true
      elsif visits==3
        $PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
      end
      walk_scene+=fire_story_cue
      require!(position==[4078,7,5],"could not walk to scene tile")
      if visits==1
        require!($blue_bianca_native_lines.empty? && !BlueUnovaBiancaScene.completed?,"premature Bianca scene")
      else
        require!($blue_bianca_native_lines==BlueUnovaBiancaScene::LINES && BlueUnovaBiancaScene.completed?,
                 "Bianca scene absent, reordered or repeated")
      end
    end
    require!(position==[4002,4,17] && walk_scene>0 && visits==3 && Dir.empty?(saves),"wrong final landing or save unexpectedly written")
    rows=receipts.map { |r| [r.fetch("from"),*r.fetch("to"),r.fetch("steps")].join(",") }
    File.binwrite(File.join(profile,"bianca-native.txt"),
      ([ENV.fetch("BLUE_MAPID_NONCE"),walk_scene.to_s]+rows).join("\n"))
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
