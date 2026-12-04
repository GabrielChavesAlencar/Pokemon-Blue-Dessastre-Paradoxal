module BlueMapIDComposedQA
  def self.fire_route_group
    e=$game_map.events.values.find { |event| event.name=="Encontro do grupo BW1 QA" }
    require!(e && e.trigger==1 && [e.x,e.y]==[5,18],"native Route 1 group cue missing")
    require!($game_map.events.values.any? { |actor| actor.character_name=="NPC_B1W1_Bianca" } &&
             $game_map.events.values.any? { |actor| actor.character_name=="NPC_B1W1_Cheren" },
             "native Route 1 rivals missing")
    start_door({"event"=>e.id,"source"=>4004,"threshold"=>[5,18]})
    interpreter=start_interpreter(e.id)
    deadline=System.uptime+3
    while interpreter.running?
      interpreter.update
      require!(!$game_temp.player_transferring && System.uptime<deadline,"group interaction did not finish safely")
      Graphics.update if interpreter.running?
    end
  end

  def self.fire_capture_reward
    actor=$game_map.events.values.find { |e| e.name=="Juniper Captura BW1 QA" }
    require!(actor && actor.trigger==0 && actor.character_name=="NPC_DPP_Professor_Oak","native tutorial Juniper missing")
    path_to([10,16]).each { |direction| step(direction) }
    $game_player.turn_up
    require!($game_player.check_event_trigger_there([0]),"action button did not start tutorial reward")
    interpreter=start_interpreter(actor.id)
    deadline=System.uptime+60 # Native battle intro, send-out, throw and success animations.
    while interpreter.running?
      interpreter.update
      require!(!$game_temp.player_transferring,"capture demonstration unexpectedly requested a map transfer")
      require!(System.uptime<deadline,"native demonstration exceeded its animation time")
      Graphics.update if interpreter.running?
    end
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
    route=[[4002,4004],[4004,4002]]
    require!(edges.size==14 && route.all? { |edge| edges.key?(edge) },"wrong opening topology")
    # Start immediately by the existing Route 1 portal to exercise only this gate.
    $data_system.start_map_id=4002
    $data_system.start_x=28
    $data_system.start_y=16
    Game.start_new
    require!(position==[4002,28,16] && !$DEBUG,"wrong focused Unova start")
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    $bag=PokemonBag.new
    require!($bag.add(:POKEBALL,5),"could not seed five preexisting balls")
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,{})
    canal={"partner"=>"SNIVY","reading"=>false,"reported"=>false}
    $PokemonGlobal.blue_unova_opening_qa=canal.dup
    $blue_group_native_lines=[]
    $blue_capture_native_lines=[]
    $blue_capture_demo_runs=0
    # Remove only modal input waits in this QA driver; keep real ball and success animations.
    BlueUnovaCaptureDemo::Scene.prepend(Module.new do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
    end)
    BlueUnovaCaptureDemo.singleton_class.prepend(Module.new do
      def run
        before=[$player,$PokemonStorage,$bag,$stats,$PokemonGlobal]
        ids=before.map(&:object_id)
        bytes=Marshal.dump(before)
        result=super
        after=[$player,$PokemonStorage,$bag,$stats,$PokemonGlobal]
        raise "demonstration leaked into player's state" unless ids==after.map(&:object_id) && bytes==Marshal.dump(after)
        $blue_capture_demo_runs+=1 if result==true
        result
      end
    end)
    def BlueUnovaRouteGroup.pbMessage(line)
      $blue_group_native_lines << line
    end
    def BlueUnovaCaptureTutorial.pbMessage(line)
      $blue_capture_native_lines << line
    end
    receipts=[]
    (1..4).each do |visit|
      File.binwrite(File.join(profile,"stage.txt"),"focused capture visit #{visit}")
      if visit==2
        # Focused fixture, not a rerun of the already verified Town Map event.
        BlueUnovaBiancaScene.progress[BlueUnovaTownMap::DONE]=true
        require!($bag.add(:TOWNMAP,1),"could not seed Town Map prerequisite")
      elsif visit>=3
        $PokemonGlobal,$bag=Marshal.load(Marshal.dump([$PokemonGlobal,$bag]))
      end
      receipts << cross(scene,edges.fetch(route[0]))
      fire_route_group
      if visit==1
        require!($blue_group_native_lines.empty? &&
                 !BlueUnovaBiancaScene.progress.key?(BlueUnovaRouteGroup::DONE),"group before Town Map")
      else
        require!($blue_group_native_lines==BlueUnovaRouteGroup::LINES &&
                 BlueUnovaBiancaScene.progress[BlueUnovaRouteGroup::DONE]==true,"group absent or repeated")
      end
      fire_capture_reward
      if visit==1
        require!($blue_capture_demo_runs==0 && $bag.quantity(:POKEBALL)==5 && $blue_capture_native_lines.empty? &&
                 !BlueUnovaBiancaScene.progress.key?(BlueUnovaCaptureTutorial::DONE),"capture before group")
      else
        require!($blue_capture_demo_runs==1 && $bag.quantity(:POKEBALL)==10 &&
                 $blue_capture_native_lines==[BlueUnovaCaptureTutorial::MESSAGE] &&
                 BlueUnovaBiancaScene.progress[BlueUnovaCaptureTutorial::PROOF]==true &&
                 BlueUnovaBiancaScene.progress[BlueUnovaCaptureTutorial::DONE]==true,"native demonstration or reward absent or repeated")
      end
      require!($PokemonGlobal.blue_unova_opening_qa==canal,"tutorial changed Canal state")
      receipts << cross(scene,edges.fetch(route[1]))
    end
    require!(position==[4002,28,16],"wrong focused final landing")
    require!(Dir.empty?(saves),"focused scratch profile wrote #{Dir.children(saves).size} save entries")
    require!($blue_capture_demo_runs==1,"native throw not proven")
    rows=receipts.map { |r| [r.fetch("from"),*r.fetch("to"),r.fetch("steps")].join(",") }
    File.binwrite(File.join(profile,"bianca-native.txt"),([ENV.fetch("BLUE_MAPID_NONCE"),$blue_capture_demo_runs.to_s]+rows).join("\n"))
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
