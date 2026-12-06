module BlueUnovaMistraltonRoute7Entrance
  ARRIVED="MISTRALTON_ARRIVED_FROM_CHARGESTONE".freeze
  def self.open?
    return false if $DEBUG || !$game_map || $game_map.map_id!=4032 || !$game_player ||
      [$game_player.x,$game_player.y]!=[43,18]
    state=BlueUnovaFennelCut.regional_state
    state && BlueRegions.local_achievements(state,"UNOVA").include?("QUAKE") &&
      state.fetch("field_events").fetch("UNOVA",[]).include?(ARRIVED)
  end
end

module BlueUnovaCelestialTowerEntry
  ARRIVED="MISTRALTON_ARRIVED_FROM_CHARGESTONE".freeze
  def self.open?
    return false if $DEBUG || !$game_map || $game_map.map_id!=4052 || !$game_player ||
      [$game_player.x,$game_player.y]!=[16,0]
    state=BlueUnovaFennelCut.regional_state
    state && BlueRegions.local_achievements(state,"UNOVA").include?("QUAKE") &&
      state.fetch("field_events").fetch("UNOVA",[]).include?(ARRIVED)
  end
end

module BlueUnovaUN06ComposedB2Q
  QA=BlueMapIDComposedQA
  CITY_IN={"source"=>4032,"event"=>1,"threshold"=>[43,18],"destination"=>4052,"arrival"=>[1,24]}.freeze
  CITY_OUT={"source"=>4052,"event"=>2,"threshold"=>[0,24],"destination"=>4032,"arrival"=>[42,18]}.freeze
  IN={"source"=>4052,"event"=>1,"threshold"=>[16,0],"destination"=>4012,"arrival"=>[6,40]}.freeze
  EXIT={"source"=>4012,"event"=>1,"threshold"=>[6,43],"destination"=>4052,"arrival"=>[16,1]}.freeze
  EDGES=[
    [2,[9,37],[19,39]], [3,[23,34],[34,29]], [4,[39,24],[23,17]], [5,[27,14],[14,9]],
    [6,[10,9],[26,14]], [7,[25,15],[38,24]], [8,[36,26],[22,34]], [9,[20,36],[8,37]]
  ].map { |id,point,arrival|
    {"source"=>4012,"event"=>id,"threshold"=>point,"destination"=>4012,"arrival"=>arrival}.freeze
  }.freeze
  def self.talk(id,point)
    QA.path_to(point).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(id).starting,"Skyla or the bell is unreachable")
    i=QA.start_interpreter(id)
    deadline=System.uptime+4
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"bell event unexpectedly transferred the player")
      Graphics.update if i.running?
    end
  end
  E=BlueUnovaSkylaGym
  GYM_IN={"source"=>4032,"event"=>3,"threshold"=>[34,8],"destination"=>4033,"arrival"=>[7,36]}.freeze
  GYM_OUT={"source"=>4033,"event"=>1,"threshold"=>[7,37],"destination"=>4032,"arrival"=>[34,9]}.freeze
  LAND=[
    [E::LAUNCH.fetch(:cliff),[17,28],[18,28],[7,34]],
    [E::LAUNCH.fetch(:brady),[30,22],[31,22],[17,28]],
    [E::LAUNCH.fetch(:ted),[28,14],[27,14],[30,22]],
    [E::LAUNCH.fetch(:chase),[14,8],[13,8],[28,14]]
  ].freeze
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
    QA.require!(dest==[4033,*to],"wrong lift destination")
    scene.transfer_player
    i.update
    QA.require!(QA.position==dest && !$game_temp.player_transferring,"lift transfer did not reach its landing")
  end

  def self.closed
    QA.start_door(GYM_IN)
    drain(QA.start_interpreter(3))
    QA.require!(QA.position==[4032,34,8],"gym opened without the Skyla's invitation")
    QA.step(2)
  end


  def self.rows(npc)
    npc.party.map { |p| [p.species,p.level,p.gender,p.ability_id,p.item_id,p.moves.map(&:id)] }
  end
  def self.party(win)
    if win
      mon=Pokemon.new(:MAGNEZONE,94)
      mon.moves.replace([Pokemon::Move.new(:THUNDERBOLT)])
    else
      mon=Pokemon.new(:MAGIKARP,2)
      mon.moves.replace([Pokemon::Move.new(:SPLASH)])
      mon.hp=1
    end
    $player.party.replace([mon])
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-celestial-stairs-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-celestial-stairs-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==211 && [4012,4032,4033,4052].all? { |id| infos.key?(id) } &&
      ![4014,4040,4069].any? { |id| infos.key?(id) },"tower fixture exceeded its reservation")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4032,40,18]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","QUAKE"),"failed to prepare Quake")
    QA.require!(File.file?("Audio/SE/BlueUnovaCelestialBell.wav"),"scratch bell chime missing")
    flags=state.fetch("field_events")
    bell=BlueUnovaCelestialBell
    $blue_unova_celestial_lines=[]
    def BlueUnovaCelestialBell.pbMessage(line); $blue_unova_celestial_lines<<line; end
    [E::SKYLA,E::WORKER,E::PILOT].each_with_index do |type,index|
      GameData::TrainerType.register({id:type,real_name:"Mistralton QA",gender:(index==0 ? 1 : 0),base_money:0,skill_level:32})
    end
    [BlueUnovaSkylaBW1::PARTY,*BlueUnovaSkylaBW1::TRAINERS.values].each do |rows|
      built=E.team("Source QA",E::WORKER,rows)
      QA.require!(self.rows(built)==rows,"a BW1 move, gender or ability did not compile in the engine")
    end
    stock=-> { %i[TM62 TM062 TM014 HM02].map { |id| row=GameData::Item.get(id);[row.move,row.field_use,$bag.quantity(id)] } }
    before_stock=stock.call
    QA.require!(before_stock.map { |slot| slot.first(2) }==[[:BUGBUZZ,5],[:FOULPLAY,5],[:ACROBATICS,5],[:FLY,4]] &&
      !GameData::Item.exists?(E::ITEM),"stock reward aliases changed")
    GameData::Item.register({id:E::ITEM,real_name:"TM de Unova - Acrobatics",pocket:9,price:0,field_use:3,
      move: :ACROBATICS,consumable:false,real_description:"TM regional de QA."})
    cls=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbDisplayConfirmMessage(*); false; end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Skyla suite exceeded turn guard" if @rounds>21
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene){cls.new}
    end)
    $skyla_qa_battles=[]
    $skyla_qa_lines=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args.fetch(0)
        expected=foe.name=="Skyla" ? BlueUnovaSkylaBW1::PARTY : BlueUnovaSkylaBW1::TRAINERS.fetch(foe.name.downcase.to_sym)
        raise "wrong BW1 Mistralton roster" unless BlueUnovaUN06ComposedB2Q.rows(foe)==expected
        result=super
        $skyla_qa_battles<<[foe.name,result]
        result
      end
    end)
    def BlueUnovaSkylaGym.pbMessage(line); $skyla_qa_lines<<line; end
    closed
    flags["UNOVA"]=[]
    QA.start_door(CITY_IN)
    blocked=QA.start_interpreter(1)
    deadline=System.uptime+4
    while blocked.running?
      blocked.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"city sent player to Route 7 before arrival")
      Graphics.update if blocked.running?
    end
    QA.step(4)
    flags["UNOVA"]=[BlueUnovaCelestialTowerEntry::ARRIVED]
    city_out=QA.cross(scene,CITY_IN)
    flags["UNOVA"]=[]
    QA.start_door(IN)
    i=QA.start_interpreter(1)
    limit=System.uptime+4
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<limit,"tower opened without prior travel")
      Graphics.update if i.running?
    end
    QA.require!(QA.position==[4052,16,0],"closed tower moved the player")
    QA.step(2)
    flags["UNOVA"]=[BlueUnovaCelestialTowerEntry::ARRIVED]
    entry=QA.cross(scene,IN)
    begin
      QA.path_to([9,6])
      raise "on-foot bypass to belfry"
    rescue RuntimeError=>e
      raise unless e.message.include?("Sem caminho")
    end
    stairs=EDGES.first(4).map { |edge| QA.cross(scene,edge) }
    arrived=BlueUnovaCelestialTowerEntry::ARRIVED
    talk(11,[9,6])
    QA.require!($blue_unova_celestial_lines.empty? && flags["UNOVA"]==[arrived],"bell before Skyla's request")
    state["current"]="KANTO"
    talk(10,[12,8])
    QA.require!($blue_unova_celestial_lines.empty?,"borrowed Skyla scene in the wrong region")
    state["current"]="UNOVA"
    talk(10,[12,8])
    talk(10,[12,8])
    QA.require!(flags["UNOVA"]==[arrived,bell::ASKED] && $blue_unova_celestial_lines==[bell::CUE],
      "request or premature invitation")
    talk(11,[9,6])
    talk(11,[9,6])
    ready=$PokemonGlobal.blue_regions.fetch("field_events")
    QA.require!(ready["UNOVA"]==[arrived,bell::ASKED,bell::RUNG,bell::INVITED] &&
      $blue_unova_celestial_lines==[bell::CUE,bell::THANKS] &&
      !BlueRegions.local_achievements($PokemonGlobal.blue_regions,"UNOVA").include?("JET"),
      "bell or invitation repeated, or Jet awarded early")
    EDGES.last(4).each { |edge| stairs<<QA.cross(scene,edge) }
    back=QA.cross(scene,EXIT)
    city_back=QA.cross(scene,CITY_OUT)
    QA.require!(stairs.size==8 && [city_out,entry,back,city_back,*stairs].all? { |edge| edge.fetch("steps")>0 } &&
      QA.position==[4032,42,18] && ready["UNOVA"].include?(bell::INVITED) &&
      Dir.empty?(saves),"unsafe tower return or Twist Mountain open")
    QA.require!($PokemonGlobal.blue_regions.equal?(state) && ready["UNOVA"]==[arrived,bell::ASKED,bell::RUNG,bell::INVITED],
      "the gym did not inherit the invitation from the tower event")
    crystals=BlueRegions.crystal_total(state,0)
    events=ready
    QA.cross(scene,GYM_IN)
    initial=LAND.first[0]
    drain(interact(2,initial))
    QA.require!(QA.position==[4033,*initial],"launch skipped Cliff")
    party(true)
    E::ACTORS.keys.each_with_index do |name,i|
      drain(interact(10+i,E::ACTORS.fetch(name)))
      QA.require!(events["UNOVA"].include?(E.flag(name)),"trainer did not mark valid victory")
      ride(scene,2+i,LAND[i][0],LAND[i][1]) if i<4
    end
    before=events["UNOVA"].dup
    party(false)
    drain(interact(15,E::STAND))
    QA.require!($skyla_qa_battles.last==["Skyla",2] && events["UNOVA"]==before &&
      BlueRegions.crystal_total(state,0)==crystals && $bag.quantity(E::ITEM)==0,"Skyla loss awarded progress")
    party(true)
    $bag.singleton_class.prepend(Module.new do
      def add_all(item,qty=1)
        return false if item==BlueUnovaSkylaGym::ITEM && $skyla_qa_refuse_tm
        super
      end
    end)
    $skyla_qa_refuse_tm=true
    drain(interact(15,E::STAND))
    QA.require!($skyla_qa_battles.last==["Skyla",1] && events["UNOVA"]==before+[E::WON] && $bag.quantity(E::ITEM)==0,
      "pending TM wasn't kept separate")
    $skyla_qa_refuse_tm=false
    drain(interact(15,E::STAND))
    drain(interact(15,E::STAND))
    current=$PokemonGlobal.blue_regions
    QA.require!($skyla_qa_battles==[["Cliff",1],["Brady",1],["Ted",1],["Chase",1],["Arnold",1],["Skyla",2],["Skyla",1]] &&
      BlueRegions.local_achievements(current,"UNOVA").count("JET")==1 && BlueRegions.crystal_total(current,0)==crystals+1 &&
      $bag.quantity(E::ITEM)==1 && $skyla_qa_lines.length==1 && stock.call==before_stock &&
      current.fetch("field_events").fetch("UNOVA")==before+[E::WON,E::PAID],
      "duplicated or missing Jet, emerald, Acrobatics, or stock changed")
    current.fetch("field_events")["UNOVA"]=[]
    LAND.reverse_each.with_index { |range,i| ride(scene,9-i,range[2],range[3]) }
    QA.cross(scene,GYM_OUT)
    QA.require!(QA.position==[4032,34,9] && (Dir.children(saves)-["Game.rxdata"]).empty?,
      "unsafe hangar return or unexpected save files")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n8:4:5:2:1|8|2|1:1:1|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaCelestialTowerStairsNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaCelestialTowerStairsNoModal)
  PluginManager.runPlugins
  BlueUnovaUN06ComposedB2Q.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
