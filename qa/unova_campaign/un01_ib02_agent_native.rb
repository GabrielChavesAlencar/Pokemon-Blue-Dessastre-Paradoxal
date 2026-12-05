# QA only: drive the actual regional events on the authenticated Unova overlay.
module BlueUnovaIB02QA
  W = BlueMapIDComposedQA
  TURNS = {2=>:turn_down,4=>:turn_left,6=>:turn_right,8=>:turn_up}.freeze

  def self.qa_index?(index)
    index.is_a?(Hash) && index.keys.sort==@ids && index.size==992 &&
      index[4078]&.parent_id==4002 && index[4047]&.parent_id==4005 &&
      [4018,4040,4066,4067].none? { |id| index.key?(id) } &&
      pbRgssExists?("Data/Map4078.rxdata") && pbRgssExists?("Data/Map4047.rxdata")
  end

  module Replies
    def pbMessage(line, options=nil, *_args)
      BlueUnovaIB02QA.replies(line,options)
    end

    def pbConfirmMessage(_line,*_args)
      true
    end
  end

  def self.replies(line,options)
    raise line.to_s if line.to_s.include?("Viagem cancelada")
    return nil unless options.is_a?(Array)
    keys=BlueRegions.circuit+["HISUI"]
    i=keys.index(@destination)
    W.require!(i && options.size==keys.size+2 &&
               options[i]==_INTL("{1} (viajar)",BlueRegions.info(@destination)["name"]),
               "the physical agent did not offer #{@destination}: #{options.inspect}")
    @choices+=1
    i
  end

  def self.marker(step)
    File.binwrite(File.join(@profile,"stage.txt"),step)
  end

  def self.npc
    agents=$game_map.events.values.select do |e|
      e.trigger==0 && Array(e.list).any? do |cmd|
        cmd.code==355 && cmd.parameters[0].to_s=="BlueRegionTravel.agent(true)"
      end
    end
    unless agents.size==1
      recognized=$game_map.events.values.filter_map do |event|
        next unless event.name.to_s.match?(/agente/i) ||
                    Array(event.list).any? { |c| c.code==355 && c.parameters[0].to_s.include?("BlueRegionTravel") }
        [event.id,event.name,event.trigger,event.x,event.y]
      end
      raise "wrong physical agent count on #{$game_map.map_id}: #{agents.size}; " +
            "region=#{BlueRegions.snapshot&.fetch('current',nil)} expected=#{BlueRegionTravel.agent_map_id(BlueRegions.snapshot&.fetch('current',nil))} " +
            "candidate_events=#{recognized.inspect}"
    end
    agents.fetch(0)
  end

  def self.pump_field
    Graphics.update
    Input.update
    $scene.update
  end

  def self.settle_field
    map=$game_map.map_id
    quiet=0
    limit=System.uptime+10
    while quiet<4
      pump_field
      W.require!($game_map.map_id==map && $scene.is_a?(Scene_Map),"pending event left the test town")
      busy=$game_player.moving? || $game_temp.player_transferring || pbMapInterpreterRunning? ||
           $game_map.events.values.any?(&:starting)
      quiet=busy ? 0 : quiet+1
      W.require!(System.uptime<limit,"native entry events did not settle before NPC action")
    end
  end

  def self.trip(key, arrival)
    @destination=key
    settle_field
    agent=npc
    choices=[]
    [2,4,6,8].each do |dir|
      dx,dy=W::DIRECTIONS.fetch(dir)
      target=[agent.x-dx,agent.y-dy]
      next unless $game_map.valid?(*target)
      next if $game_map.events.values.any? { |e| [e.x,e.y]==target }
      begin
        choices << [W.path_to(target),dir]
      rescue RuntimeError => e
        raise unless e.message.start_with?("Sem caminho no motor")
      end
    end
    steps,face=choices.reject { |path,_dir| path.empty? }.min_by { |path,_dir| path.length } ||
               choices.min_by { |path,_dir| path.length }
    W.require!(!steps.nil?,"no passable approach to physical agent")
    steps.each { |dir| W.step(dir) }
    settle_field
    $game_player.send(TURNS.fetch(face))
    start=W.position
    W.require!($game_player.check_event_trigger_there([0]) && agent.starting,
               "native action did not select the physical travel NPC")
    seen=0
    origin=start.first
    trace=TracePoint.new(:call) do |call|
      next unless call.self.equal?(BlueRegionTravel) && call.method_id==:agent
      ip=pbMapInterpreter
      W.require!(call.binding.local_variable_get(:from_npc) && $game_map.map_id==origin &&
                 ip.instance_variable_get(:@event_id)==agent.id,
                 "travel did not run inside the selected native NPC event")
      seen+=1
    end
    limit=System.uptime+25
    trace.enable do
      until seen==1 && W.position[0]==arrival && !pbMapInterpreterRunning?
        pump_field
        W.require!(System.uptime<limit,
                   "native dispatcher did not finish the requested trip: seen=#{seen}, position=#{W.position.inspect}, " +
                   "interpreter_event=#{pbMapInterpreter.instance_variable_get(:@event_id).inspect}, " +
                   "pending=#{$game_map.events.values.select(&:starting).map(&:id).inspect}")
      end
    end
    W.require!(W.position[0]==arrival && BlueRegions.snapshot["current"]==key &&
               !$game_temp.player_transferring,"wrong arrival at #{W.position.inspect}")
    [steps.length,start]
  ensure
    @destination=nil
  end

  module StarterAnswer
    def pbMessage(line,options,*_args)
      BlueUnovaIB02QA.choose_starter(line,options)
    end
  end

  def self.choose_starter(line,options)
    ready=BlueUnovaStarterGift::OPTIONS.map { |key| GameData::Species.get(key).name }+["Voltar"]
    W.require!(line==BlueUnovaStarterGift::LINE && options==ready && @starter_choices.zero?,
               "unexpected or repeated native starter menu")
    @starter_choices+=1
    BlueUnovaStarterGift::OPTIONS.index(@starter)
  end

  def self.walk_door(edges,from,to)
    settle_field
    door=edges.fetch([from,to])
    steps=W.start_door(door)
    limit=System.uptime+15
    until $game_map.map_id==to && !$game_temp.player_transferring && !pbMapInterpreterRunning?
      pump_field
      W.require!(System.uptime<limit && [from,to].include?($game_map.map_id),
                 "the verified door did not lead from #{from} to #{to}")
    end
    W.require!(W.position==[to,*door.fetch("arrival")] && steps>0,"on-foot prologue arrival changed")
    @prologue_door_steps<<steps
  end

  def self.use_actor(handler,approach,map,seconds=14,&before_play)
    settle_field
    W.require!($game_map.map_id==map,"story action on the wrong map")
    actor=$game_map.events.values.find do |event|
      event.trigger==0 && Array(event.list).any? do |cmd|
        cmd.code==355 && cmd.parameters[0].to_s=="#{handler.name}.play"
      end
    end
    W.require!(actor && [actor.x,actor.y]==[approach.first,approach.last-1],
               "native BW1 actor missing: #{handler.name}")
    W.path_to(approach).each { |dir| W.step(dir) }
    $game_player.turn_up
    W.require!($game_player.check_event_trigger_there([0]) && actor.starting,
               "native interaction did not schedule #{handler.name}")
    finish_story_event(handler,actor,map,seconds,&before_play)
  end

  def self.use_story_cue(handler,tile,map,seconds=14)
    settle_field
    W.require!($game_map.map_id==map,"story cue on the wrong map")
    actor=$game_map.events.values.find do |event|
      event.trigger==1 && [event.x,event.y]==tile && Array(event.list).any? do |cmd|
        cmd.code==355 && cmd.parameters[0].to_s=="#{handler.name}.play"
      end
    end
    W.require!(actor,"native story cue missing: #{handler.name}")
    W.start_door({"source"=>map,"event"=>actor.id,"threshold"=>tile})
    finish_story_event(handler,actor,map,seconds)
  end

  def self.finish_story_event(handler,actor,map,seconds,&before_play)
    calls=0
    limit=System.uptime+seconds
    trace=TracePoint.new(:call) do |call|
      next unless call.self.equal?(handler) && call.method_id==:play
      W.require!(pbMapInterpreter.instance_variable_get(:@event_id)==actor.id,
                 "story action did not run inside its native event")
      before_play.call if calls.zero? && before_play
      calls+=1
    end
    trace.enable do
      until calls==1 && !pbMapInterpreterRunning?
        pump_field
        W.require!(System.uptime<limit && $game_map.map_id==map,"#{handler.name} did not finish on its own map")
      end
    end
  end

  class RivalScene < Battle::Scene
    def pbDisplayMessage(*); end
    def pbDisplayPausedMessage(*); end
    def pbDisplayBriefMessage(*); end
    def pbCommandMenu(*); 0; end
    def pbFightMenu(*)
      raise "native battle refused the selected move" unless block_given? && yield(0)
    end
    def pbChooseTarget(*); 1; end
    def pbPartyScreen(idxBattler,canCancel=false,*args,&choice)
      return super unless BlueUnovaIB02QA.cheren_forced_switch?
      battle=@battle
      raise "unexpected forced switch prompt" unless choice && !canCancel &&
        battle.battlers[idxBattler].fainted? && battle.pbParty(0).map(&:fainted?)==[true,false]
      raise "native engine rejected the healthy replacement" unless choice.call(1,nil)
      BlueUnovaIB02QA.record_cheren_switch
      1
    end
    def pbLevelUp(*args)
      @unova_qa_level_popup=true
      super
    ensure
      @unova_qa_level_popup=false
    end
    def pbTopRightWindow(*args,&block)
      return super unless @unova_qa_level_popup
      BlueUnovaIB02QA.with_level_popup { super }
    end
    def pbStartBattle(battle)
      BlueUnovaIB02QA.check_native_roster(battle.pbParty(1))
      super
    end
  end

  module NativeStatsInput
    def trigger?(key,*args)
      return true if BlueUnovaIB02QA.acknowledge_level_popup?(key)
      super
    end
  end

  def self.with_level_popup
    prior=@level_popup
    @level_popup=true
    yield
  ensure
    @level_popup=prior
  end

  def self.acknowledge_level_popup?(key)
    return false unless @level_popup && key==Input::USE
    @stat_confirmations+=1
    trace_line("native level stats window acknowledged #{@challenger}")
    true
  end

  module RivalSceneFactory
    def create_battle_scene
      BlueUnovaIB02QA::RivalScene.new
    end
  end

  module RivalResults
    def start_core(*args)
      BlueUnovaIB02QA.check_native_challenger(args)
      result=BlueUnovaIB02QA.trace_rival_flow { super }
      BlueUnovaIB02QA.record_rival_result(result)
      result
    rescue StandardError => error
      profile=ENV.fetch("BLUE_MAPID_PROFILE")
      File.open(File.join(profile,"stage.txt"),"ab") do |log|
        log.write("\nRIVAL_NATIVE_CAUSE: "+error.full_message)
      end
      raise
    end
  end

  STARTER_RIVALS={
    :SNIVY=>[:OSHAWOTT,:TEPIG,[:TACKLE,:TAILWHIP,:WATERGUN]],
    :TEPIG=>[:SNIVY,:OSHAWOTT,[:TACKLE,:LEER,:VINEWHIP]],
    :OSHAWOTT=>[:TEPIG,:SNIVY,[:TACKLE,:TAILWHIP,:EMBER]]
  }.freeze

  def self.rival_expectations
    bianca,cheren,_moves=STARTER_RIVALS.fetch(@starter)
    {"Bianca"=>[:UNOVAIAN_B1W1_BIANCA,bianca,5],
     "Cheren"=>[:UNOVAIAN_B1W1_CHEREN,cheren,5],
     "N"=>[:KANTOIAN_FRLG_RUIN_MANIAC,:PURRLOIN,7]}
  end

  def self.trace_line(line)
    File.open(File.join(@profile,"stage.txt"),"ab") { |log| log.write("\n"+line.to_s) }
  end

  WATCHED_RIVAL_METHODS=%i[pbStartBattle pbStartBattleCore pbEndBattle pbBattleLoop pbCommandPhase
    pbCommandMenu pbFightMenu pbChooseTarget pbRegisterMove pbAttackPhase pbEndOfRoundPhase
    pbAnimation pbCommonAnimation pbHitAndHPLossAnimation pbGainExp pbGainExpOne pbLevelUp
    pbDisplayLevelUp pbLearnMove pbEvolution pbEvolutionScene pbDisplayConfirmMessage
    pbDisplayPausedMessage pbDisplayBriefMessage pbDisplayMessage pbMessage pbMessageDisplay
    pbShowCommands pbMessageWaitForInput pbWaitForInput pbPartyScreen pbChoosePokemon
    pbSwitchInBetween pbSwitch pbReplace pbVictory pbShowOpponent pbHideOpponent].to_h { |m| [m,true] }.freeze

  def self.trace_rival_flow
    return yield unless @challenger=="Cheren"
    limit=System.uptime+105
    frames=0
    finished_xp=false
    tail_count=0
    tail=File.join(@profile,"cheren-tail.txt")
    main=Thread.current
    watch=Thread.new do
      4.times do
        sleep 20
        stack=Array(main.backtrace).first(26).join("\n")
        File.binwrite(File.join(@profile,"cheren-watch.txt"),stack)
      end
    end
    trace=TracePoint.new(:call,:return,:c_call) do |event|
      next unless Thread.current.equal?(main)
      method=event.method_id
      if event.event==:return && method==:pbGainExp &&
         event.defined_class.to_s=="BluePartyExperience::NativeExpAll"
        finished_xp=true
      elsif finished_xp && event.event!=:return && tail_count<110
        tail_count+=1
        File.open(tail,"ab") do |file|
          file.puts("#{event.event} #{event.defined_class}##{method} #{event.path}:#{event.lineno}")
        end
      end
      if WATCHED_RIVAL_METHODS[method]
        trace_line("Cheren engine #{event.event}: #{event.defined_class}##{method}")
      elsif method==:update && event.event!=:return && event.self.equal?(Graphics)
        frames+=1
        if frames%100==0 && System.uptime>limit
          raise "Cheren engine exceeded its UI input budget"
        end
      end
    end
    answer=nil
    trace.enable { answer=yield }
    answer
  ensure
    watch.kill if watch
  end

  def self.check_native_challenger(args)
    trace_line("native battle entered #{@challenger}")
    foe=args.first
    if BlueUnovaOriginalPlaceholders::PORTRAITS.key?(foe.trainer_type)
      stem=BlueUnovaOriginalPlaceholders::PORTRAITS.fetch(foe.trainer_type)
      path=GameData::TrainerType.front_sprite_filename(foe.trainer_type)
      W.require!(path && File.basename(path,".png")==stem,"native placeholder portrait mismatch")
      @verified_portraits[foe.trainer_type]=stem
    end
    if @challenger=="Bianca Rota 2"
      authored=foe.party.map { |pkmn| [pkmn.species,pkmn.level,pkmn.moves.map(&:id)] }
      W.require!(args.size==1 && foe.name=="Bianca" && foe.trainer_type==BlueUnovaRoute2Bianca::TYPE &&
                 foe.base_money.zero? && foe.clone.base_money.zero? && $game_map.map_id==4047 &&
                 authored==[[:LILLIPUP,6,[:LEER,:TACKLE,:ODORSLEUTH]],
                            [STARTER_RIVALS.fetch(@starter)[0],7,STARTER_RIVALS.fetch(@starter)[2]]] && foe.items==[:POTION] &&
                 BlueCampaign.trainer_level(foe)==7,"wrong authored or scaled Route 2 Bianca team")
      return
    end
    W.require!(@challenger && args.size==1 && foe.name==@challenger &&
               foe.trainer_type==rival_expectations.fetch(@challenger).first &&
               foe.base_money==0 && foe.clone.base_money==0,"unexpected real BW1 challenger or prize")
    _type,expected,level=rival_expectations.fetch(@challenger)
    W.require!(foe.party.map { |pkmn| [pkmn.species,pkmn.level] }==[[expected,level]] &&
               BlueCampaign.trainer_level(foe)==level,
               "wrong authored roster or shared scaling: #{foe.party.map { |p| [p.species,p.level] }.inspect}, actual scaled level #{BlueCampaign.trainer_level(foe)}")
    if @challenger=="Cheren"
      W.require!($player.party.all? { |pkmn| pkmn.hp==pkmn.totalhp && pkmn.status==:NONE },
                 "Cheren did not heal before the engine started the battle")
      @cheren_healed=true
    end
  end

  def self.check_native_roster(party)
    team=party.map { |pkmn| [pkmn.species,pkmn.level] }
    trace_line("native roster #{@challenger}: #{team.inspect}")
    if @challenger=="Bianca Rota 2"
      W.require!(team==[[:LILLIPUP,7],[STARTER_RIVALS.fetch(@starter)[0],7]],"native Route 2 Bianca roster #{team.inspect}")
      @route2_bianca_rosters+=1
      return
    end
    W.require!(team==[rival_expectations.fetch(@challenger).last(2)],"unexpected real BW1 rival roster #{team.inspect}")
    if @challenger=="N"
      mon=party.first
      W.require!(mon.moves.map(&:id)==BlueUnovaFirstN::MOVES && mon.gender==0,
                 "integrated N moves/gender changed: #{mon.moves.map(&:id).inspect}, gender=#{mon.gender}")
    end
    @rosters+=1
  end

  def self.record_rival_result(result)
    trace_line("native result #{@challenger}: #{result}")
    @rival_results<<[@challenger,result]
  end

  def self.observe_story_line(handler,line)
    @story_lines[handler]<<line
  end

  def self.cheren_forced_switch?
    @challenger=="Cheren" && @cheren_loss_arm
  end

  def self.record_cheren_switch
    @cheren_switches+=1
  end

  def self.setup_rival_drivers
    @cheren_switches=0
    @cheren_loss_arm=false
    @story_lines=Hash.new { |hash,key| hash[key]=[] }
    @rival_results=[]
    @route2_bianca_rosters=0
    @verified_portraits={}
    @rosters=0
    @cheren_healed=false
    @stat_confirmations=0
    @capture_demos=0
    @capture_throws=0
    BlueUnovaCaptureDemo::Scene.prepend(DemoSceneAnswers)
    BlueUnovaCaptureDemo.singleton_class.prepend(WatchCaptureDemo)
    Input.singleton_class.prepend(NativeStatsInput)
    BattleCreationHelperMethods.singleton_class.prepend(RivalSceneFactory)
    TrainerBattle.singleton_class.prepend(RivalResults)
    [BlueUnovaFirstBianca,BlueUnovaFirstCheren,BlueUnovaMomXtransceiver,BlueUnovaBiancaScene,
     BlueUnovaJuniperLab,BlueUnovaTownMap,BlueUnovaRoute1Entry,BlueUnovaRouteGroup,
     BlueUnovaCaptureTutorial,BlueUnovaAccumulaCenter,BlueUnovaPlasmaSpeech,
     BlueUnovaFirstN,BlueUnovaRoute2Shoes,BlueUnovaRoute2Bianca].each do |handler|
      handler.define_singleton_method(:pbMessage) { |line| BlueUnovaIB02QA.observe_story_line(self,line) }
    end
  end

  def self.verify_route_still_locked(edges)
    settle_field
    door=edges.fetch([4002,4004])
    steps=W.start_door(door)
    calls=0
    limit=System.uptime+14
    trace=TracePoint.new(:call) do |event|
      next unless event.self.equal?(BlueUnovaRoute1Entry) && event.method_id==:block
      W.require!(pbMapInterpreter.instance_variable_get(:@event_id)==door.fetch("event"),
                 "wrong early Route 1 event")
      calls+=1
    end
    trace.enable do
      until calls==1 && !pbMapInterpreterRunning?
        pump_field
        W.require!(System.uptime<limit && $game_map.map_id==4002 &&
                   !$game_temp.player_transferring,"Route 1 opened before the Town Map")
      end
    end
    W.require!(steps>0 && @story_lines[BlueUnovaRoute1Entry]==[BlueUnovaRoute1Entry::LINE],
               "no native blocked Route 1 proof")
  end

  module DemoSceneAnswers
    def pbDisplayMessage(*); end
    def pbDisplayPausedMessage(*); end
    def pbDisplayBriefMessage(*); end
    def pbThrow(*args)
      value=super
      BlueUnovaIB02QA.record_demo_throw(throw_animated)
      value
    end
    def pbThrowSuccess(*args)
      value=super
      BlueUnovaIB02QA.trace_line("native demo success animation flag=#{success_animated.inspect}")
      value
    end
  end

  module WatchCaptureDemo
    def run
      before=[$player,$PokemonStorage,$bag,$stats,$PokemonGlobal]
      identities=before.map(&:object_id)
      contents=Marshal.dump(before)
      trace=TracePoint.new(:call,:return) do |event|
        next unless event.self.is_a?(Battle)
        case event.method_id
        when :pbThrowPokeBall
          if event.event==:return
            battle=event.self
            caught=Array(battle.instance_variable_get(:@caughtPokemon)).map { |mon| [mon.species,mon.level] }
            BlueUnovaIB02QA.trace_line("native demo throw returned from #{event.defined_class}: decision=#{battle.decision} caught=#{caught.inspect}")
          end
        when :pbCaptureCalc
          if event.event==:return
            battler=event.binding.local_variables.filter_map do |name|
              value=event.binding.local_variable_get(name)
              value if value.is_a?(Battle::Battler)
            end.first
            state=battler ? " specimen=#{battler.pokemon.species} hp=#{battler.hp} status=#{battler.status}" : ""
            BlueUnovaIB02QA.trace_line("native demo capture calculation: #{event.return_value.inspect}#{state}")
          end
        end
      end
      result=nil
      trace.enable { result=super }
      after=[$player,$PokemonStorage,$bag,$stats,$PokemonGlobal]
      raise "native capture demo changed original save state" unless identities==after.map(&:object_id) &&
                                                                    contents==Marshal.dump(after)
      BlueUnovaIB02QA.record_demo(result)
      result
    end
  end

  def self.record_demo_throw(throw_animated)
    W.require!(throw_animated,"native Poké Ball throw did not animate")
    @capture_throws+=1
    trace_line("native demo animated throw #{@capture_throws}")
  end

  def self.record_demo(result)
    W.require!(@capture_throws.between?(1,BlueUnovaRoute1Demo::MAX_THROWS) && result==true,"native animated Patrat demonstration did not finish")
    @capture_demos+=1
  end

  def self.verify_route2_locked(edges)
    settle_field
    door=edges.fetch([4005,4047])
    walked=W.start_door(door)
    locked=0
    limit=System.uptime+15
    trace=TracePoint.new(:return) do |event|
      next unless event.self.equal?(BlueUnovaRoute2Passage) && event.method_id==:unlocked?
      W.require!(!event.return_value && pbMapInterpreter.instance_variable_get(:@event_id)==door.fetch("event"),
                 "Rota 2 opened before winning against N")
      locked+=1
    end
    trace.enable do
      until locked==1 && !pbMapInterpreterRunning?
        pump_field
        W.require!(System.uptime<limit && $game_map.map_id==4005 && !$game_temp.player_transferring,
                   "Rota 2 blocked or wrong route event")
      end
    end
    W.require!(walked>0,"did not walk to the Rota 2 threshold")
  end

  def self.prepare_profile
    @profile=File.realpath(ENV.fetch("BLUE_MAPID_PROFILE"))
    @saves=File.realpath(File.join(@profile,"saves"))
    @nonce=ENV.fetch("BLUE_MAPID_NONCE")
    W.require!(@nonce.match?(/\A[0-9a-f]{32}\z/) && Dir.empty?(@saves),"not a new scratch profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,@saves.freeze)
    marker("native engine boot after plugin compiler")
  end

  def self.check_story_catalog
    W.require!(GameData::Item.get(:XTRANSCEIVER).is_key_item? &&
               [:UNOVAIAN_B1W1_BIANCA,:UNOVAIAN_B1W1_CHEREN].all? { |t| GameData::TrainerType.exists?(t) },
               "BW1 trainer types or temporary key item missing")
  end

  def self.play
    saves,nonce=@saves,@nonce
    W.require!(Game_Map.ancestors.include?(BlueRegionTravel::DecadesTownAgent) &&
               Scene_Map.ancestors.include?(BlueRegionTravel::VisibleAgentsOnLoad),
               "native regional map/scene hooks were not installed at startup")
    cfg=load_data("Data/blue-unova-ib02-agent.cfg")
    @ids=cfg.fetch("ids")
    @starter=cfg.fetch("starter").to_sym
    W.require!(STARTER_RIVALS.key?(@starter),"unexpected starter in native QA config")
    W.require!(nonce==cfg.fetch("nonce") && qa_index?(load_data("Data/MapInfos.rxdata")),
               "runtime did not observe exact approved Unova IDs")
    marker("load only candidate BW1 handlers and temporary key item")
    prologue=load_data("Data/blue-mapid-un02-native-config.dat")
    W.require!(prologue.fetch("owner")=="unova-ib02" && prologue.fetch("edges").length==16 &&
               prologue.fetch("spawn")==[4000,8,6],"owned prologue config missing")
    load "Data/blue-unova-ib02-story.rb"
    BlueUnovaBedroomPrize.install
    BlueUnovaRoute1Demo.install
    BlueUnovaOriginalPlaceholders.install
    BlueUnovaOriginalPlaceholders.native_bitmap_checks
    BlueUnovaMomXtransceiver.load_overlay_item!
    check_story_catalog
    $data_system.start_map_id=9077
    $data_system.start_x=19
    $data_system.start_y=17
    Game.start_new
    W.require!(!$DEBUG && W.position==[9077,19,17] && BlueRegionTravel.installed?,
               "wrong clean native Decades origin")
    W.require!(BlueRegions.snapshot.values_at("initial","current")==["DECADES","DECADES"] &&
               Array(BlueRegions.snapshot["travel_history"]).empty?,
               "native New Game did not initialize the Decades traveller")
    # Seed only an ordinary anonymous party; all region initialization is native.
    $player.party.replace([Pokemon.new(:SQUIRTLE,5)])
    identity=$player.party.first.personalID
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    W.require!(BlueRegionTravel.unova_points.nil? &&
               BlueRegionTravel.destination(BlueRegions.snapshot,"UNOVA").nil? &&
               !BlueRegionTravel.travel("UNOVA",true),
               "old guard or out-of-NPC travel opened the candidate")
    marker("install exact Unova QA guard")
    load "Data/blue-unova-ib02-agent-guard.rb"
    points=BlueRegionTravel.unova_points
    W.require!(points && points.size==2 && points.all? { |p| p[0]==4002 } &&
               points[0].first(3)!=points[1].first(3),"native Nuvema's agent or arrival tile missing")
    BlueRegionTravel.singleton_class.prepend(Replies)
    @choices=0
    marker("walk to Decades agent, choose Unova")
    inbound,origin=trip("UNOVA",4002)
    W.require!(W.position==points.first.first(3) && npc.name=="Agente Regional Unova" &&
               $player.party.map(&:personalID)==[identity] && $player.badge_count.zero?,
               "initial Nuvema arrival, native courier or party differs")
    expected=[["DECADES","UNOVA",9077,4002]]
    W.require!(BlueRegions.snapshot.fetch("travel_history")==expected,"wrong inbound travel history")
    @prologue_door_steps=[]
    @starter_choices=0
    edges=prologue.fetch("edges").to_h { |door| [door.values_at("source","destination"),door] }
    canal=Marshal.dump($PokemonGlobal.blue_unova_opening_qa)
    W.require!(BlueUnovaBiancaScene.progress.nil? && $bag.quantity(:XTRANSCEIVER)==0 &&
               !$player.has_pokedex,"beginning already has BW1 flags or rewards")
    marker("reach the bedroom by the two doors from Nuvema")
    walk_door(edges,4002,4001)
    walk_door(edges,4001,4000)
    BlueUnovaStarterGift.singleton_class.prepend(StarterAnswer)
    marker("select #{@starter} through the original gift actor")
    use_actor(BlueUnovaStarterGift,BlueUnovaStarterGift::APPROACH,4000)
    flags={BlueUnovaStarterGift::DONE=>true,BlueUnovaStarterGift::SPECIES_KEY=>@starter.to_s}
    chosen=$player.party.find { |pkmn| pkmn.species==@starter }
    W.require!(chosen && chosen.level==5 && @starter_choices==1 &&
               BlueUnovaBiancaScene.progress==flags && $player.party.length==2,
               "gift must grant the chosen level-5 starter with native flags")
    party_ids=[identity,chosen.personalID]
    setup_rival_drivers
    money=$player.money
    # Normal integrated scaling is 70% of the highest party level. A level-8
    # fixture gives the authored level 5 in the actual engine too, without
    # disabling scaling, touching the actual gift, or injecting story flags.
    control=$player.party.first
    control.level=8
    control.iv.each_key { |stat| control.iv[stat]=31 }
    control.calc_stats
    control.moves.replace([Pokemon::Move.new(:EARTHQUAKE)])
    control.heal
    marker("Cheren stays blocked until Bianca; then two real BW1 rival battles")
    use_actor(BlueUnovaFirstCheren,BlueUnovaFirstCheren::APPROACH,4000)
    W.require!(@rival_results.empty? && @story_lines[BlueUnovaFirstCheren].empty? &&
               BlueUnovaBiancaScene.progress==flags,"Cheren challenged before Bianca")
    marker("actual Bianca loss in bedroom must still advance")
    @challenger="Bianca"
    use_actor(BlueUnovaFirstBianca,BlueUnovaFirstBianca::APPROACH,4000,110) do
      control,other=$player.party
      control.hp=1
      control.moves.replace([Pokemon::Move.new(:SPLASH)])
      other.hp=0
    end
    flags[BlueUnovaFirstBianca::DONE]=true
    W.require!(@rival_results==[["Bianca",2]] && BlueUnovaBiancaScene.progress==flags &&
               $player.money==money && $bag.quantity(:XTRANSCEIVER)==0,
               "Bianca's real loss did not advance the sequence exactly once")
    @challenger=nil
    use_actor(BlueUnovaFirstBianca,BlueUnovaFirstBianca::APPROACH,4000)
    W.require!(@rival_results==[["Bianca",2]] && @story_lines[BlueUnovaFirstBianca].size==1 &&
               BlueUnovaBiancaScene.progress==flags,
               "a loss in the bedroom allowed an unintended Bianca rematch")
    marker("actual Cheren heal and battle in bedroom")
    @challenger="Cheren"
    # Restrict only the QA party's moves. Cheren's untouched native heal and
    # the engine's attacks/fainting decide the outcome, including replacement.
    prepared_moves=$player.party.map { |pkmn| pkmn.moves.dup }
    @cheren_loss_arm=true
    use_actor(BlueUnovaFirstCheren,BlueUnovaFirstCheren::APPROACH,4000,115) do
      trace_line("Cheren event began after native Bianca loss")
      $player.party.each do |pkmn|
        pkmn.hp=1
        pkmn.status=:PARALYSIS
        pkmn.moves.replace([Pokemon::Move.new(:SPLASH)])
      end
    end
    @cheren_loss_arm=false
    W.require!(@cheren_switches==1 && $player.able_pokemon_count>0,
               "Cheren loss did not replace the fainted lead or prevented continuation")
    $player.party.zip(prepared_moves).each { |pkmn,moves| pkmn.moves.replace(moves) }
    flags[BlueUnovaFirstCheren::DONE]=true
    W.require!(@rival_results==[["Bianca",2],["Cheren",2]] && @rosters==2 &&
               @cheren_healed && BlueUnovaBiancaScene.progress==flags && $player.money==money,
               "Cheren heal/battle/flags/money differs: results=#{@rival_results.inspect} rosters=#{@rosters} " +
               "healed=#{@cheren_healed} flags=#{BlueUnovaBiancaScene.progress.inspect} money=#{money}->#{$player.money}")
    @challenger=nil
    marker("walk downstairs and receive the mother's Xtransceiver")
    walk_door(edges,4000,4001)
    use_actor(BlueUnovaMomXtransceiver,BlueUnovaMomXtransceiver::APPROACH,4001)
    flags[BlueUnovaMomXtransceiver::DONE]=true
    W.require!($bag.quantity(:XTRANSCEIVER)==1 && BlueUnovaBiancaScene.progress==flags,
               "mother did not grant exactly one real key item")
    marker("check that the Town Map and Juniper wait for Bianca's visit")
    walk_door(edges,4001,4002)
    town_before=$bag.quantity(:TOWNMAP)
    W.require!([0,1].include?(town_before),"unexpected starting Town Map quantity")
    use_actor(BlueUnovaTownMap,BlueUnovaTownMap::APPROACH,4002)
    walk_door(edges,4002,4003)
    use_actor(BlueUnovaJuniperLab,BlueUnovaJuniperLab::APPROACH,4003)
    W.require!(!$player.has_pokedex && $bag.quantity(:TOWNMAP)==town_before &&
               BlueUnovaBiancaScene.progress==flags &&
               @story_lines[BlueUnovaJuniperLab].empty? && @story_lines[BlueUnovaTownMap].empty?,
               "Town Map or Juniper ignored the visit prerequisites")
    walk_door(edges,4003,4002)
    marker("Bianca's house scene, then native Juniper Pokédex and the Town Map")
    walk_door(edges,4002,4078)
    use_story_cue(BlueUnovaBiancaScene,BlueUnovaBiancaScene::CUE,4078)
    flags[BlueUnovaBiancaScene::VISIT]=true
    W.require!(BlueUnovaBiancaScene.progress==flags &&
               @story_lines[BlueUnovaBiancaScene]==BlueUnovaBiancaScene::LINES,"Bianca's house scene did not complete")
    walk_door(edges,4078,4002)
    walk_door(edges,4002,4003)
    use_actor(BlueUnovaJuniperLab,BlueUnovaJuniperLab::APPROACH,4003)
    flags[BlueUnovaJuniperLab::DONE]=true
    W.require!($player.has_pokedex && BlueUnovaBiancaScene.progress==flags,"Juniper did not grant Pokédex")
    walk_door(edges,4003,4002)
    marker("the actual Route 1 door remains blocked before the Town Map")
    verify_route_still_locked(edges)
    use_actor(BlueUnovaTownMap,BlueUnovaTownMap::APPROACH,4002)
    flags[BlueUnovaTownMap::DONE]=true
    W.require!($bag.quantity(:TOWNMAP)==1 && BlueUnovaBiancaScene.progress==flags,"Town Map grant was not exactly one")
    marker("leave for Route 1 with native Town Map, then meet the group")
    walk_door(edges,4002,4004)
    balls_before=$bag.quantity(:POKEBALL)
    use_actor(BlueUnovaCaptureTutorial,BlueUnovaCaptureTutorial::APPROACH,4004)
    W.require!(@capture_demos.zero? && $bag.quantity(:POKEBALL)==balls_before &&
               BlueUnovaBiancaScene.progress==flags,"capture tutorial opened before the group")
    use_story_cue(BlueUnovaRouteGroup,BlueUnovaRouteGroup::CUE,4004)
    flags[BlueUnovaRouteGroup::DONE]=true
    W.require!(BlueUnovaBiancaScene.progress==flags &&
               @story_lines[BlueUnovaRouteGroup]==BlueUnovaRouteGroup::LINES,"Route 1 group event failed")
    marker("animated Patrat capture then exactly five balls")
    use_actor(BlueUnovaCaptureTutorial,BlueUnovaCaptureTutorial::APPROACH,4004,80)
    flags[BlueUnovaCaptureTutorial::PROOF]=true
    flags[BlueUnovaCaptureTutorial::DONE]=true
    W.require!(@capture_demos==1 && $bag.quantity(:POKEBALL)==balls_before+5 &&
               BlueUnovaBiancaScene.progress==flags && Marshal.dump($PokemonGlobal.blue_unova_opening_qa)==canal,
               "capture demo, Poké Balls or Canal independence differs")
    marker("Accumula: Plasma and N wait for the native Center introduction")
    walk_door(edges,4004,4005)
    use_story_cue(BlueUnovaPlasmaSpeech,BlueUnovaPlasmaSpeech::CUE,4005)
    use_actor(BlueUnovaFirstN,BlueUnovaFirstN::APPROACH,4005)
    W.require!(BlueUnovaBiancaScene.progress==flags &&
               @story_lines[BlueUnovaPlasmaSpeech].empty? && @story_lines[BlueUnovaFirstN].empty? &&
               @rival_results==[["Bianca",2],["Cheren",2]],"Plasma or N ignored the BW1 sequence")
    walk_door(edges,4005,4006)
    use_actor(BlueUnovaAccumulaCenter,BlueUnovaAccumulaCenter::POSITION,4006)
    flags[BlueUnovaAccumulaCenter::DONE]=true
    W.require!(BlueUnovaBiancaScene.progress==flags &&
               @story_lines[BlueUnovaAccumulaCenter]==BlueUnovaAccumulaCenter::LINES,"Center introduction did not register")
    walk_door(edges,4006,4005)
    use_story_cue(BlueUnovaPlasmaSpeech,BlueUnovaPlasmaSpeech::CUE,4005)
    flags[BlueUnovaPlasmaSpeech::DONE]=true
    W.require!(BlueUnovaBiancaScene.progress==flags &&
               @story_lines[BlueUnovaPlasmaSpeech]==BlueUnovaPlasmaSpeech::LINES,"speech did not register")
    verify_route2_locked(edges)
    marker("real first N loss must preserve the Rota 2 gate and wallet")
    @challenger="N"
    use_actor(BlueUnovaFirstN,BlueUnovaFirstN::APPROACH,4005,110) do
      control,other=$player.party
      control.level=10
      control.calc_stats
      control.hp=1
      control.moves.replace([Pokemon::Move.new(:SPLASH)])
      other.hp=0
    end
    @challenger=nil
    n_retry=[["Bianca",2],["Cheren",2],["N",2]]
    W.require!(@rival_results==n_retry && @rosters==3 &&
               BlueUnovaBiancaScene.progress==flags && $player.money==money &&
               Marshal.dump($PokemonGlobal.blue_unova_opening_qa)==canal,
               "actual first N loss changed the state, balance or Canal")
    verify_route2_locked(edges)
    marker("real first N rematch in Accumula")
    # Only the prior-region fixture changes, to keep the global 70% scaling at level 7.
    control=$player.party.first
    control.level=10
    control.calc_stats
    control.moves.replace([Pokemon::Move.new(:BRICKBREAK)])
    $player.party.each(&:heal)
    @challenger="N"
    use_actor(BlueUnovaFirstN,BlueUnovaFirstN::APPROACH,4005,95)
    @challenger=nil
    flags[BlueUnovaFirstN::DONE]=true
    W.require!(@rival_results==n_retry+[["N",1]] && @rosters==4 &&
               BlueUnovaBiancaScene.progress==flags && $player.money==money,
               "actual first N win did not advance or changed the no-prize balance")
    marker("walk into Route 2 after N, trigger the running shoes, and check the closed north")
    shoes_before=$player.has_running_shoes ? 1 : 0
    run_preference=$PokemonSystem.runstyle
    walk_door(edges,4005,4047)
    use_story_cue(BlueUnovaRoute2Shoes,BlueUnovaRoute2Shoes::CUE,4047)
    flags[BlueUnovaRoute2Shoes::DONE]=true
    shoes_line=shoes_before==1 ? BlueUnovaRoute2Shoes::ALREADY : BlueUnovaRoute2Shoes::GIFT
    W.require!($player.has_running_shoes && $PokemonSystem.runstyle==run_preference &&
               BlueUnovaBiancaScene.progress==flags && @story_lines[BlueUnovaRoute2Shoes]==[shoes_line],
               "native shoes flag, ability or preference differs")
    corridor=W.path_to([12,1])
    W.require!(corridor.length>=30,"Route 2 corridor was not fully traversable")
    corridor.each { |dir| W.step(dir) }
    north=W.position
    W.require!(north==[4047,12,1] && !$game_player.passable?(12,1,8),"Striaton unexpectedly opened")
    $game_player.move_generic(8,true)
    W.require!(W.position==north && !$game_temp.player_transferring,"unexpected transfer to Striaton")
    marker("actual Route 2 Bianca loss then a native rematch")
    @challenger="Bianca Rota 2"
    route2_action=BlueUnovaRoute2Bianca
    route2_label=n_retry+[["N",1]]
    # Only one able Pokémon can fight the loss control, avoiding a forced
    # party-selection menu; the engine still decides each battle normally.
    use_actor(route2_action,route2_action::APPROACH,4047,110) do
      control,other=$player.party
      control.level=10
      control.calc_stats
      control.hp=1
      control.moves.replace([Pokemon::Move.new(:SPLASH)])
      other.hp=0
    end
    expected_battles=route2_label+[["Bianca Rota 2",2]]
    W.require!(@rival_results==expected_battles && BlueUnovaBiancaScene.progress==flags && $player.money==money,
               "Route 2 loss differs: battles=#{@rival_results.inspect} " +
               "flags=#{BlueUnovaBiancaScene.progress.inspect} money=#{money}->#{$player.money}")
    marker("actual Route 2 Bianca rematch; a win advances its own flag only")
    use_actor(route2_action,route2_action::APPROACH,4047,105) do
      fixture=$player.party.first
      fixture.level=10
      fixture.calc_stats
      fixture.moves.replace([Pokemon::Move.new(:BRICKBREAK)])
      $player.party.each(&:heal)
    end
    @challenger=nil
    expected_battles<<["Bianca Rota 2",1]
    flags[route2_action::DONE]=true
    W.require!(@rival_results==expected_battles && @route2_bianca_rosters==2 &&
               BlueUnovaBiancaScene.progress==flags && $player.money==money,
               "Route 2 rematch differs: battles=#{@rival_results.inspect} rosters=#{@route2_bianca_rosters} " +
               "flags=#{BlueUnovaBiancaScene.progress.inspect} money=#{money}->#{$player.money}")
    walk_door(edges,4047,4005)
    walk_door(edges,4005,4004)
    walk_door(edges,4004,4002)
    walk_door(edges,4002,4001)
    walk_door(edges,4001,4000)
    saved_at=W.position
    marker("write and reload the bedroom File A inside this runner")
    slot=SaveData.get_full_path("File A")
    W.require!(File.dirname(File.expand_path(slot)).casecmp?(saves) &&
               !File.exist?(slot) && Game.save("File A",safe:true),"scratch save failed")
    save=SaveData.read_from_file(slot)
    W.require!(SaveData.valid?(save) && save.fetch(:map_factory).map.map_id==4000 &&
               save.fetch(:player).party.map(&:personalID)==party_ids,"invalid bedroom save")
    file=File.binread(slot)
    old_player=$player
    scene.dispose
    scene=nil
    SaveData.mark_values_as_unloaded
    Game.load(save)
    check_story_catalog
    W.require!($scene.is_a?(Scene_Map) && !$player.equal?(old_player) &&
               W.position==saved_at && $player.save_slot=="File A" &&
               $player.party.map(&:personalID)==party_ids && BlueUnovaBiancaScene.progress==flags &&
               BlueRegions.snapshot.fetch("travel_history")==expected &&
               File.binread(slot)==file,"Game.load did not preserve the bedroom and gift")
    $scene.createSpritesets
    scene=$scene
    Graphics.transition(0)
    $game_system.encounter_disabled=true
    marker("interact after reload without repeating the starter or rivals")
    use_actor(BlueUnovaStarterGift,BlueUnovaStarterGift::APPROACH,4000)
    use_actor(BlueUnovaFirstBianca,BlueUnovaFirstBianca::APPROACH,4000)
    use_actor(BlueUnovaFirstCheren,BlueUnovaFirstCheren::APPROACH,4000)
    W.require!(@starter_choices==1 && $player.party.count { |pkmn| pkmn.personalID==chosen.personalID && pkmn.species==@starter }==1 &&
               @rival_results==expected_battles &&
               $bag.quantity(:XTRANSCEIVER)==1 && $player.party.map(&:personalID)==party_ids &&
               BlueUnovaBiancaScene.progress==flags && Marshal.dump($PokemonGlobal.blue_unova_opening_qa)==canal,
               "reloaded gift duplicated a reward or changed Canal")
    marker("walk the two return doors and then use the Nuvema agent")
    walk_door(edges,4000,4001)
    use_actor(BlueUnovaMomXtransceiver,BlueUnovaMomXtransceiver::APPROACH,4001)
    W.require!($bag.quantity(:XTRANSCEIVER)==1 &&
               @story_lines[BlueUnovaMomXtransceiver]==[BlueUnovaMomXtransceiver::MESSAGE] &&
               @story_lines[BlueUnovaFirstBianca]==[BlueUnovaFirstBianca::CHALLENGE] &&
               @story_lines[BlueUnovaFirstCheren]==[BlueUnovaFirstCheren::CHALLENGE],
               "a rival or mother repeated an actual event")
    walk_door(edges,4001,4002)
    marker("revisit three native story triggers after reload")
    use_actor(BlueUnovaTownMap,BlueUnovaTownMap::APPROACH,4002)
    walk_door(edges,4002,4078)
    use_story_cue(BlueUnovaBiancaScene,BlueUnovaBiancaScene::CUE,4078)
    walk_door(edges,4078,4002)
    walk_door(edges,4002,4003)
    use_actor(BlueUnovaJuniperLab,BlueUnovaJuniperLab::APPROACH,4003)
    walk_door(edges,4003,4002)
    W.require!(BlueUnovaBiancaScene.progress==flags && $player.has_pokedex &&
               $bag.quantity(:TOWNMAP)==1 && $bag.quantity(:XTRANSCEIVER)==1 &&
               @story_lines[BlueUnovaBiancaScene]==BlueUnovaBiancaScene::LINES &&
               @story_lines[BlueUnovaJuniperLab]==[BlueUnovaJuniperLab::MESSAGE] &&
               @story_lines[BlueUnovaTownMap]==[BlueUnovaTownMap::MESSAGE],
               "Bianca, Juniper or Town Map repeated after a real reload")
    marker("revisit Route 1 after File A reload without repeating the group or capture")
    walk_door(edges,4002,4004)
    use_story_cue(BlueUnovaRouteGroup,BlueUnovaRouteGroup::CUE,4004)
    use_actor(BlueUnovaCaptureTutorial,BlueUnovaCaptureTutorial::APPROACH,4004)
    W.require!(@capture_demos==1 && $bag.quantity(:POKEBALL)==balls_before+5 &&
               @story_lines[BlueUnovaRouteGroup]==BlueUnovaRouteGroup::LINES &&
               @story_lines[BlueUnovaCaptureTutorial]==[BlueUnovaCaptureTutorial::MESSAGE] &&
               BlueUnovaBiancaScene.progress==flags,"group, demonstration or reward repeated after reload")
    marker("revisit Accumula and Center without replaying Plasma or N")
    walk_door(edges,4004,4005)
    use_story_cue(BlueUnovaPlasmaSpeech,BlueUnovaPlasmaSpeech::CUE,4005)
    use_actor(BlueUnovaFirstN,BlueUnovaFirstN::APPROACH,4005)
    walk_door(edges,4005,4006)
    use_actor(BlueUnovaAccumulaCenter,BlueUnovaAccumulaCenter::POSITION,4006)
    walk_door(edges,4006,4005)
    W.require!(BlueUnovaBiancaScene.progress==flags && @story_lines[BlueUnovaFirstN]==[BlueUnovaFirstN::CHALLENGE]*2 &&
               @story_lines[BlueUnovaPlasmaSpeech]==BlueUnovaPlasmaSpeech::LINES &&
               @story_lines[BlueUnovaAccumulaCenter]==BlueUnovaAccumulaCenter::LINES &&
               @rival_results==expected_battles,"Accumula scene or N repeated after reload")
    marker("reenter Route 2 after File A reload without repeating the running shoes")
    walk_door(edges,4005,4047)
    use_story_cue(BlueUnovaRoute2Shoes,BlueUnovaRoute2Shoes::CUE,4047)
    W.require!($player.has_running_shoes && $PokemonSystem.runstyle==run_preference &&
               BlueUnovaBiancaScene.progress==flags && @story_lines[BlueUnovaRoute2Shoes]==[shoes_line],
               "the native reload lost or repeated the running shoes")
    use_actor(route2_action,route2_action::APPROACH,4047)
    W.require!(BlueUnovaBiancaScene.progress==flags && @rival_results==expected_battles &&
               @story_lines[route2_action].size==2,"Route 2 battle repeated after native reload")
    walk_door(edges,4047,4005)
    walk_door(edges,4005,4004)
    walk_door(edges,4004,4002)
    outbound,_=trip("DECADES",9077)
    expected << ["UNOVA","DECADES",4002,9077]
    state=BlueRegions.snapshot
    W.require!(W.position==origin && state["initial"]=="DECADES" &&
               state.fetch("travel_history")==expected && state["leagues"].empty? &&
               $player.badge_count.zero? && $player.party.map(&:personalID)==party_ids &&
               BlueUnovaBiancaScene.progress==flags && Marshal.dump($PokemonGlobal.blue_unova_opening_qa)==canal &&
               @choices==2 && inbound+outbound>0,
               "native return, party or travel history differs")
    W.require!(@verified_portraits==BlueUnovaOriginalPlaceholders::PORTRAITS,"expected three original aliases in native battles")
    File.open(File.join(@profile,"agent-proof.txt"),"wbx") do |out|
      out.write([nonce,"9077:4002:9077",inbound+outbound,1,@choices,1,
                 @prologue_door_steps.join(":"),@starter_choices,@rival_results.map(&:last).join(":"),
                 @cheren_healed ? 1 : 0,1,@stat_confirmations,town_before,1,
                 @story_lines[BlueUnovaBiancaScene].length,1,@capture_demos,5,
                 @story_lines[BlueUnovaRouteGroup].length,1,@capture_throws,
                 @story_lines[BlueUnovaAccumulaCenter].length,@story_lines[BlueUnovaPlasmaSpeech].length,1,
                 shoes_before,corridor.length,1,@route2_bianca_rosters,1,@verified_portraits.size,@cheren_switches,@starter].join(","))
    end
  ensure
    scene.dispose if scene
  end
end

