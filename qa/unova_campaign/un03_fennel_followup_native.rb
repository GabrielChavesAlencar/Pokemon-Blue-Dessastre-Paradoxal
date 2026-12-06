module BlueDreamyardCutNativeQA
  FEN=BlueUnovaFennelCut
  QA=BlueMapIDComposedQA
  def self.walk(point)
    QA.path_to(point).each { |d| QA.step(d) }
  end
  def self.visit
    QA.start_door({"source"=>4066,"event"=>2,"threshold"=>FEN::FENNEL_POINT})
    int=QA.start_interpreter(2)
    until !int.running?
      int.update
      raise "Fennel marker requested transfer" if $game_temp.player_transferring
      Graphics.update if int.running?
    end
    raise "Fennel marker moved player" unless QA.position==[4066,*FEN::FENNEL_POINT]
  end
  def self.press_cut
    old_pos=QA.position
    e=$game_map.events.fetch(2)
    QA.require!(e.trigger==0 && old_pos==[4018,*FEN::WEST_TREE],"wrong Cut marker position")
    $game_player.check_event_trigger_here([0])
    QA.require!(e.starting,"native action did not start Cut event")
    int=QA.start_interpreter(2)
    until !int.running?
      int.update
      raise "Cut event requested transfer" if $game_temp.player_transferring
      Graphics.update if int.running?
    end
    QA.require!(QA.position==old_pos,"Cut marker moved the player")
  end
  def self.to_yard(scene)
    QA.cross(scene,{"source"=>4066,"event"=>1,"threshold"=>[35,10],"destination"=>4018,"arrival"=>[1,12]})
  end
  def self.to_city(scene)
    QA.cross(scene,{"source"=>4018,"event"=>1,"threshold"=>[0,12],"destination"=>4066,"arrival"=>[34,10]})
  end
  def self.prove(profile)
    raise "would replace region service" if defined?(BlueRegionData) || defined?(BlueRegions)
    mod=Module.new
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-fennel-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-fennel-regions.rb",Dir.pwd)
    saves=File.realpath(File.join(profile,"saves"))
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    QA.require!(Dir.empty?(saves),"scratch saves not empty")
    Game_Map.prepend(BlueUnovaDreamyardCut::ScratchMapHook)
    Game.initialize
    Game.set_up_system
    QA.require!(load_data("Data/MapInfos.rxdata").size==209,"wrong scratch index")
    $data_system.start_map_id=4066
    $data_system.start_x=12
    $data_system.start_y=26
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    $PokemonGlobal.blue_regions=BlueRegions.new_state("UNOVA")
    $blue_fennel_answers=[]
    $blue_gear_answers=[]
    gear=BlueUnovaFennelFollowup::QA_GEAR
    QA.require!(!GameData::Item.exists?(gear),"QA C-Gear id already in catalog")
    GameData::Item.register({id:gear,real_name:"C-Gear QA",real_name_plural:"C-Gear QA",
      pocket:GameData::Item.get(:TOWNMAP).pocket,price:0,field_use:0,battle_use:0,
      consumable:false,flags:["KeyItem"],real_description:"QA only; no network"})
    QA.require!(GameData::Item.get(gear).is_key_item? && $bag.quantity(gear)==0,"invalid temporary C-Gear")
    QA.require!($bag.quantity(:HM01)==0,"HM pre-seeded")
    visit
    QA.require!($blue_fennel_answers==[false] && $bag.quantity(:HM01)==0,"HM given without local Trio")
    # Native Trio battle is already proven separately. Seed only its awarded
    # result here to focus the native bag test on the Fennel event.
    QA.require!(BlueRegions.award($PokemonGlobal.blue_regions,"UNOVA","TRIO"),"scratch Trio award failed")
    walk([9,15]); visit
    QA.require!($blue_fennel_answers==[false,true] && $bag.quantity(:HM01)==1,"Fennel failed native HM01 grant")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump($PokemonGlobal.blue_regions))
    walk([9,15]); visit
    QA.require!($blue_fennel_answers==[false,true,false] && $bag.quantity(:HM01)==1,"repeat after reload")
    to_yard(scene)
    walk(FEN::WEST_TREE)
    QA.require!($game_player.direction==6,"approach is not facing the tree")
    cutter=Pokemon.new(:BULBASAUR,10)
    other=Pokemon.new(:MAGIKARP,10)
    $player.party.replace([other,cutter])
    $blue_cut_answers=[]
    press_cut
    QA.require!($blue_cut_answers==[false] && !$game_player.passable?(17,12,6),"incompatible Pokémon cut the tree")
    $player.party.replace([cutter,other])
    press_cut
    QA.require!($blue_cut_answers==[false,true] && $game_player.passable?(17,12,6),"real action did not open tree")
    press_cut
    QA.require!($blue_cut_answers==[false,true,false],"cut repeated")
    # Real walking in both directions; approach marker is the only event
    # in the middle path (target/start of these walks, not a transfer).
    first_yard=$game_map
    out=QA.path_to([26,12])
    QA.require!(out.length==9,"tree to Munna route changed")
    out.each { |direction| QA.step(direction) }
    back=QA.path_to(FEN::WEST_TREE)
    QA.require!(back.length==9,"Munna to tree route changed")
    back.each { |direction| QA.step(direction) }
    to_city(scene)
    visit
    QA.require!($blue_gear_answers.last==false && $bag.quantity(gear)==0,"Cut alone gave C-Gear")
    # This marker is a scratch precondition. The real Munna/Plasma scene
    # is a separate gate and is deliberately not present in this test.
    $PokemonGlobal.blue_regions.fetch("field_events").fetch("UNOVA")<<BlueUnovaFennelFollowup::RESCUED
    walk([9,15]); visit
    QA.require!($blue_gear_answers.last==true && $bag.quantity(gear)==1,"Fennel failed to deliver once")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump($PokemonGlobal.blue_regions))
    to_yard(scene)
    loaded=$game_map
    QA.require!(!loaded.equal?(first_yard),"re-entry reused a cached yard instead of proving setup hook")
    west=QA.path_to(FEN::WEST_TREE)
    QA.require!(west.length==16,"reloaded route no longer reaches the approach")
    west.each { |direction| QA.step(direction) }
    QA.require!($game_player.passable?(17,12,6) &&
      BlueUnovaDreamyardCut.table(loaded)[18,12,1]==0,"Cut was lost on map re-entry")
    QA.require!(west.length+out.length==25 && west.length+back.length==25,"wrong post-cut circuit length")
    to_city(scene)
    visit
    QA.require!($blue_gear_answers==[false,false,false,false,true,false] &&
      $bag.quantity(gear)==1 && $bag.quantity(:HM01)==1 && Dir.empty?(saves),"duplicate or lost scratch item")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\nreject:grant:reject,cut:reject:open:reject,4,reentry:2,25:25,gear:deny:give:deny:1")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaFennelNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaFennelNoModal)
  PluginManager.runPlugins
  BlueDreamyardCutNativeQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception => e
  warn e.full_message
  exit! 1
end
exit
