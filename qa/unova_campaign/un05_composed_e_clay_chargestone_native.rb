module BlueUnovaUN05ComposedE
  QA=BlueMapIDComposedQA
  CLAY=BlueUnovaDriftveilClay
  L=BlueUnovaDriftveilLifts
  P=BlueUnovaDriftveilPlasmaClimax
  R=BlueUnovaDriftveilClayReward
  ROUTE_WEST={"source"=>4019,"event"=>2,"threshold"=>[0,14],"destination"=>4051,"arrival"=>[32,23]}.freeze
  ROUTE_EAST={"source"=>4051,"event"=>1,"threshold"=>[33,23],"destination"=>4019,"arrival"=>[1,14]}.freeze
  CITY_IN={"source"=>4019,"event"=>1,"threshold"=>[30,7],"destination"=>4021,"arrival"=>[7,36]}.freeze
  GYM_OUT={"source"=>4021,"event"=>1,"threshold"=>[7,37],"destination"=>4019,"arrival"=>[30,8]}.freeze

  def self.interact(id,point)
    QA.path_to(point).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(id).starting,"gym control or trainer did not activate")
    QA.start_interpreter(id)
  end

  def self.drain(i)
    deadline=System.uptime+110
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"unexpected lift or battle stall")
      Graphics.update if i.running?
    end
  end

  def self.ride(scene,id,point,to)
    i=interact(id,point)
    deadline=System.uptime+5
    until $game_temp.player_transferring
      i.update
      QA.require!(i.running? && System.uptime<deadline,"lift failed to request a native transfer")
      Graphics.update
    end
    dest=[$game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y]
    QA.require!(dest==[4021,*to],"wrong lift destination")
    scene.transfer_player
    i.update
    QA.require!(QA.position==dest && !$game_temp.player_transferring,"lift transfer did not reach its landing")
  end

  def self.closed
    QA.start_door(CITY_IN)
    drain(QA.start_interpreter(1))
    QA.require!(QA.position==[4019,30,7],"gym opened without the Driftveil release")
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-driftveil-clay-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-driftveil-clay-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==210 && [4019,4021,4051].all? { |id| infos.key?(id) } &&
      ![4014,4015,4020,4038,4040,4050,4065].any? { |id| infos.key?(id) },"gym scope escaped")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4019,40,14]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    events=state.fetch("field_events")
    prior=[P::CUSTODY]
    events["UNOVA"]=prior.dup
    QA.require!(BlueRegions.award(state,"UNOVA","BOLT"),"failed to prepare Bolt")
    before=BlueRegions.crystal_total(state,0)
    closed
    QA.step(2)
    QA.start_door(ROUTE_WEST)
    drain(QA.start_interpreter(2))
    QA.require!(QA.position==[4019,0,14],"Route 6 contact path opened before Clay")
    QA.step(6)
    events["UNOVA"]=prior+[P::RELEASED]
    state["current"]="KANTO"
    closed
    QA.step(2)
    state["current"]="UNOVA"
    QA.cross(scene,CITY_IN)
    QA.require!(QA.position==[4021,7,36],"wrong driftveil gym arrival")
    begin
      QA.path_to(CLAY::STAND)
      raise "on-foot bypass through the lift platforms"
    rescue RuntimeError=>err
      raise unless err.message.include?("Sem caminho")
    end
    events["UNOVA"]=prior.dup
    drain(interact(2,L::PLATFORMS.fetch(:entry)[0,2]))
    QA.require!(QA.position==[4021,*L::PLATFORMS.fetch(:entry)[0,2]],"lift opened without release")
    events["UNOVA"]=prior+[P::RELEASED]
    L::STAGES.each_with_index do |step,i|
      v=L::PLATFORMS.fetch(step)
      ride(scene,2+i,v[0,2],v[2,2])
      QA.require!(events["UNOVA"]==prior+[P::RELEASED]+L::FLAGS.first(i+1),"wrong lift order mark")
    end
    GameData::TrainerType.register({id:CLAY::TYPE,real_name:"Clay QA",gender:0,base_money:0,skill_level:32}) unless GameData::TrainerType.exists?(CLAY::TYPE)
    scene_type=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbDisplayConfirmMessage(*); false; end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Clay fight stalled" if @rounds>12
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene) { scene_type.new }
    end)
    $blue_unova_clay_results=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args.fetch(0)
        rows=foe.party.map { |m| [m.species,m.level,m.gender,m.ability_id,m.moves.map(&:id)] }
        raise "wrong BW1 Clay team" unless foe.name=="Clay" && rows==BlueUnovaDriftveilBW1::PARTY &&
          foe.party.all? { |m| m.item_id.nil? }
        outcome=super
        $blue_unova_clay_results<<outcome
        outcome
      end
    end)
    stock_read=-> { %i[TM83 TM028].map { |id| info=GameData::Item.get(id);[info.move,info.field_use,$bag.quantity(id)] } }
    stock_bulldoze=stock_read.call
    QA.require!(stock_bulldoze.all? { |slot| slot[0,2]==[:BULLDOZE,5] } && !GameData::Item.exists?(R::ITEM),"stock Bulldoze aliases changed")
    GameData::Item.register({id:R::ITEM,real_name:"TM de Unova - Bulldoze",pocket:9,price:0,
        field_use:3,move: :BULLDOZE,consumable:false,real_description:"TM regional de QA."})
    $blue_un05e_reward_lines=[]
    def BlueUnovaDriftveilClayReward.pbMessage(line); $blue_un05e_reward_lines<<line; end
    weak=Pokemon.new(:MAGIKARP,2)
    weak.moves.replace([Pokemon::Move.new(:SPLASH)])
    weak.hp=1
    $player.party.replace([weak])
    drain(interact(10,CLAY::STAND))
    QA.require!($blue_unova_clay_results==[2] && BlueRegions.crystal_total(state,0)==before &&
      !BlueRegions.local_achievements(state,"UNOVA").include?("QUAKE"),"badge after loss")
    good=Pokemon.new(:LAPRAS,95)
    good.moves.replace([Pokemon::Move.new(:SURF)])
    $player.party.replace([good])
    drain(interact(10,CLAY::STAND))
    drain(interact(10,CLAY::STAND))
    QA.require!($blue_unova_clay_results==[2,1] && BlueRegions.crystal_total(state,0)==before+1 &&
      BlueRegions.local_achievements(state,"UNOVA").count("QUAKE")==1 &&
      events["UNOVA"].count(CLAY::WON)==1 && stock_read.call==stock_bulldoze &&
      $bag.quantity(R::ITEM)==0 && !events["UNOVA"].include?(R::PAID),"badge not unique or Bulldoze given too early")
    round=Marshal.load(Marshal.dump(state))
    $PokemonGlobal.blue_regions=round
    earned=round.fetch("field_events").fetch("UNOVA").dup
    round.fetch("field_events")["UNOVA"]=[]
    L::STAGES.reverse_each.with_index do |step,i|
      v=L::PLATFORMS.fetch(step)
      ride(scene,9-i,v[4,2],v[6,2])
    end
    QA.cross(scene,GYM_OUT)
    QA.require!(QA.position==[4019,30,8],"unsafe gym return after temporary guard test")
    round.fetch("field_events")["UNOVA"]=earned
    QA.cross(scene,ROUTE_WEST)
    QA.require!(QA.position==[4051,32,23] && $bag.quantity(R::ITEM)==0,"portal gave the gift too early")
    round["current"]="KANTO"
    drain(interact(2,R::CONTACT))
    QA.require!($bag.quantity(R::ITEM)==0 && $blue_un05e_reward_lines.empty?,"reward outside Unova")
    round["current"]="UNOVA"
    $bag.singleton_class.prepend(Module.new do
      def add_all(item,qty=1)
        return false if item==BlueUnovaDriftveilClayReward::ITEM && $blue_un05e_refuse
        super
      end
    end)
    $blue_un05e_refuse=true
    drain(interact(2,R::CONTACT))
    QA.require!($bag.quantity(R::ITEM)==0 && !round.fetch("field_events").fetch("UNOVA").include?(R::PAID),
      "claimed when the bag refused")
    $blue_un05e_refuse=false
    drain(interact(2,R::CONTACT))
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(round))
    drain(interact(2,R::CONTACT))
    QA.require!($bag.quantity(R::ITEM)==1 && $blue_un05e_reward_lines.size==1 &&
      GameData::Item.get(R::ITEM).is_TM? && stock_read.call==stock_bulldoze &&
      [2,4,6,8].none? { |dir| $game_map.passableStrict?(21,0,dir) },"reuse failed or cave opened early")
    QA.cross(scene,ROUTE_EAST)
    QA.require!(QA.position==[4019,1,14] && (Dir.children(saves)-["Game.rxdata"]).empty?,"unsafe Route 6 return")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:1|8|4|1:1|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaDriftveilClayNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaDriftveilClayNoModal)
  PluginManager.runPlugins
  BlueUnovaUN05ComposedE.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
