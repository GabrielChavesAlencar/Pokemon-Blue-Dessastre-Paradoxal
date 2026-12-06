module BlueFennelNativeQA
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
    QA.cross(scene,{"source"=>4066,"event"=>1,"threshold"=>[35,10],"destination"=>4018,"arrival"=>[1,12]})
    walk(FEN::WEST_TREE)
    QA.require!($game_player.direction==6,"approach is not facing the tree")
    cutter=Pokemon.new(:BULBASAUR,10)
    other=Pokemon.new(:MAGIKARP,10)
    $player.party.replace([cutter,other])
    QA.require!(FEN.tree_allowed?(cutter) && !FEN.tree_allowed?(other) &&
                  !$game_player.passable?(17,12,6),"permission or blocked tree mismatch")
    QA.require!($bag.remove(:HM01,1) && !FEN.tree_allowed?(cutter) &&
                  $bag.add(:HM01,1) && FEN.tree_allowed?(cutter),"physical HM requirement not enforced")
    QA.cross(scene,{"source"=>4018,"event"=>1,"threshold"=>[0,12],"destination"=>4066,"arrival"=>[34,10]})
    QA.require!($bag.quantity(:HM01)==1 && Dir.empty?(saves),"native gift/save isolation changed")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\nreject:grant:reject,1,authorized,2")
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
  BlueFennelNativeQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception => e
  warn e.full_message
  exit! 1
end
exit
