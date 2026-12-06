module BlueUnovaTwistGate
  SURF_PAID="ROUTE7_ALDER_SURF_HM_DELIVERED".freeze
  ARRIVED="ICIRRUS_ARRIVED_FROM_TWIST".freeze
  def self.at?(mid,point)
    !$DEBUG && $game_map && $game_map.map_id==mid && $game_player && [$game_player.x,$game_player.y]==point
  end
  def self.local
    s=BlueUnovaFennelCut.regional_state
    return nil unless s && BlueRegions.local_achievements(s,"UNOVA").include?("JET")
    marks=s.fetch("field_events")
    marks if marks.fetch("UNOVA",[]).include?(SURF_PAID)
  end
  def self.open?
    at?(4052,[39,15]) && !local.nil?
  end
  def self.arrival
    return false unless at?(4024,[20,32])
    events=local
    return false unless events
    f=events.fetch("UNOVA",[])
    return false if f.include?(ARRIVED)
    events["UNOVA"]=f+[ARRIVED]
    true
  end
end

module BlueUnovaIcirrusIce
  MARK="ICIRRUS_BRYCEN_ICE_SWITCH".freeze
  ARRIVED="ICIRRUS_ARRIVED_FROM_TWIST".freeze
  def self.local
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("JET")
    events=state.fetch("field_events")
    events if events.fetch("UNOVA",[]).include?(ARRIVED)
  end
  def self.open?
    events=local
    events && events.fetch("UNOVA",[]).include?(MARK)
  end
  def self.press
    return false if $DEBUG || !$game_map || $game_map.map_id!=4025 || !$game_player ||
      [$game_player.x,$game_player.y]!=[24,20]
    events=local
    return false unless events && !open?
    events["UNOVA"]=events.fetch("UNOVA",[])+[MARK]
    $game_map.blue_unova_open_ice_gate!
    true
  end
end
module BlueUnovaIcirrusIceMap
  def setup(mid)
    rv=super
    blue_unova_open_ice_gate! if mid==4025 && BlueUnovaIcirrusIce.open?
    rv
  end
  def blue_unova_open_ice_gate!
    @map.data[25,13,1]=0 if map_id==4025
  end
end
Game_Map.prepend(BlueUnovaIcirrusIceMap)

module BlueUnovaBrycenWiseSwitch
  def press
    events=local
    return false unless events && [:grant,:miriam,:kendrew].all? { |who|
      events.fetch("UNOVA",[]).include?(BlueUnovaBrycenGym.mark(who)) }
    super
  end
end
BlueUnovaIcirrusIce.singleton_class.prepend(BlueUnovaBrycenWiseSwitch)

module BlueUnovaUN06ComposedD
  QA=BlueMapIDComposedQA
  ICE=BlueUnovaIcirrusIce
  E=BlueUnovaBrycenGym
  TWIST_IN={"source"=>4069,"event"=>2,"threshold"=>[45,8],"destination"=>4024,"arrival"=>[20,32]}.freeze
  TWIST_OUT={"source"=>4024,"event"=>1,"threshold"=>[20,33],"destination"=>4069,"arrival"=>[44,8]}.freeze
  STAMP={"source"=>4024,"event"=>2,"threshold"=>[20,32]}.freeze
  IN={"source"=>4024,"event"=>3,"threshold"=>[22,5],"destination"=>4025,"arrival"=>[8,34]}.freeze
  OUT={"source"=>4025,"event"=>2,"threshold"=>[8,35],"destination"=>4024,"arrival"=>[22,6]}.freeze
  def self.slide(scene,trip)
    a,d,b,steps=trip
    QA.require!(QA.position==[4025,*a] && !$game_player.pbTerrainTag.ice &&
      !$PokemonGlobal.ice_sliding,"tried starting a slide on the wrong tile")
    $game_player.move_generic(d,true) # The only commanded direction per lane.
    deadline=System.uptime+20
    moving=false
    positions=[]
    loop do
      Graphics.update
      Input.update
      scene.update
      point=[$game_player.x,$game_player.y]
      positions << point if positions.last!=point
      moving||=$PokemonGlobal.ice_sliding
      break if point==b && !$game_player.moving? && !$PokemonGlobal.ice_sliding
      QA.require!($game_map.map_id==4025 && (a[0]==b[0] ? point[0]==a[0] : point[1]==a[1]) &&
        System.uptime<deadline,"native slide didn't stop at the intended bank: #{trip.inspect} got #{point.inspect}")
    end
    QA.require!(moving && positions.length==steps && !$game_player.pbTerrainTag.ice &&
      $game_player.walk_anime,"slide did not use native automatic movement or restore animation")
    positions.length
  end


  def self.press
    QA.require!(QA.position==[4025,25,19],"switch must begin on the dry pivot")
    QA.step(2)
    QA.step(4)
    QA.require!($game_map.events.fetch(1).starting,"ice switch did not start")
    i=QA.start_interpreter(1)
    deadline=System.uptime+4
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"switch moved the player")
      Graphics.update if i.running?
    end
    QA.step(6)
    QA.step(8)
  end


  def self.talk(id,point)
    QA.path_to(point).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(id).starting,"Icirrus Gym actor did not activate")
    i=QA.start_interpreter(id)
    deadline=System.uptime+120
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"gym actor transferred or stalled")
      Graphics.update if i.running?
    end
  end

  def self.rows(t)
    t.party.map { |p| [p.species,p.level,p.gender,p.ability_id,p.item_id,p.moves.map(&:id)] }
  end

  def self.drain_arrival
    it=QA.start_interpreter(2)
    deadline=System.uptime+4
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"arrival trigger stalled")
      Graphics.update if it.running?
    end
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    data=Module.new
    data.const_set(:REGISTRY,load_data("Data/blue-unova-brycen-gym-registry.dat"))
    Object.const_set(:BlueRegionData,data)
    load File.expand_path("Data/blue-unova-brycen-gym-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==210 && [4024,4025,4069].all? { |id| infos.key?(id) } &&
      ![4017,4033,4040,4053].any? { |id| infos.key?(id) },"Icirrus Gym exceeded scope")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4069,20,28]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","JET") && GameData::TerrainTag.get(12).ice,"missing badge or native Ice")
    crystals=BlueRegions.crystal_total(state,0)
    flags=state.fetch("field_events")
    flags["UNOVA"]=[BlueUnovaTwistGate::SURF_PAID]
    QA.require!(QA.path_to([44,8]).size==44 && !$game_player.pbTerrainTag.ice,"wrong dry Twist approach")
    arrival=QA.cross(scene,TWIST_IN)
    unless $game_map.events.fetch(2).starting
      QA.step(8)
      QA.start_door(STAMP)
    end
    drain_arrival
    QA.require!(flags["UNOVA"]==[BlueUnovaTwistGate::SURF_PAID,ICE::ARRIVED] &&
      [2,4,6,8].none? { |d| $game_map.passableStrict?(20,0,d) || $game_map.passableStrict?(43,15,d) },
      "Icirrus was not earned through the native arrival or a later route is open")
    enter=QA.cross(scene,IN)
    [E::LEADER,E::BELT,E::GIRL].each_with_index do |type,i|
      GameData::TrainerType.register({id:type,real_name:"Icirrus QA",gender:(i==2 ? 1 : 0),base_money:0,skill_level:32})
    end
    [BlueUnovaBrycenBW1::PARTY,*BlueUnovaBrycenBW1::TRAINERS.values].each do |data|
      QA.require!(rows(E.build("QA",E::BELT,data))==data,"exact BW1 Icirrus roster not compilable")
    end
    stock=-> { %i[TM79 TM079 HM03].map { |id| item=GameData::Item.get(id); [item.move,item.field_use,$bag.quantity(id)] } }
    before_stock=stock.call
    QA.require!(before_stock.map { |slot| slot.first(2) }==[[:DARKPULSE,5],[:DAZZLINGGLEAM,5],[:SURF,4]] &&
      GameData::Move.exists?(:FROSTBREATH) && !GameData::Item.exists?(E::ITEM),"stock Frost Breath conflict")
    GameData::Item.register({id:E::ITEM,real_name:"TM de Unova - Frost Breath",pocket:9,price:0,
      field_use:3,move: :FROSTBREATH,consumable:false,real_description:"TM regional de QA."})
    bs=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbDisplayConfirmMessage(*); false; end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Icirrus gym battle stalled" if @rounds>17
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene){bs.new}
    end)
    $blue_unova_brycen_battles=[]
    $blue_unova_brycen_lines=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args.fetch(0)
        expected=foe.name=="Brycen" ? BlueUnovaBrycenBW1::PARTY : BlueUnovaBrycenBW1::TRAINERS.fetch(foe.name.downcase.to_sym)
        raise "Icirrus BW1 team changed" unless BlueUnovaUN06ComposedD.rows(foe)==expected
        result=super
        $blue_unova_brycen_battles<<[foe.name,result]
        result
      end
    end)
    def BlueUnovaBrycenGym.pbMessage(line); $blue_unova_brycen_lines<<line; end
    good=Pokemon.new(:ARCANINE,96)
    good.moves.replace([Pokemon::Move.new(:FLAMETHROWER)])
    $player.party.replace([good])
    talk(3,E::ACTORS.fetch(:grant))
    QA.path_to([8,30]).each { |d| QA.step(d) }
    distances=[slide(scene,[[8,30],8,[8,19],11])]
    talk(4,E::ACTORS.fetch(:miriam))
    QA.path_to([8,19]).each { |d| QA.step(d) }
    distances<<slide(scene,[[8,19],6,[25,19],17])
    press
    QA.require!(!ICE.open?,"switch disregarded the approach trainer")
    talk(5,E::ACTORS.fetch(:kendrew))
    QA.path_to([25,19]).each { |d| QA.step(d) }
    press
    QA.require!(ICE.open?,"last ice path did not unlock")
    distances<<slide(scene,[[25,19],8,[25,14],5])
    talk(6,E::ACTORS.fetch(:mikiko))
    QA.path_to([25,14]).each { |d| QA.step(d) }
    distances<<slide(scene,[[25,14],8,[25,8],6])
    talk(7,E::ACTORS.fetch(:chandra))
    talk(8,E::ACTORS.fetch(:thomas))
    earlier=flags["UNOVA"].dup
    weak=Pokemon.new(:MAGIKARP,2)
    weak.hp=1
    weak.moves.replace([Pokemon::Move.new(:SPLASH)])
    $player.party.replace([weak])
    talk(9,E::STAND)
    QA.require!($blue_unova_brycen_battles.last==["Brycen",2] && flags["UNOVA"]==earlier &&
      $bag.quantity(E::ITEM)==0 && BlueRegions.crystal_total(state,0)==crystals,"defeat rewarded Brycen progress")
    $player.party.replace([good])
    talk(9,E::STAND)
    talk(9,E::STAND)
    earned=$PokemonGlobal.blue_regions
    QA.require!(BlueRegions.local_achievements(earned,"UNOVA").count("FREEZE")==1 &&
      BlueRegions.crystal_total(earned,0)==crystals+1 && $bag.quantity(E::ITEM)==1 &&
      $blue_unova_brycen_lines.length==1 && stock.call==before_stock &&
      earned.fetch("field_events").fetch("UNOVA")==earlier+[E::WON,E::PAID] &&
      $blue_unova_brycen_battles==[["Grant",1],["Miriam",1],["Kendrew",1],["Mikiko",1],
        ["Chandra",1],["Thomas",1],["Brycen",2],["Brycen",1]],"Brycen rewards duplicated or incomplete")
    QA.path_to([25,8]).each { |d| QA.step(d) }
    distances<<slide(scene,[[25,8],2,[25,14],6])
    distances<<slide(scene,[[25,14],2,[25,19],5])
    distances<<slide(scene,[[25,19],4,[8,19],17])
    distances<<slide(scene,[[8,19],2,[8,30],11])
    exit=QA.cross(scene,OUT)
    QA.require!(distances==[11,17,5,6,6,5,17,11] && enter.fetch("steps")>0 && exit.fetch("steps")>0 &&
      QA.position==[4024,22,6] && (Dir.children(saves)-["Game.rxdata"]).empty?,
      "Brycen roundtrip or controlled profile failed")
    # The south exit is reached through the arrival event's own tile.
    QA.start_door(STAMP)
    drain_arrival
    QA.require!(flags["UNOVA"].count(ICE::ARRIVED)==1,"walking the return repeated the arrival mark")
    final=QA.cross(scene,TWIST_OUT)
    QA.require!(arrival.fetch("steps")>0 && final.fetch("steps")>0 && QA.position==[4069,44,8] &&
      $PokemonGlobal.blue_regions.equal?(state) && flags["UNOVA"].include?(ICE::ARRIVED) &&
      BlueRegions.local_achievements(state,"UNOVA").include?("FREEZE"),"return lost the earned state")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n6:2:1|8|4|1:1:1|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaBrycenGymNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaBrycenGymNoModal)
  PluginManager.runPlugins
  BlueUnovaUN06ComposedD.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
