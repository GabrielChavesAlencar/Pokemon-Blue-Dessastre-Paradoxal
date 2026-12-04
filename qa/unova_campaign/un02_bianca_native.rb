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
  def self.fire_juniper
    actor=$game_map.events.values.find { |e| e.name=="Juniper BW1 QA" }
    require!(actor && actor.trigger==0 && actor.character_name=="NPC_DPP_Professor_Oak","native Juniper actor missing")
    path_to([11,6]).each { |direction| step(direction) }
    $game_player.turn_up
    require!($game_player.check_event_trigger_there([0]),"action button did not start Juniper")
    interpreter=start_interpreter(actor.id)
    deadline=System.uptime+3
    while interpreter.running?
      interpreter.update
      require!(!$game_temp.player_transferring && System.uptime<deadline,"Juniper interaction did not finish safely")
      Graphics.update if interpreter.running?
    end
  end

  def self.fire_mom
    actor=$game_map.events.values.find { |e| e.name=="Mae BW1 Town Map QA" }
    require!(actor && actor.trigger==0 && actor.character_name=="NPC_FRLG_Daisy_Oak","native mother actor missing")
    path_to([24,11]).each { |direction| step(direction) }
    $game_player.turn_up
    require!($game_player.check_event_trigger_there([0]),"action button did not start mother")
    interpreter=start_interpreter(actor.id)
    deadline=System.uptime+3
    while interpreter.running?
      interpreter.update
      require!(!$game_temp.player_transferring && System.uptime<deadline,"Town Map interaction did not finish safely")
      Graphics.update if interpreter.running?
    end
  end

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
    deadline=System.uptime+3
    while interpreter.running?
      interpreter.update
      require!(!$game_temp.player_transferring && System.uptime<deadline,"tutorial reward did not finish safely")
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
    journey=[[4002,4001],[4001,4002],[4002,4003],[4003,4002],[4002,4078],[4078,4002]]
    journey += [[4002,4078],[4078,4002],[4002,4078],[4078,4002]]
    journey += [[4002,4003],[4003,4002],[4002,4003],[4003,4002]]
    journey.unshift([4002,4004],[4004,4002])
    journey += [[4002,4004],[4004,4002],[4002,4004],[4004,4002],[4002,4004],[4004,4002]]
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
    lab_visits=0
    mom_visits=0
    route_visits=0
    $blue_group_native_lines=[]
    $blue_capture_native_lines=[]
    def BlueUnovaCaptureTutorial.pbMessage(line)
      $blue_capture_native_lines << line
    end
    canal={"partner"=>"SNIVY","reading"=>false,"reported"=>false}
    # Scratch setup for the intact historical gate; never counts as a BW1 starter.
    $PokemonGlobal.blue_unova_opening_qa=canal.dup
    def BlueUnovaRouteGroup.pbMessage(line)
      $blue_group_native_lines << line
    end
    $blue_mom_native_lines=[]
    $bag=PokemonBag.new
    require!($bag.add(:POKEBALL,5),"could not seed preexisting test Poké Balls")
    $blue_bianca_native_lines=[]
    $blue_juniper_native_lines=[]
    require!($player.respond_to?(:has_pokedex) && $player.respond_to?(:has_pokedex=),"Decades Pokédex accessor not present")
    $player.has_pokedex=false
    def BlueUnovaTownMap.pbMessage(line)
      $blue_mom_native_lines << line
    end
    def BlueUnovaJuniperLab.pbMessage(line)
      $blue_juniper_native_lines << line
    end
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,{})
    def BlueUnovaBiancaScene.pbMessage(line)
      # Observe calls without opening a modal waiting for player input.
      $blue_bianca_native_lines << line
    end
    journey.each do |from,to|
      File.binwrite(File.join(profile,"stage.txt"),"walking #{from}->#{to}")
      receipts << cross(scene,edges.fetch([from,to]))
      if to==4004
        route_visits+=1
        if route_visits>=3
          $PokemonGlobal,$bag=Marshal.load(Marshal.dump([$PokemonGlobal,$bag]))
        end
        fire_route_group
        if route_visits==1
          require!($blue_group_native_lines.empty? &&
                   !BlueUnovaBiancaScene.progress.key?(BlueUnovaRouteGroup::DONE),
                   "Canal credential incorrectly started the BW1 group")
        else
          require!($blue_group_native_lines==BlueUnovaRouteGroup::LINES &&
                   BlueUnovaBiancaScene.progress[BlueUnovaRouteGroup::DONE]==true,
                   "Route 1 group absent, reordered or repeated")
        end
        if route_visits==3
          # Inject only the demo attestation to isolate the reward. No battle is run here.
          BlueUnovaBiancaScene.progress[BlueUnovaCaptureTutorial::PROOF]=true
        end
        fire_capture_reward
        if route_visits<=2
          require!($bag.quantity(:POKEBALL)==5 && $blue_capture_native_lines.empty? &&
                   !BlueUnovaBiancaScene.progress.key?(BlueUnovaCaptureTutorial::DONE),
                   "capture reward given before a demonstration")
        else
          require!($bag.quantity(:POKEBALL)==10 && $blue_capture_native_lines==[BlueUnovaCaptureTutorial::MESSAGE] &&
                   BlueUnovaBiancaScene.progress[BlueUnovaCaptureTutorial::DONE]==true,
                   "capture reward did not add exactly five once")
        end
        require!($PokemonGlobal.blue_unova_opening_qa==canal,"BW1 tutorial changed Canal state")
      end
      if to==4003
        lab_visits+=1
        if lab_visits==3
          $PokemonGlobal,$player=Marshal.load(Marshal.dump([$PokemonGlobal,$player]))
        end
        fire_juniper
        if lab_visits==1
          require!(!$player.has_pokedex && $blue_juniper_native_lines.empty? &&
                   !BlueUnovaBiancaScene.progress.key?(BlueUnovaJuniperLab::DONE),"Juniper granted before Bianca")
        else
          require!($player.has_pokedex==true && $blue_juniper_native_lines==[BlueUnovaJuniperLab::MESSAGE] &&
                   BlueUnovaBiancaScene.progress[BlueUnovaJuniperLab::DONE]==true,
                   "Juniper grant absent or repeated")
        end
      end
      if from==4003 && to==4002
        mom_visits+=1
        if mom_visits==3
          $PokemonGlobal,$bag=Marshal.load(Marshal.dump([$PokemonGlobal,$bag]))
        end
        fire_mom
        if mom_visits==1
          require!(!$bag.has?(:TOWNMAP) && $blue_mom_native_lines.empty? &&
                   !BlueUnovaBiancaScene.progress.key?(BlueUnovaTownMap::DONE),"Town Map given before the Pokédex")
        else
          require!($bag.quantity(:TOWNMAP)==1 && $blue_mom_native_lines==[BlueUnovaTownMap::MESSAGE] &&
                   BlueUnovaBiancaScene.progress[BlueUnovaTownMap::DONE]==true,"Town Map not given exactly once")
        end
      end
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
    require!(position==[4002,28,16],"wrong final landing: #{position.inspect}")
    counts=[walk_scene,visits,lab_visits,mom_visits,route_visits]
    require!(walk_scene>0 && counts.drop(1)==[3,3,3,4],"native stage counters disagreed: #{counts.inspect}")
    require!(Dir.empty?(saves),"scratch profile wrote #{Dir.children(saves).size} save entries")
    rows=receipts.map { |r| [r.fetch("from"),*r.fetch("to"),r.fetch("steps")].join(",") }
    File.binwrite(File.join(profile,"bianca-native.txt"),
      ([ENV.fetch("BLUE_MAPID_NONCE"),walk_scene.to_s,lab_visits.to_s,mom_visits.to_s,route_visits.to_s]+rows).join("\n"))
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
