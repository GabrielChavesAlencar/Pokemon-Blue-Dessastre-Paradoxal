module BlueMapIDComposedQA
  def self.fire_center_intro
    actor=$game_map.events.values.find { |e| e.name=="Juniper Centro BW1 QA" }
    require!(actor && actor.trigger==0 && actor.character_name=="NPC_DPP_Professor_Oak","Juniper Center actor missing")
    path_to([8,8]).each { |direction| step(direction) }
    $game_player.turn_up
    require!($game_player.check_event_trigger_there([0]),"action button did not start Center intro")
    interpreter=start_interpreter(actor.id)
    snapshot=Marshal.dump([$player.party,$bag,$PokemonStorage,$stats])
    deadline=System.uptime+3
    while interpreter.running?
      interpreter.update
      require!(!$game_temp.player_transferring && System.uptime<deadline,"Center intro did not finish safely")
      Graphics.update if interpreter.running?
    end
    require!(Marshal.dump([$player.party,$bag,$PokemonStorage,$stats])==snapshot,"Center introduced a reward, heal or other side effect")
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
    route=[[4005,4006],[4006,4005]]
    require!(edges.size==14 && route.all? { |edge| edges.key?(edge) },"wrong Center door topology")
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
    injured=Pokemon.new(:LILLIPUP,5)
    injured.hp=1
    $player.party.replace([injured])
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,{})
    canal={"partner"=>"SNIVY","reading"=>true,"reported"=>false}
    $PokemonGlobal.blue_unova_opening_qa=canal.dup
    $blue_center_native_lines=[]
    def BlueUnovaAccumulaCenter.pbMessage(line)
      $blue_center_native_lines << line
    end
    receipts=[]
    (1..3).each do |visit|
      File.binwrite(File.join(profile,"stage.txt"),"focused Center visit #{visit}")
      if visit==2
        # Inject only the already-proven upstream assertions in this focused fixture.
        BlueUnovaBiancaScene.progress[BlueUnovaAccumulaCenter::DEMO]=true
        BlueUnovaBiancaScene.progress[BlueUnovaAccumulaCenter::TUTORIAL]=true
      elsif visit==3
        $PokemonGlobal,$bag=Marshal.load(Marshal.dump([$PokemonGlobal,$bag]))
      end
      receipts << cross(scene,edges.fetch(route[0]))
      require!(position==[4006,9,11],"wrong Center landing")
      require!($game_map.events.values.any? { |event| event.name=="deliver_report" &&
               [event.x,event.y]==[10,4] },"Canal report post disappeared")
      fire_center_intro
      if visit==1
        require!($blue_center_native_lines.empty? &&
                 !BlueUnovaBiancaScene.progress.key?(BlueUnovaAccumulaCenter::DONE),"Center intro before tutorial")
      else
        require!($blue_center_native_lines==BlueUnovaAccumulaCenter::LINES &&
                 BlueUnovaBiancaScene.progress[BlueUnovaAccumulaCenter::DONE]==true,"Center intro absent or repeated")
      end
      require!($PokemonGlobal.blue_unova_opening_qa==canal && injured.hp==1 && $bag.quantity(:POKEBALL)==2,
               "intro changed Canal, HP or inventory")
      receipts << cross(scene,edges.fetch(route[1]))
    end
    require!(position==[4005,24,9] && Dir.empty?(saves),"wrong focused final landing or save written")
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
