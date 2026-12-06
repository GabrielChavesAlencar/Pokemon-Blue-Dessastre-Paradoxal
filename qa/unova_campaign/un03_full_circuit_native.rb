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
  GYM=BlueUnovaKantoGymEpisode
  def self.gym_action(id,point)
    walk(point)
    e=$game_map.events.fetch(id)
    QA.require!(e.trigger==0 && QA.position==[4067,*point],"wrong gym action")
    $game_player.check_event_trigger_here([0])
    QA.require!(e.starting,"gym action did not start")
    int=QA.start_interpreter(id)
    deadline=System.uptime+65
    while int.running?
      int.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"gym action failed")
      Graphics.update if int.running?
    end
  end
  def self.bw1_action(id,point,map_id)
    walk(point)
    $game_player.turn_up
    QA.require!(QA.position==[map_id,*point],"wrong rival actor point")
    $game_player.check_event_trigger_here([0])
    QA.require!($game_map.events.fetch(id).starting,"rival action ignored")
    int=QA.start_interpreter(id)
    deadline=System.uptime+65
    while int.running?
      int.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"rival action failed")
      Graphics.update if int.running?
    end
  end
  def self.open_route(scene, profile)
    File.binwrite(File.join(profile,"stage.txt"),"BW1 N and Bianca real victories")
    trial_party(true)
    bw1_action(2,[20,15],4005)
    record=BlueUnovaBiancaScene.progress
    QA.require!(record[BlueUnovaFirstN::DONE]==true &&
      $blue_rivals==[["N",1]],"N failed to unlock Route 2")
    QA.cross(scene,{"source"=>4005,"event"=>1,"threshold"=>[15,0],"destination"=>4047,"arrival"=>[18,32]})
    trial_party(true)
    bw1_action(2,[13,2],4047)
    QA.require!(record[BlueUnovaRoute2Bianca::DONE]==true &&
      $blue_rivals==[["N",1],["Bianca",1]],"Bianca failed to unlock Striaton")
    QA.cross(scene,{"source"=>4047,"event"=>1,"threshold"=>[12,0],"destination"=>4066,"arrival"=>[12,26]})
  end
  def self.do_gym(scene)
    c=$PokemonGlobal.blue_regions
    crystals=BlueRegions.crystal_total(c,0)
    QA.cross(scene,{"source"=>4066,"event"=>3,"threshold"=>[22,7],"destination"=>4067,"arrival"=>[11,28]})
    tiles=GYM.table($game_map)
    QA.require!(GYM::GATES.all? { |at| tiles[*at]==GYM::CURTAIN },"gym gates were not initially closed")
    gym_action(2,[6,22]); gym_action(3,[11,22])
    QA.require!(tiles[11,18,1]==0 && tiles[11,9,1]==GYM::CURTAIN,"opened the wrong first gate")
    gym_action(5,[6,13]); gym_action(7,[16,13])
    QA.require!($blue_plates==[false,true,false,true] && tiles[11,9,1]==0,"wrong plate order")
    trial_party(false); gym_action(8,GYM::LEADER_POINT)
    QA.require!($blue_gym_battles==[2] && !BlueRegions.local_achievements(c,"UNOVA").include?("TRIO") &&
      BlueRegions.crystal_total(c,0)==crystals,"gym loss rewarded Trio")
    trial_party(true); gym_action(8,GYM::LEADER_POINT); gym_action(8,GYM::LEADER_POINT)
    QA.require!($blue_gym_battles==[2,1] && $blue_gym_answers==[false,true,false] &&
      BlueRegions.local_achievements(c,"UNOVA").count("TRIO")==1 &&
      BlueRegions.crystal_total(c,0)==crystals+1,"Trio/esmeralda did not award exactly once")
    QA.cross(scene,{"source"=>4067,"event"=>1,"threshold"=>[11,29],"destination"=>4066,"arrival"=>[22,8]})
  end
  RESCUE=BlueUnovaDreamyardRescue
  def self.flags
    $PokemonGlobal.blue_regions.fetch("field_events").fetch("UNOVA")
  end
  def self.challenge
    QA.require!(QA.position==[4018,*RESCUE::POSITION] &&
      $game_map.events.fetch(3).trigger==0,"missing Munna action at the tested position")
    $game_player.check_event_trigger_here([0])
    QA.require!($game_map.events.fetch(3).starting,"action did not start Plasma")
    int=QA.start_interpreter(3)
    deadline=System.uptime+65
    while int.running?
      int.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"rescue event did not finish")
      Graphics.update if int.running?
    end
  end
  def self.battle_driver
    battle_scene=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Plasma battle timed out" if @rounds>24
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene) { battle_scene.new }
    end)
    RESCUE::PARTIES.each do |species,moves,type,_|
      QA.require!(!GameData::TrainerType.exists?(type) && GameData::Species.exists?(species) &&
                  moves.all? { |id| GameData::Move.exists?(id) },"unverified BW1 party or type in motor")
      GameData::TrainerType.register({id:type,real_name:"Recruta Plasma QA",gender:0,base_money:0,skill_level:32})
    end
    QA.require!(!GameData::TrainerType.exists?(:UNOVA_QA_CHILI),"Chili scratch type already exists")
    GameData::TrainerType.register({id: :UNOVA_QA_CHILI,real_name:"Chili QA",gender:0,base_money:0,skill_level:32})
    btype=BlueUnovaRoute2Bianca::TYPE
    unless GameData::TrainerType.exists?(btype)
      GameData::TrainerType.register({id:btype,real_name:"Rival QA",gender:1,base_money:0,skill_level:32})
    end
    def BlueUnovaFirstN.pbMessage(*); end
    def BlueUnovaRoute2Bianca.pbMessage(*); end
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args[0]
        if ["N","Bianca"].include?(foe.name)
          bw1={"N"=>[[:PURRLOIN,7,[:SCRATCH,:GROWL]]],
               "Bianca"=>[[:LILLIPUP,6,[:LEER,:TACKLE,:ODORSLEUTH]],[:OSHAWOTT,7,[:TACKLE,:TAILWHIP,:WATERGUN]]]}
          raise "wrong BW1 rival team" unless foe.party.map { |m| [m.species,m.level,m.moves.map(&:id)] }==bw1.fetch(foe.name)
          decision=super
          $blue_rivals<<[foe.name,decision]
          return decision
        end
        if foe.trainer_type==:UNOVA_QA_CHILI
          expected=[[:LILLIPUP,12,[:BITE,:WORKUP]],[:PANSEAR,14,[:INCINERATE,:WORKUP]]]
          raise "wrong BW1 Chili party" unless foe.name=="Chili" && foe.items==[:POTION] &&
            foe.party.map { |mon| [mon.species,mon.level,mon.moves.map(&:id)] }==expected
          decision=super
          $blue_gym_battles<<decision
          return decision
        end
        row=BlueDreamyardCutNativeQA::RESCUE::PARTIES.find { |party| party[2]==foe.trainer_type }
        raise "wrong native Plasma party" unless row && foe.party.size==1 &&
          [foe.party.first.species,foe.party.first.level,foe.party.first.moves.map(&:id)]==[row[0],10,row[1]]
        decision=super
        $blue_rescue_battles << [row[0],decision]
        decision
      end
    end)
  end
  def self.trial_party(win)
    poke=Pokemon.new(win ? :SNIVY : :MAGIKARP,win ? 50 : 2)
    poke.moves.replace([Pokemon::Move.new(win ? :BRICKBREAK : :SPLASH)])
    poke.hp=1 unless win
    $player.party.replace([poke])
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
    Game_Map.prepend(GYM::ScratchGymHook)
    Game.initialize
    Game.set_up_system
    QA.require!(load_data("Data/MapInfos.rxdata").size==212,"wrong scratch index")
    $data_system.start_map_id=4005
    $data_system.start_x=20
    $data_system.start_y=16
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    $PokemonGlobal.blue_regions=BlueRegions.new_state("UNOVA")
    $blue_fennel_answers=[]
    $blue_gear_answers=[]
    $blue_rescue_returns=[]
    $blue_rescue_battles=[]
    $blue_gym_battles=[]
    $blue_gym_answers=[]
    $blue_plates=[]
    $blue_rivals=[]
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,
      {BlueUnovaStarterGift::SPECIES_KEY=>"SNIVY",BlueUnovaPlasmaSpeech::DONE=>true})
    battle_driver
    gear=BlueUnovaFennelFollowup::QA_GEAR
    QA.require!(!GameData::Item.exists?(gear),"QA C-Gear id already in catalog")
    GameData::Item.register({id:gear,real_name:"C-Gear QA",real_name_plural:"C-Gear QA",
      pocket:GameData::Item.get(:TOWNMAP).pocket,price:0,field_use:0,battle_use:0,
      consumable:false,flags:["KeyItem"],real_description:"QA only; no network"})
    QA.require!(GameData::Item.get(gear).is_key_item? && $bag.quantity(gear)==0,"invalid temporary C-Gear")
    QA.require!($bag.quantity(:HM01)==0,"HM pre-seeded")
    open_route(scene,profile)
    visit
    QA.require!($blue_fennel_answers==[false] && $bag.quantity(:HM01)==0,"HM given without local Trio")
    File.binwrite(File.join(profile,"stage.txt"),"Kanto gym plates, real Chili loss and rematch")
    do_gym(scene)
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
    File.binwrite(File.join(profile,"stage.txt"),"Patrat loss and victory; Purrloin loss")
    first_yard=$game_map
    out=QA.path_to([26,12])
    QA.require!(out.length==9,"tree to Munna route changed")
    out.each { |direction| QA.step(direction) }
    trial_party(false); challenge
    QA.require!($blue_rescue_battles==[[:PATRAT,2]] && !flags.include?(RESCUE::FINISH),"first loss advanced rescue")
    trial_party(true); challenge
    QA.require!(flags.include?(RESCUE::PARTIES[0][3]) && !flags.include?(RESCUE::FINISH),"first win finished both")
    trial_party(false); challenge
    QA.require!($blue_rescue_battles.last==[:PURRLOIN,2] && !flags.include?(RESCUE::FINISH),"second loss advanced rescue")
    walk(FEN::WEST_TREE); to_city(scene); visit
    QA.require!($blue_gear_answers.last==false && $bag.quantity(gear)==0,"Fennel gave C-Gear before the second win")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump($PokemonGlobal.blue_regions))
    to_yard(scene)
    loaded=$game_map
    QA.require!(!loaded.equal?(first_yard) && BlueUnovaDreamyardCut.table(loaded)[18,12,1]==0,
      "reloaded Dreamyard lost Cut")
    walk(FEN::WEST_TREE); walk(RESCUE::POSITION)
    File.binwrite(File.join(profile,"stage.txt"),"Purrloin real rematch and Fennel")
    trial_party(true); challenge; challenge
    QA.require!($blue_rescue_battles==[[:PATRAT,2],[:PATRAT,1],[:PURRLOIN,2],[:PURRLOIN,1]] &&
      $blue_rescue_returns==[false,true,false,true,false] && flags.count(RESCUE::FINISH)==1,"incorrect rescue outcome")
    walk(FEN::WEST_TREE); to_city(scene); visit
    QA.require!($blue_gear_answers.last==true && $bag.quantity(gear)==1,"real rescue did not unlock C-Gear")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump($PokemonGlobal.blue_regions))
    walk([9,15]); visit
    QA.require!($blue_gear_answers==[false,false,false,false,true,false],"C-Gear visits changed: #{$blue_gear_answers.inspect}")
    QA.require!([$bag.quantity(gear),$bag.quantity(:HM01)]==[1,1],"C-Gear/HM01 bag count changed")
    # The full six-battle sequence can cross the donor game's autosave interval.
    # Inspect only this run's empty-at-start scratch directory; never leave it.
    File.binwrite(File.join(profile,"stage.txt"),"Return to Accumula with Trio and C-Gear")
    QA.cross(scene,{"source"=>4066,"event"=>4,"threshold"=>[12,27],"destination"=>4047,"arrival"=>[12,1]})
    QA.cross(scene,{"source"=>4047,"event"=>3,"threshold"=>[18,33],"destination"=>4005,"arrival"=>[15,1]})
    QA.require!(QA.position==[4005,15,1] && $bag.quantity(gear)==1 &&
      BlueRegions.local_achievements($PokemonGlobal.blue_regions,"UNOVA").count("TRIO")==1,
      "final return lost regional evidence")
    files=Dir.children(saves)
    QA.require!(files.size<=2,"unexpected number of scratch autosaves: #{files.size}")
    files.each do |name|
      path=File.join(saves,name)
      QA.require!(File.file?(path) && !File.symlink?(path) && File.dirname(File.realpath(path))==saves &&
        SaveData.valid?(SaveData.read_from_file(path)),"non-save data in scratch directory: #{name}")
    end
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\nN:1,Bianca:1,Trio:2:1,Patrat:2:1,Purrloin:2:1,HM01:1,C-Gear:1,transfers:10\n"+files.size.to_s)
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
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
