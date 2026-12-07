module BlueUnovaFirstEliteFightQA
  A=BlueUnovaFirstEliteAttempt
  LIST=A::MEMBERS
  TYPES=LIST.to_h { |name| [name,("UNOVA_QA_KANTO_"+name).to_sym] }.freeze
  POS=[[12,7],[34,7],[56,8],[56,34]].freeze
  def self.team(name)
    trainer=NPCTrainer.new(name,TYPES.fetch(name))
    rows=BlueUnovaFirstEliteBW1::ROSTERS.fetch(name.downcase.to_sym)
    trainer.party.replace(rows.map do |species,level,gender,ability,item,moves|
      mon=Pokemon.new(species,level)
      mon.gender=gender unless gender==2
      mon.ability=ability
      mon.item=item if item
      mon.moves.replace(moves.map { |p| Pokemon::Move.new(p) })
      mon
    end)
    trainer
  end
  def self.rows(t)
    t.party.map { |p| [p.species,p.level,p.gender,p.ability_id,p.item_id,p.moves.map(&:id)] }
  end
  HANDOFF="UNOVA_FIRST_ELITE_FOUR_WINS_RECORDED".freeze
  def self.handoff
    return false if $DEBUG || !$game_map || $game_map.map_id!=4022 || !$game_player ||
      [$game_player.x,$game_player.y]!=[30,38]
    state=BlueUnovaFennelCut.regional_state
    return false unless A.completed?(state)
    flags=state.fetch("field_events")
    past=flags.fetch("UNOVA",[])
    return false if past.include?(HANDOFF)
    flags["UNOVA"]=past+[HANDOFF]
    true
  end
  def self.play(name)
    i=LIST.index(name)
    return false unless i && !@busy && !$DEBUG && $game_map && $game_map.map_id==4022 &&
      $game_player && [$game_player.x,$game_player.y]==POS[i] && $game_player.direction==8 &&
      $player && $player.able_pokemon_count>0
    state=BlueUnovaFennelCut.regional_state
    return false unless A.available?(state,name)
    @busy=true
    begin
      setBattleRule("single","canlose","nomoney")
      decision=TrainerBattle.start_core(team(name))
      return A.record(state,name,:win) if decision==1
      A.record(state,name,:defeat) if decision==2
      false
    ensure
      @busy=false
    end
  end
end

module BlueUnovaFirstEliteHallQA
  QA=BlueMapIDComposedQA
  A=BlueUnovaFirstEliteAttempt
  ENTRY={"source"=>4045,"event"=>1,"threshold"=>[19,5],"destination"=>4022,"arrival"=>[30,52]}.freeze
  EXIT={"source"=>4022,"event"=>1,"threshold"=>[30,54],"destination"=>4045,"arrival"=>[19,6]}.freeze
  PATHS=[
    [[24,39],[7,17],[6,18],[24,40]],[[28,39],[26,18],[25,19],[28,40]],
    [[32,39],[48,19],[47,20],[32,40]],[[36,39],[48,46],[47,47],[36,40]]
  ].each_with_index.map { |(inpt,a,outpt,b),i|
    [
      {"source"=>4022,"event"=>2+i,"threshold"=>inpt,"destination"=>4022,"arrival"=>a},
      {"source"=>4022,"event"=>6+i,"threshold"=>outpt,"destination"=>4022,"arrival"=>b},
    ]
  }.freeze
  def self.enter?
    return false if $DEBUG || QA.position!=[4045,19,5]
    state=BlueUnovaFennelCut.regional_state
    return false unless state
    ready=state.fetch("field_events").fetch("UNOVA",[]).include?("VICTORY_ROAD_LAST_STAIR_CLEARED")
    A.open(state,BlueRegions.local_achievements(state,"UNOVA"),ready)
  end
  def self.leave
    return false if QA.position!=[4022,30,54]
    A.clear(BlueUnovaFennelCut.regional_state)
  end
end

module BlueUnovaFirstEliteHallQAProof
  QA=BlueMapIDComposedQA
  E=BlueUnovaFirstEliteHallQA
  A=BlueUnovaFirstEliteAttempt
  def self.closed
    QA.start_door(E::ENTRY)
    it=QA.start_interpreter(1)
    max=System.uptime+4
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<max,"unearned League entry opened")
      Graphics.update if it.running?
    end
    QA.require!(QA.position==[4045,19,5],"closed hall moved the player")
    QA.step(2)
  end
  F=BlueUnovaFirstEliteFightQA
  TOOLS=[:SHADOWBALL,:AURASPHERE,:SHADOWBALL,:PSYCHIC].freeze
  def self.challenge(index,win)
    if win
      p=Pokemon.new(:MEWTWO,96)
      p.moves.replace([Pokemon::Move.new(TOOLS.fetch(index))])
    else
      p=Pokemon.new(:MAGIKARP,2)
      p.hp=1
      p.moves.replace([Pokemon::Move.new(:SPLASH)])
    end
    $player.party.replace([p])
    face(index)
  end
  def self.face(index)
    QA.path_to(F::POS.fetch(index)).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    event_id=10+index
    QA.require!($game_map.events.fetch(event_id).starting,"Elite actor not reachable")
    it=QA.start_interpreter(event_id)
    deadline=System.uptime+120
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"Elite battle stalled or changed rooms")
      Graphics.update if it.running?
    end
  end
  EMBLEM={"source"=>4022,"event"=>14,"threshold"=>[30,38]}.freeze
  def self.emblem
    QA.start_door(EMBLEM)
    it=QA.start_interpreter(14)
    deadline=System.uptime+5
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"four-win checkpoint opened a portal")
      Graphics.update if it.running?
    end
    QA.step(2)
  end
  def self.setup_battles
    F::LIST.each_with_index do |name,index|
      GameData::TrainerType.register({id:F::TYPES.fetch(name),real_name:name.capitalize,gender:(index.even? ? 1 : 0),base_money:0,skill_level:32})
      QA.require!(F.rows(F.team(name))==BlueUnovaFirstEliteBW1::ROSTERS.fetch(name.downcase.to_sym),"exact first BW1 roster did not compile")
    end
    kind=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbDisplayConfirmMessage(*); false; end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "first Elite battle guard" if @rounds>21
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new { define_method(:create_battle_scene) {kind.new} })
    $first_elite_results=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        trainer=args.fetch(0)
        expected=BlueUnovaFirstEliteBW1::ROSTERS.fetch(trainer.name.downcase.to_sym)
        raise "battle roster outside first Elite" unless BlueUnovaFirstEliteFightQA.rows(trainer)==expected
        decision=super
        $first_elite_results<<[trainer.name,decision]
        decision
      end
    end)
  end
  def self.prove(profile)
    save_path=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(save_path),"scratch profile already used")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,save_path.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-elite-first-hall-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-elite-first-hall-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4022,4045].all? { |id| infos.key?(id) } && ![4040,4055,4074].any? { |m| infos.key?(m) },
      "narrow hall fixture must not include the Castle, Victory Road or other maps")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4045,19,26]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    s=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=s
    A::BADGES.first(7).each { |b| QA.require!(BlueRegions.award(s,"UNOVA",b),"missing first seven badge antecedents") }
    marks=s.fetch("field_events")
    marks["UNOVA"]=["VICTORY_ROAD_LAST_STAIR_CLEARED"]
    closed
    QA.require!(BlueRegions.award(s,"UNOVA","LEGEND"),"couldn't prepare eighth badge")
    marks["UNOVA"]=[]
    closed
    marks["UNOVA"]=["VICTORY_ROAD_LAST_STAIR_CLEARED"]
    before=Marshal.dump(s)
    setup_battles
    trip=[]
    complete_orders=[[2,0,3,1],[1,3,0,2]]
    wanted=[]
    complete_orders.each_with_index do |order,attempt|
      trip<<QA.cross(scene,E::ENTRY)
      won=[]
      emblem
      QA.require!(!marks["UNOVA"].include?(F::HANDOFF),"empty attempt got the four-win marker")
      order.each_with_index do |index,at|
        incoming,outgoing=E::PATHS.fetch(index)
        trip<<QA.cross(scene,incoming)
        challenge(index,true)
        name=F::LIST.fetch(index)
        wanted<<[name,1]
        won<<name
        face(index)
        QA.require!($first_elite_results==wanted && A.current(s).fetch("wins")==won &&
          A.completed?(s)==(at==3),"first Elite order, count or duplicate decision wrong")
        trip<<QA.cross(scene,outgoing)
      end
      if attempt==1
        emblem
        emblem
        QA.require!(marks["UNOVA"].count(F::HANDOFF)==1,"missing or duplicate four-win field checkpoint")
      end
      trip<<QA.cross(scene,E::EXIT)
      expected=Marshal.load(before)
      expected.fetch("field_events").fetch("UNOVA")<<F::HANDOFF if attempt==1
      QA.require!(s==expected && A.current(s).nil?,"a first attempt changed unrelated state or failed to clear")
      next unless attempt==0
      trip<<QA.cross(scene,E::ENTRY)
      incoming,outgoing=E::PATHS.fetch(3)
      trip<<QA.cross(scene,incoming)
      challenge(3,false)
      wanted<<[F::LIST.fetch(3),2]
      QA.require!($first_elite_results==wanted && A.current(s).nil? && !A.completed?(s),
        "a lost attempt preserved a win or advanced the League")
      trip<<QA.cross(scene,outgoing)
      trip<<QA.cross(scene,E::EXIT)
      QA.require!(Marshal.dump(s)==before,"loss/exit did not restore the exact regional baseline")
    end
    QA.require!(trip.length==24 && trip.all? { |row| row.fetch("steps")>0 } && QA.position==[4045,19,6] &&
      $first_elite_results==wanted && (Dir.children(save_path)-["Auto 1.rxdata"]).empty?,
      "a first-run return failed or touched a non-disposable slot")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n4:4:1|24|"+Dir.children(save_path).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaFirstEliteHallQANoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaFirstEliteHallQANoModal)
  PluginManager.runPlugins
  BlueUnovaFirstEliteHallQAProof.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
