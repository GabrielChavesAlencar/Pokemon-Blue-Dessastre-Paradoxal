module BlueMapIDComposedQA
  def self.fire_starter_gift
    actor=$game_map.events.values.find { |e| e.name=="Presente inicial BW1 QA" }
    require!(actor && actor.trigger==0 && actor.character_name=="Object ball","native starter gift missing")
    path_to([8,6]).each { |direction| step(direction) }
    $game_player.turn_up
    require!($game_player.check_event_trigger_there([0]),"action button did not start starter gift")
    interpreter=start_interpreter(actor.id)
    deadline=System.uptime+3
    while interpreter.running?
      interpreter.update
      require!(!$game_temp.player_transferring && System.uptime<deadline,"starter gift did not finish safely")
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
    cfg=load_data("Data/blue-mapid-un02-native-config.dat")
    infos=load_data("Data/MapInfos.rxdata")
    require!(infos.is_a?(Hash) && infos.size==215 && infos.key?(4000) && !infos.key?(4047),"starter fixture index drift")
    edges=cfg.fetch("edges").to_h { |e| [e.values_at("source","destination"),e] }
    path=[[4000,4001],[4001,4000]]
    require!(edges.size==14 && path.all? { |p| edges.key?(p) },"bedroom stair topology drift")
    $data_system.start_map_id=4000
    $data_system.start_x=8
    $data_system.start_y=6
    Game.start_new
    require!(!$DEBUG && position==[4000,8,6],"scratch bedroom didn't start at the gift")
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    $player.party.clear
    canal={"partner"=>"TEPIG","reading"=>false,"reported"=>false}
    $PokemonGlobal.blue_unova_opening_qa=canal.dup
    $blue_starter_choices=[]
    $blue_starter_menu_calls=0
    def BlueUnovaStarterGift.pbMessage(prompt,choices,default)
      expected=BlueUnovaStarterGift::OPTIONS.map { |sp| GameData::Species.get(sp).name }+["Voltar"]
      raise "unexpected native starter menu" unless prompt==BlueUnovaStarterGift::LINE && choices==expected && default==4
      $blue_starter_menu_calls+=1
      $blue_starter_choices.shift
    end
    baseline=Marshal.dump([$PokemonGlobal,$player,$PokemonStorage])
    $blue_starter_choices=[3]
    File.binwrite(File.join(profile,"stage.txt"),"native starter cancel")
    fire_starter_gift
    require!($player.party.empty? && BlueUnovaBiancaScene.progress.nil? && $blue_starter_menu_calls==1,
             "cancel granted a starter")
    $player.party.replace(Array.new(6){Pokemon.new(:PATRAT,2)})
    storage=Marshal.dump($PokemonStorage)
    File.binwrite(File.join(profile,"stage.txt"),"native starter party full")
    fire_starter_gift
    require!($player.party.size==6 && Marshal.dump($PokemonStorage)==storage &&
             BlueUnovaBiancaScene.progress.nil? && $blue_starter_menu_calls==1,"full team received a gift")
    receipts=[]
    chosen=[]
    BlueUnovaStarterGift::OPTIONS.each_with_index do |species,index|
      $PokemonGlobal,$player,$PokemonStorage=Marshal.load(baseline)
      $blue_starter_choices=[index]
      old_menus=$blue_starter_menu_calls
      old_dex=$player.has_pokedex
      File.binwrite(File.join(profile,"stage.txt"),"native starter #{species}")
      fire_starter_gift
      require!($player.party.size==1 && $player.party.first.species==species &&
               $player.party.first.level==5 && $player.has_pokedex==old_dex,"wrong native starter")
      state={BlueUnovaStarterGift::SPECIES_KEY=>species.to_s,BlueUnovaStarterGift::DONE=>true}
      require!(BlueUnovaBiancaScene.progress==state,"chosen starter not recorded")
      receipts << cross(scene,edges.fetch(path[0]))
      receipts << cross(scene,edges.fetch(path[1]))
      $PokemonGlobal,$player=Marshal.load(Marshal.dump([$PokemonGlobal,$player]))
      fire_starter_gift
      require!($player.party.size==1 && $player.party.first.species==species &&
               BlueUnovaBiancaScene.progress==state && $blue_starter_menu_calls==old_menus+1 &&
               $PokemonGlobal.blue_unova_opening_qa==canal,"starter repeated or changed Canal")
      chosen << species.to_s
    end
    require!(Dir.empty?(saves),"starter test wrote a save")
    rows=receipts.map { |r| [r.fetch("from"),*r.fetch("to"),r.fetch("steps")].join(",") }
    File.binwrite(File.join(profile,"bianca-native.txt"),
      ([ENV.fetch("BLUE_MAPID_NONCE"),chosen.join(",")]+rows).join("\n"))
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
  details=e.cause ? [e.cause.class.to_s,e.cause.message]+Array(e.cause.backtrace).first(4) : []
  note=([e.class.to_s,e.message]+details+Array(e.backtrace).first(10)).join("\n")
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"stage.txt"),note)
  warn note
  exit! 1
end
exit
