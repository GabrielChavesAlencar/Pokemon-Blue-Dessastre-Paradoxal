module BlueUnovaVictoryRoadNeutral
  MID=4074
  BADGES=%w[TRIO BASIC INSECT BOLT QUAKE JET FREEZE LEGEND].freeze
  def self.complete_badge_checks?
    return false if $DEBUG || !$game_map || $game_map.map_id!=4055 || !$game_player ||
      [$game_player.x,$game_player.y]!=[54,7]
    state=BlueUnovaFennelCut.regional_state
    return false unless state && (BADGES-BlueRegions.local_achievements(state,"UNOVA")).empty?
    f=state.fetch("field_events").fetch("UNOVA",[])
    (BADGES.map { |name| "ROUTE10_GATE_#{name}" }+[BlueUnovaRoute10RivalsQA::PAID]).all? { |m| f.include?(m) }
  end
  def self.open?(x,y)
    return false if $DEBUG || !$game_map || $game_map.map_id!=MID || !$game_player ||
      [$game_player.x,$game_player.y]!=[x,y]
    state=BlueUnovaFennelCut.regional_state
    return false unless state && (BADGES-BlueRegions.local_achievements(state,"UNOVA")).empty?
    if [x,y]==[57,13]
      events=state.fetch("field_events")
      seen=events.fetch("UNOVA",[])
      events["UNOVA"]=seen+["VICTORY_ROAD_LAST_STAIR_CLEARED"] unless seen.include?("VICTORY_ROAD_LAST_STAIR_CLEARED")
    end
    true
  end
  def self.league?
    return false if $DEBUG || !$game_map || $game_map.map_id!=4074 || !$game_player ||
      [$game_player.x,$game_player.y]!=[55,0]
    state=BlueUnovaFennelCut.regional_state
    return false unless state && (BADGES-BlueRegions.local_achievements(state,"UNOVA")).empty?
    f=state.fetch("field_events").fetch("UNOVA",[])
    (BADGES.map { |name| "ROUTE10_GATE_#{name}" }+["VICTORY_ROAD_LAST_STAIR_CLEARED"]).all? { |m| f.include?(m) }
  end
end

module BlueUnovaRoute10BadgeGates
  BADGES=%w[TRIO BASIC INSECT BOLT QUAKE JET FREEZE LEGEND].freeze
  ROWS=[41,37,33,29,25,21,17,13].freeze
  MARKS=BADGES.map { |name| "ROUTE10_GATE_#{name}" }.freeze
  def self.press(i)
    return false if $DEBUG || !$game_map || $game_map.map_id!=4055 || !$game_player ||
      [$game_player.x,$game_player.y]!=[54,ROWS.fetch(i)+1]
    state=BlueUnovaFennelCut.regional_state
    return false unless state
    achievements=BlueRegions.local_achievements(state,"UNOVA")
    events=state.fetch("field_events")
    list=events.fetch("UNOVA",[])
    return false unless BADGES.first(i+1).all? { |badge| achievements.include?(badge) } &&
      MARKS.first(i).all? { |key| list.include?(key) } && !list.include?(MARKS.fetch(i))
    events["UNOVA"]=list+[MARKS.fetch(i)]
    $game_map.blue_unova_route10_open_row(ROWS.fetch(i))
    true
  end
  module Map
    def setup(mid)
      result=super
      if mid==4055
        state=BlueUnovaFennelCut.regional_state
        if state
          e=BlueUnovaRoute10BadgeGates
          owned=BlueRegions.local_achievements(state,"UNOVA")
          saved=state.fetch("field_events").fetch("UNOVA",[])
          e::ROWS.each_with_index do |row,i|
            break unless (e::BADGES.first(i+1)-owned).empty? && (e::MARKS.first(i+1)-saved).empty?
            blue_unova_route10_open_row(row)
          end
        end
      end
      result
    end
    def blue_unova_route10_open_row(y)
      (53..55).each { |x| @map.data[x,y,1]=0 } if map_id==4055
    end
  end
end
Game_Map.prepend(BlueUnovaRoute10BadgeGates::Map)

module BlueUnovaRoute10AnnexAfterRival
  def self.open?
    return false if $DEBUG || !$game_map || $game_map.map_id!=4055 || !$game_player ||
      [$game_player.x,$game_player.y]!=[40,0]
    f=BlueUnovaRoute10RivalsQA.flags
    f && f.fetch("UNOVA",[]).include?(BlueUnovaRoute10RivalsQA::PAID)
  end
end

module BlueUnovaRoute10RivalsQA
  TYPE=:UNOVA_QA_KANTO_ROUTE10_CHEREN
  WON="ROUTE10_CHEREN_BW1_DEFEATED".freeze
  PAID="ROUTE10_BIANCA_REVIVES_PAID".freeze
  DATA=BlueUnovaRoute10CherenBW1
  def self.at?(point)
    !$DEBUG && $game_map && $game_map.map_id==4055 && $game_player &&
      [$game_player.x,$game_player.y]==point && $game_player.direction==8
  end
  def self.flags
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("LEGEND")
    f=state.fetch("field_events")
    f if f.fetch("UNOVA",[]).include?("OPELUCID_JUNIPER_MASTER_BALL_PAID")
  end
  def self.team(starter)
    t=NPCTrainer.new("Cheren",TYPE)
    t.party.replace(DATA.party(starter).map do |species,level,gender,ability,item,moves|
      p=Pokemon.new(species,level)
      p.gender=gender
      p.ability=ability
      p.item=item
      p.moves.replace(moves.map { |move| Pokemon::Move.new(move) })
      p
    end)
    t
  end
  def self.fight
    return false if @busy || !at?([29,17]) || !$player || $player.able_pokemon_count<1
    prologue=$PokemonGlobal.instance_variable_get(:@blue_unova_bw1_prologue)
    who=prologue.is_a?(Hash) && prologue["UNOVA_BW1_CHOSEN_STARTER"]
    return false unless who && DATA::VARIANTS.key?(who.to_sym)
    f=flags
    return false unless f && !f.fetch("UNOVA",[]).include?(WON)
    @busy=true
    begin
      setBattleRule("single","canlose","nomoney")
      return false unless TrainerBattle.start_core(team(who.to_sym))==1
      $player.party.each(&:heal)
      f["UNOVA"]=f.fetch("UNOVA",[])+[WON]
      true
    ensure
      @busy=false
    end
  end
  def self.give_revives
    $bag.add_all(DATA::GIFT,DATA::COUNT)
  end
  def self.gift
    return false unless at?([32,17]) && GameData::Item.exists?(DATA::GIFT)
    f=flags
    return false unless f
    list=f.fetch("UNOVA",[])
    return false unless list.include?(WON) && !list.include?(PAID) && give_revives
    f["UNOVA"]=list+[PAID]
    true
  end
end

module BlueUnovaRoute10RivalsQA
  def self.rows(npc)
    npc.party.map { |p| [p.species,p.level,p.gender,p.ability_id,p.item_id,p.moves.map(&:id)] }
  end
end

module BlueUnovaRoute10RivalsQAProof
  QA=BlueMapIDComposedQA
  E=BlueUnovaRoute10RivalsQA
  B=BlueUnovaRoute10BadgeGates
  ANNEX={"source"=>4055,"event"=>3,"threshold"=>[40,0],"destination"=>4055,"arrival"=>[54,44]}.freeze
  RETURN={"source"=>4055,"event"=>12,"threshold"=>[54,45],"destination"=>4055,"arrival"=>[40,1]}.freeze
  CAVE={"source"=>4055,"event"=>13,"threshold"=>[54,7],"destination"=>4074,"arrival"=>[8,44]}.freeze
  CAVE_OUT={"source"=>4074,"event"=>8,"threshold"=>[8,46],"destination"=>4055,"arrival"=>[54,8]}.freeze
  LEAGUE={"source"=>4074,"event"=>7,"threshold"=>[55,0],"destination"=>4045,"arrival"=>[19,28]}.freeze
  LEAGUE_BACK={"source"=>4045,"event"=>1,"threshold"=>[19,29],"destination"=>4074,"arrival"=>[55,1]}.freeze
  STEPS=[
    [[16,32],[25,34]],[[24,35],[15,32]],[[35,24],[46,25]],
    [[45,26],[34,24]],[[57,13],[47,7]],[[46,8],[56,13]]
  ].each_with_index.map { |(at,to),i|
    {"source"=>4074,"destination"=>4074,"event"=>i+1,"threshold"=>at,"arrival"=>to}
  }.freeze
  def self.gate(id,point=nil)
    QA.start_door({"source"=>4055,"event"=>id,"threshold"=>point}) if point
    it=QA.start_interpreter(id)
    max=System.uptime+4
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<max,"badge or blocked annex gate teleported")
      Graphics.update if it.running?
    end
  end
  def self.face(id,point)
    QA.path_to(point).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(id).starting,"rival actor is not reachable")
    it=QA.start_interpreter(id)
    limited=System.uptime+120
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<limited,"rival stage transferred or stalled")
      Graphics.update if it.running?
    end
  end
  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"scratch profile is not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    data=Module.new
    data.const_set(:REGISTRY,load_data("Data/blue-unova-route10-rivals-registry.dat"))
    Object.const_set(:BlueRegionData,data)
    load File.expand_path("Data/blue-unova-route10-rivals-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==210 && [4045,4055,4074].all? { |n| infos.key?(n) } && ![4040,4041,4042].any? { |n| infos.key?(n) },"fixture exceeds Route 10")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4055,24,34]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    GameData::TrainerType.register({id:E::TYPE,real_name:"Cheren",gender:0,base_money:0,skill_level:32})
    %i[SNIVY TEPIG OSHAWOTT].each do |starter|
      QA.require!(E.rows(E.team(starter))==E::DATA.party(starter),"BW1 Route 10 variant did not compile")
    end
    fight_scene=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbDisplayConfirmMessage(*); false; end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Route 10 battle guard" if @rounds>21
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new { define_method(:create_battle_scene){fight_scene.new} })
    $blue_route10_results=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        row=args.fetch(0)
        raise "wrong Route 10 rival" unless row.name=="Cheren" &&
          BlueUnovaRoute10RivalsQA.rows(row)==BlueUnovaRoute10CherenBW1.party(:SNIVY)
        result=super
        $blue_route10_results<<result
        result
      end
    end)
    # Simulate only the refusal on the QA event, not on the serializable stock Bag.
    E.singleton_class.prepend(Module.new do
      def give_revives
        return false if $blue_refuse_route10_revives
        super
      end
    end)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    B::BADGES.each { |n| QA.require!(BlueRegions.award(state,"UNOVA",n),"missing regional badge antecedent #{n}") }
    flags=state.fetch("field_events")
    flags["UNOVA"]=["OPELUCID_JUNIPER_MASTER_BALL_PAID"]
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,{"UNOVA_BW1_CHOSEN_STARTER"=>"SNIVY"})
    before=$bag.quantity(:MAXREVIVE)
    QA.start_door(ANNEX)
    gate(3)
    QA.require!(QA.position==[4055,40,0],"antecedent badges skipped the rival")
    QA.step(2)
    face(2,[32,17])
    QA.require!($bag.quantity(:MAXREVIVE)==before,"Bianca granted revives before beating Cheren")
    weak=Pokemon.new(:MAGIKARP,2)
    weak.hp=1
    weak.moves.replace([Pokemon::Move.new(:SPLASH)])
    $player.party.replace([weak])
    face(1,[29,17])
    QA.require!($blue_route10_results==[2] && !flags["UNOVA"].include?(E::WON),"loss advanced late rival")
    good=Pokemon.new(:MEWTWO,96)
    good.moves.replace([Pokemon::Move.new(:AURASPHERE)])
    good.hp=good.totalhp-1
    $player.party.replace([good])
    face(1,[29,17])
    QA.require!($blue_route10_results==[2,1] && good.hp==good.totalhp && flags["UNOVA"].include?(E::WON),"wrong win or party not healed")
    $blue_refuse_route10_revives=true
    face(2,[32,17])
    QA.require!(!flags["UNOVA"].include?(E::PAID) && $bag.quantity(:MAXREVIVE)==before,"full bag still marked the reward")
    $blue_refuse_route10_revives=false
    face(2,[32,17])
    face(2,[32,17])
    face(1,[29,17])
    QA.require!($blue_route10_results==[2,1] && $bag.quantity(:MAXREVIVE)==before+3 &&
      flags["UNOVA"]==["OPELUCID_JUNIPER_MASTER_BALL_PAID",E::WON,E::PAID] &&
      (Dir.children(saves)-["Auto 1.rxdata"]).empty?,
      "reward, badge boundary or scratch save not isolated")
    expected=flags.fetch("UNOVA").dup
    entry=QA.cross(scene,ANNEX)
    B::ROWS.each_with_index do |row,i|
      gate(4+i,[54,row+1])
      expected<<B::MARKS.fetch(i)
      QA.require!(flags["UNOVA"]==expected,"badge stamp #{i+1} not earned from the same regional state")
      QA.path_to([54,row-1]).each { |d| QA.step(d) }
    end
    route=[entry,QA.cross(scene,CAVE)]
    [0,2,4].each { |i| route<<QA.cross(scene,STEPS.fetch(i)) }
    route<<QA.cross(scene,LEAGUE)
    expected<<"VICTORY_ROAD_LAST_STAIR_CLEARED"
    QA.path_to([19,6]).each { |d| QA.step(d) }
    QA.require!(QA.position==[4045,19,6] && flags["UNOVA"]==expected &&
      [2,4,6,8].none? { |d| $game_map.passableStrict?(19,5,d) },"opened an Elite room or missed the real ascent")
    route<<QA.cross(scene,LEAGUE_BACK)
    [5,3,1].each { |i| route<<QA.cross(scene,STEPS.fetch(i)) }
    route<<QA.cross(scene,CAVE_OUT)
    QA.require!(B::ROWS.all? { |y| $game_map.data[54,y,1]==0 },
      "return from Victory Road did not rehydrate the proven badge gate tiles")
    route<<QA.cross(scene,RETURN)
    QA.require!(route.size==12 && route.all? { |r| r.fetch("steps")>0 } && QA.position==[4055,40,1] &&
      $PokemonGlobal.blue_regions.equal?(state) && flags["UNOVA"]==expected &&
      (Dir.children(saves)-["Auto 1.rxdata"]).empty?,"the Unova route lost state or failed to return")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n3:2:1|3|8:12|1|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaRoute10RivalsQANoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaRoute10RivalsQANoModal)
  PluginManager.runPlugins
  BlueUnovaRoute10RivalsQAProof.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
