# frozen_string_literal: true
require_relative "alola_starter_logic_native"
require_relative "alola_school_progress"
require_relative "alola_school_exit"

# Closed neutral fixture: these actors are test harness actors, not the pátio
# roster placement or the original school's interior.
module AlolaSchoolBattleProbe
  MAP = 6030
  STAND = [MAP,17,17].freeze
  MARK = "ALOLA_AL01AK_NATIVE_YARD_ROUTE_CITY_OK"
  ORDER = [:hiromi,:joey,:mia,:joseph,:emily].freeze
  CASES = {
    "ROWLET"=>[:hiromi,:joey,:mia,:joseph,:emily].freeze
  }.freeze
  TEST_TYPES = [:YOUNGSTER,:LASS,:ALOLAN_USUM_HAU].freeze

  def self.need(ok, message); raise message unless ok; end
  def self.active?; @active.equal?(true); end
  def self.move; @move; end
  def self.position; [$game_map.map_id,$game_player.x,$game_player.y]; end

  # Only the two pinned scalers in the disposable game use this guard. Their
  # initializers otherwise clone/balance the trainer and hide the exact roster.
  def self.keep_school_roster?(layer,battle,args)
    return false unless active? && position == STAND && @actors[@current] &&
      pbMapInterpreter.get_self.equal?(@actors[@current]) &&
      args[4].is_a?(Array) && args[4].length == 1 && args[4][0].equal?(@trainer) &&
      args[2].is_a?(Array) && args[2].length == 1 && args[2][0].equal?(@foe)
    need([:campaign,:story].include?(layer) && !@layers.include?(layer) &&
      (@guard_battle.nil? || @guard_battle.equal?(battle)), "school roster guard repeated or drifted")
    @guard_battle = battle
    @layers << layer
    true
  end

  module Witness
    def pbStartBattle(battle)
      super
      AlolaSchoolBattleProbe.started(battle)
    end

    def pbCommandMenu(*); 0; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(text,&animation); pbDisplayMessage(text,true,&animation); end

    def pbFightMenu(index,*)
      slot = @battle.battlers[index].moves.index { |m| m && m.id == AlolaSchoolBattleProbe.move }
      AlolaSchoolBattleProbe.need(!slot.nil? && (yield slot),"native school move was unavailable")
      AlolaSchoolBattleProbe.command(@battle)
    end

    def pbEndBattle(decision)
      AlolaSchoolBattleProbe.ended(@battle,decision)
      super
    end
  end

  module SceneAdapter
    def create_battle_scene
      scene = super
      AlolaSchoolBattleProbe.active? ? scene.extend(Witness) : scene
    end
  end

  def self.started(battle)
    need(@guard_battle.equal?(battle) && @layers.sort == [:campaign,:story] &&
      battle.trainerBattle? && Array(battle.opponent) == [@trainer],"not the owned school trainer")
    party = battle.pbParty(1).compact
    need(party.length == 1 && party[0].equal?(@foe),"school opponent changed during setup")
    roster = @current == :emily ? [@foe.species,@foe.level] :
      [@foe.species,@foe.form,@foe.level,@foe.item_id]
    battle.moneyGain = false
    battle.expGain = false
    need(@rule.start(student:@current,actor:@actors[@current],battle:battle,foe:@foe,roster:roster),
      "wrong native school roster #{roster.inspect}")
    @battle = battle
  end

  def self.command(battle)
    need(@battle.equal?(battle) && @turns < 24,"invalid school battle input")
    @turns += 1
  end

  def self.ended(battle, raw)
    need(@battle.equal?(battle) && @turns > 0 && raw == battle.decision,
      "unowned school battle decision")
    @ending = raw
  end

  def self.callback(decision, can_lose)
    return unless active?
    need(can_lose.equal?(true) && decision == @ending && @callback.nil? && position == STAND,
      "missing owned native school callback")
    @callback = decision
  end

  def self.inventory
    snapshot={}
    GameData::Item.each do |item|
      n=$bag.quantity(item.id)
      snapshot[item.id]=n if n>0
    end
    snapshot
  end

  def self.scratch_prize(actor)
    before=inventory
    proof=Marshal.dump($bag)
    scene=:school_upstairs # logical stage only; QA does not mount the actual 2F.
    unless @exit_rule.prize_available?(actor:actor,scene:scene)
      need(Marshal.dump($bag)==proof,"denied gift touched the native bag")
      return :denied
    end
    need($bag.add(AlolaSchoolExit::PRIZE,AlolaSchoolExit::QUANTITY),"native bag refused the known empty slot")
    need(@exit_rule.accept_prize(actor:actor,scene:scene,before:before,after:inventory),
      "native bag did not add exactly five Great Balls")
    need(!@exit_rule.enter_hauoli?,"receiving a gift opened Hau'oli early")
    :gifted
  end

  def self.interact
    ev = pbMapInterpreter.get_self
    need(position == STAND && @actors[@current].equal?(ev),"school event not owned")
    return @result = scratch_prize(ev) if @gift_check
    expected = @rule.expected(@current)
    return @result = :denied if expected.nil?
    begin
      species, form, level, item = @current == :emily ? [expected[0],0,expected[1],nil] : expected
      @foe = Pokemon.new(species,level)
      @foe.form = form if @foe.form != form
      @foe.item = item if item
      @trainer = NPCTrainer.new(@current.to_s,@test_type,0)
      @trainer.party = [@foe]
      @trainer.lose_text = "Fim do teste."
      need(!$DEBUG && $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?,
        "school battle may be skipped or rules are not empty")
      setBattleRule("single","canlose","cannotrun","noexp","nomoney","noanims","outcomevar",-1)
      @layers = []
      @guard_battle = @battle = @callback = @ending = nil
      @turns = 0
      @active = true
      raw = TrainerBattle.start_core(@trainer)
      @result = @rule.finish(battle:@battle,foe:@foe,callback:@callback,returned:raw,defeated:@foe.fainted?)
      need(!$game_temp.player_transferring && position == STAND,"school battle caused a blackout/transfer")
      if @losing_trial
        need(@result == :retry && raw == 2 && !@foe.fainted? && @rule.checkpoint["wins"].empty?,
          "native loss did not leave the challenge unchanged: #{@result}/#{raw}")
        @losses += 1
      else
        need(@result == :recorded,"native school victory not recorded: #{@result}/#{raw}")
        @wins += 1
      end
    ensure
      @active = false
      $game_temp.clear_battle_rules
    end
  end

  def self.action(id, scene)
    @current, @result = id, nil
    from = $game_map
    ev = @story.fetch(id) { @actors.fetch(id) }
    need(from.events.empty? && !ev.starting && position == STAND,"school scratch actor already active")
    from.events[ev.id] = ev
    $game_player.turn_generic(8)
    need($game_player.check_event_trigger_there([0]) && ev.starting,"native school Action did not start")
    deadline = System.uptime + 100
    while ev.starting || pbMapInterpreter.running?
      Graphics.update
      Input.update
      scene.update
      need(System.uptime < deadline,"native school Action timed out")
    end
    need(position == STAND && @result && from.events[ev.id].equal?(ev),"school actor or position drifted")
    @result
  ensure
    from.events.delete(ev.id) if from && ev && from.events[ev.id].equal?(ev)
  end

  STORY={
    ilima: [:ilima_intro,:school_upstairs],
    lillie: [:lillie_departure,:school_yard],
    hala: [:hala_tauros_request,:hauoli_approach],
    tauros: [:tauros_cleared,:hauoli_approach]
  }.freeze

  def self.story_actors
    STORY.keys.each_with_index.to_h do |id,index|
      event=RPG::Event.new(17,16)
      event.id=21+index
      event.name="Alola QA story - #{id}"
      page=event.pages.fetch(0)
      page.graphic.character_name="AlolaNeutralQASprite"
      page.trigger=0
      page.list=[RPG::EventCommand.new(355,0,["AlolaSchoolBattleProbe.story_interact"]),
        RPG::EventCommand.new(0,0,[])]
      [id,Game_Event.new(MAP,event,$game_map)]
    end
  end

  def self.story_interact
    role=@current
    actor=@story.fetch(role)
    signal,context=STORY.fetch(role)
    need(position==STAND && pbMapInterpreter.get_self.equal?(actor) &&
         $game_map.events[actor.id].equal?(actor),"story receipt came from a foreign interpreter")
    if role==:tauros
      need([actor.x,actor.y]==[17,16] && !$game_player.passable?(17,17,8),
           "Tauros does not occupy the crossing")
      if @exit_rule.stage!=:tauros_cleared
        need(!@exit_rule.advance(signal:signal,actor:actor,scene:context),"Tauros opened out of order")
        return @result=:denied
      end
      actor.move_generic(6)
      need([actor.x,actor.y]==[18,16] && $game_player.passable?(17,17,8),
           "Tauros did not clear the crossing in the engine")
      need(@exit_rule.advance(signal:signal,actor:actor,scene:context),"Tauros receipt was rejected")
      return @result=:cleared
    end
    @result=@exit_rule.advance(signal:signal,actor:actor,scene:context) ? :recorded : :denied
  end

  def self.walk_into_opening(scene)
    [[8,16],[2,17]].each do |direction,y|
      need($game_player.passable?(17,$game_player.y,direction),"opening blocked in movement test")
      $game_player.move_generic(direction,true)
      deadline=System.uptime+10
      loop do
        Graphics.update
        Input.update
        scene.update
        need(System.uptime<deadline,"QA walking timed out")
        break if position==[MAP,17,y] && !$game_player.moving?
      end
    end
  end

  # QA only. The same gate tile must reject earlier receipts and use the
  # actual RPG transfer command after Tauros has cleared the approach.
  DESTINATION=[6001,176,35].freeze
  ROUTE_START=[6010,1,48].freeze
  ROUTE_GATE=[6010,1,52].freeze

  def self.hauoli_gate_authorized?
    need(@gate_event && $game_map.map_id==6010 && position==ROUTE_GATE &&
         $game_map.events[@gate_event.id].equal?(@gate_event) &&
         pbMapInterpreter.running? && pbMapInterpreter.get_self.equal?(@gate_event),
         "gate evaluated by a foreign event")
    @gate_checks+=1
    @exit_rule.enter_hauoli?
  end

  def self.reseat(scene,point)
    need(!pbMapInterpreter.running? && !$game_temp.player_transferring,
         "QA reseat may not interrupt engine progress")
    scene.send(:disposeSpritesets)
    $map_factory.setup(point[0])
    $game_player.moveto(*point[1..])
    scene.send(:createSpritesets)
    need(position==point && $game_map.events.empty?,"QA reseat changed map ownership")
  end

  def self.walk_map_file(scene,label,map_id)
    File.readlines("Data/alola-hauoli-#{label}-walk.txt").each do |line|
      ok,d,x,y=line.strip.split(",").map { |s| Integer(s,10) }
      need(ok==1 && [2,4,6,8].include?(d) && $game_player.passable?($game_player.x,$game_player.y,d),
           "blocked fixture path #{label}")
      $game_player.move_generic(d,true)
      deadline=System.uptime+10
      loop do
        Graphics.update
        Input.update
        scene.update
        need(System.uptime<deadline,"native walk timed out: #{label}")
        break if position==[map_id,x,y] && !$game_player.moving?
      end
    end
  end

  def self.yard_touch
    owner,live=@yard_transit
    need(owner.equal?($game_map) && owner.events[live.id].equal?(live) &&
         pbMapInterpreter.get_self.equal?(live) && pbMapInterpreter.running? &&
         position==[6030,17,28] && !@yard_departed,"foreign or repeated yard transfer")
    @yard_departed=true
  end

  def self.exit_schoolyard(scene)
    need(position==STAND && @exit_rule.enter_hauoli? && $game_map.events.empty?,"schoolyard exit out of order")
    walk_map_file(scene,"yard-door",6030)
    need(position==[6030,17,11] && !$game_player.passable?(17,11,8),"school interior must stay closed")
    walk_map_file(scene,"yard-exit",6030)
    need(position==[6030,17,27] && $game_player.passable?(17,27,2),"wrong schoolyard curb")
    owner=$game_map
    ev=RPG::Event.new(17,28)
    ev.id=31
    ev.name="Alola QA - saida fisica do patio"
    page=ev.pages.fetch(0)
    page.through=true
    page.trigger=1
    page.list=[RPG::EventCommand.new(355,0,["AlolaSchoolBattleProbe.yard_touch"]),
       RPG::EventCommand.new(201,0,[0,*ROUTE_START,6,0]),RPG::EventCommand.new(0,0,[])]
    live=Game_Event.new(6030,ev,owner)
    owner.events[live.id]=live
    @yard_transit=[owner,live]
    $game_player.move_generic(2,true)
    deadline=System.uptime+20
    loop do
      Graphics.update
      Input.update
      scene.update
      need(System.uptime<deadline,"native schoolyard exit timed out")
      break if position==ROUTE_START && !pbMapInterpreter.running? && !$game_temp.player_transferring
    end
    need(@yard_departed && $game_player.direction==6,"native yard exit not observed")
  ensure
    if live
      need(owner.events[live.id].equal?(live),"lost ownership of schoolyard touch event")
      owner.events.delete(live.id)
    end
    @yard_transit=nil
  end

  def self.attempt_gate(scene, admitted)
    reseat(scene,ROUTE_START) unless admitted
    need(position==ROUTE_START && (!admitted || @yard_departed),"gate not approached from native yard exit")
    walk_map_file(scene,"route-gate",6010)
    owner=$game_map
    need(owner.map_id==6010 && position==ROUTE_GATE && owner.events.empty? && !$game_player.passable?(1,52,4) &&
         !$game_temp.player_transferring && !pbMapInterpreter.running?,"unclean gate approach")
    event=RPG::Event.new(0,52)
    event.id=30
    event.name="Alola QA - portao de Hauoli"
    page=event.pages.fetch(0)
    page.graphic.character_name="AlolaNeutralQASprite"
    page.trigger=0
    page.list=[
      RPG::EventCommand.new(111,0,[12,"AlolaSchoolBattleProbe.hauoli_gate_authorized?"]),
      RPG::EventCommand.new(201,1,[0,*DESTINATION,4,0]),
      RPG::EventCommand.new(0,1,[]),
      RPG::EventCommand.new(412,0,[]),
      RPG::EventCommand.new(0,0,[])
    ]
    @gate_event=Game_Event.new(6010,event,owner)
    owner.events[@gate_event.id]=@gate_event
    before=@gate_checks
    $game_player.turn_generic(4)
    need($game_player.check_event_trigger_there([0]) && @gate_event.starting,
         "native gate action did not start")
    deadline=System.uptime+20
    stable=0
    expected=admitted ? DESTINATION : ROUTE_GATE
    loop do
      Graphics.update
      Input.update
      scene.update
      need(System.uptime<deadline,"gate ended at #{position.inspect}, expected #{expected.inspect}")
      done=position==expected && !@gate_event.starting && !pbMapInterpreter.running? && !$game_temp.player_transferring
      stable=done ? stable+1 : 0
      break if stable>=3
    end
    need(@gate_checks==before+1 && (!admitted || $game_player.direction==4),
         "gate was not evaluated exactly once by its own native event")
  ensure
    if owner && @gate_event
      need(owner.events[@gate_event.id].equal?(@gate_event),"gate actor ownership lost before cleanup")
      owner.events.delete(@gate_event.id)
    end
    @gate_event=nil
    reseat(scene,STAND) if !admitted && position==ROUTE_GATE
  end

  def self.walk_first_city_step(scene)
    need(position==DESTINATION && !$game_player.passable?(176,35,6) &&
         $game_player.passable?(176,35,4),"unreviewed external boundary or blocked footpath")
    $game_player.move_generic(4,true)
    deadline=System.uptime+12
    loop do
      Graphics.update
      Input.update
      scene.update
      need(System.uptime<deadline,"walking into approved city terrain timed out")
      break if position==[6001,175,35] && !$game_player.moving? &&
               !pbMapInterpreter.running? && !$game_temp.player_transferring
    end
  end

  def self.prove(saves)
    AlolaHomeNative.start_isolated_home
    nonce = ENV.fetch("BLUE_ALOLA_HOME6027_NONCE")
    species = ENV.fetch("BLUE_ALOLA_SCHOOL_STARTER")
    order = CASES.fetch(species)
    pick = AlolaStarterTransaction::STARTERS.index(species)
    edition = species == "LITTEN" ? "ULTRA_MOON" : "ULTRA_SUN"
    need(pick && AlolaStarterEvent.begin_journey(edition,nonce),"missing isolated new journey")
    AlolaHomeNative.visit_route
    AlolaHomeNative.script_choices([pick])
    AlolaHomeNative.with_action(saves) { |ev| AlolaHomeNative.action(ev,:granted) }
    starter = AlolaStarterEvent.receipt
    chosen = $player.party.first
    need(starter && starter["species"] == species && chosen && chosen.species == species.to_sym &&
      BlueCampaign.active? && BlueStory.story?, "named native starter or campaign not active")
    @move = :TACKLE
    chosen.level = 60
    chosen.calc_stats
    chosen.heal
    chosen.moves = [Pokemon::Move.new(@move)]
    $map_factory.setup(MAP)
    $game_player.moveto(*STAND[1..])
    @test_type = TEST_TYPES.find { |id| GameData::TrainerType.exists?(id) }
    need(@test_type && $game_map.events.empty? &&
      [6000,6028,6029,6031].none? { |id| File.exist?(format("Data/Map%03d.rxdata",id)) },
      "fixture has unrelated world map or no available QA trainer type")
    destination=load_data("Data/Map6001.rxdata")
    need(destination.events.empty? && [destination.width,destination.height]==[178,58],"Hauoli gate target is not the certified four-sector fixture")
    @actors = ORDER.each_with_index.to_h do |id, index|
      event = RPG::Event.new(17,16)
      event.id = index + 11
      event.name = "Alola QA - #{id}"
      page = event.pages.fetch(0)
      page.graphic.character_name = "AlolaNeutralQASprite"
      page.trigger = 0
      page.list = [RPG::EventCommand.new(355,0,["AlolaSchoolBattleProbe.interact"]),
        RPG::EventCommand.new(0,0,[])]
      [id, Game_Event.new(MAP,event,$game_map)]
    end
    @rule = AlolaSchoolProgress.new(owner:starter.fetch("owner"),edition:starter.fetch("edition"),
      starter_receipt:starter,actors:@actors)
    @wins = 0
    @gate_checks = 0
    @yard_departed = false
    @story=story_actors
    actors=@story.merge(emily:@actors.fetch(:emily))
    original_scene = $scene
    scene = Scene_Map.new
    $scene = scene
    $game_system.encounter_disabled = true
    BattleCreationHelperMethods.singleton_class.prepend(SceneAdapter)
    EventHandlers.add(:on_end_battle,:blue_alola_school_qa,proc { |d,lose| callback(d,lose) })
    scene.send(:createSpritesets)
    Graphics.transition(0)
    AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
      need(action(:joseph,scene) == :denied && action(:emily,scene) == :denied && @wins == 0,"school order opened early")
      need($bag.add(:GREATBALL,2) && $bag.add(:POTION,1),"could not seed disposable bag")
      seeded=inventory
      @exit_rule=AlolaSchoolExit.new(school:@rule,owner:starter.fetch("owner"),
        edition:starter.fetch("edition"),actors:actors)
      @gift_check=true
      need(action(:emily,scene)==:denied && inventory==seeded,"Emily gave a prize before a victory")
      attempt_gate(scene,false)
      @gift_check=false
      order.each do |id|
        chosen.heal
        need(action(id,scene)==:recorded,"expected native school victory for #{id}")
      end
      need(@wins==5 && @rule.checkpoint.fetch("wins")==order.map(&:to_s),"actual school chain not recorded")
      @exit_rule=AlolaSchoolExit.new(school:@rule,owner:starter.fetch("owner"),
        edition:starter.fetch("edition"),actors:actors)
      @gift_check=true
      before=inventory
      need(action(:emily,scene)==:gifted &&
        inventory==before.merge(:GREATBALL=>before.fetch(:GREATBALL)+5),"native prize not exact")
      paid=Marshal.dump($bag)
      need(action(:emily,scene)==:denied && Marshal.dump($bag)==paid &&
        @exit_rule.stage==:ilima_intro && !@exit_rule.enter_hauoli?,
        "duplicate prize changed the bag or advanced the town gate")
      @gift_check=false
      need(action(:hala,scene)==:denied && action(:tauros,scene)==:denied &&
           @exit_rule.stage==:ilima_intro && !@exit_rule.enter_hauoli?, "approach cleared before introduction")
      need(action(:ilima,scene)==:recorded && action(:ilima,scene)==:denied &&
           @exit_rule.stage==:lillie_departure && !@exit_rule.enter_hauoli?, "introduction repeated or opened town")
      need(action(:lillie,scene)==:recorded && !@exit_rule.enter_hauoli?, "Lillie unexpectedly opened town")
      need(action(:hala,scene)==:recorded && !@exit_rule.enter_hauoli?, "request counted as physical passage")
      attempt_gate(scene,false)
      need(action(:tauros,scene)==:cleared && @exit_rule.enter_hauoli? &&
           Marshal.dump($bag)==paid,"native Tauros clear or inventory preservation failed")
      walk_into_opening(scene)
      exit_schoolyard(scene)
      attempt_gate(scene,true)
      need(position==DESTINATION && @gate_checks==3 && Marshal.dump($bag)==paid,
           "approved gate did not transfer once with the inventory intact")
      walk_first_city_step(scene)
    end
    need(Dir.empty?(saves) && $game_map.events.empty? && $player.party.first.equal?(chosen),
      "school test left a save, actor or replaced starter")
    phase = ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,MARK,species,5,5,4,3,2,2,2,1].join(","))
  ensure
    EventHandlers.remove(:on_end_battle,:blue_alola_school_qa)
    scene.send(:disposeSpritesets) if scene
    $scene = original_scene if original_scene
  end
end

module AlolaHomeNative
  class << self
    alias_method :school_baseline, :run
  end
  def self.run
    return school_baseline if ENV.fetch("BLUE_ALOLA_HOME6027_PHASE") == "baseline"
    profile = File.realpath(ENV.fetch("BLUE_ALOLA_HOME6027_PROFILE"))
    saves = File.realpath(File.join(profile,"saves"))
    species = ENV.fetch("BLUE_ALOLA_SCHOOL_STARTER")
    need(AlolaSchoolBattleProbe::CASES.key?(species) &&
      ENV.fetch("BLUE_ALOLA_HOME6027_PHASE") == "school_#{species.downcase}" &&
      File.dirname(saves).downcase == profile.downcase && Dir.empty?(saves),"not a disposable school profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    AlolaIkiSeamSaveBoundary.install!
    AlolaSchoolBattleProbe.prove(saves)
  end
end
