module BlueUnovaDriftveilClayQA
  QA=BlueMapIDComposedQA
  CLAY=BlueUnovaDriftveilClay
  L=BlueUnovaDriftveilLifts
  P=BlueUnovaDriftveilPlasmaClimax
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
    QA.require!(infos.size==209 && [4019,4021].all? { |id| infos.key?(id) } &&
      ![4015,4020,4038,4040,4050,4065].any? { |id| infos.key?(id) },"gym scope escaped")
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
    stock_bulldoze=%i[TM83 TM028].map { |id| $bag.quantity(id) }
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
      events["UNOVA"].count(CLAY::WON)==1 && %i[TM83 TM028].map { |id| $bag.quantity(id) }==stock_bulldoze &&
      !GameData::Item.exists?(:UNOVA_QA_TM_BULLDOZE),"badge not unique or Bulldoze given too early")
    round=Marshal.load(Marshal.dump(state))
    $PokemonGlobal.blue_regions=round
    round.fetch("field_events")["UNOVA"]=[]
    L::STAGES.reverse_each.with_index do |step,i|
      v=L::PLATFORMS.fetch(step)
      ride(scene,9-i,v[4,2],v[6,2])
    end
    QA.cross(scene,GYM_OUT)
    QA.require!(QA.position==[4019,30,8] && (Dir.children(saves)-["Game.rxdata"]).empty?,"unsafe gym return")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:1|8|2|1|"+Dir.children(saves).length.to_s)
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
  BlueUnovaDriftveilClayQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
