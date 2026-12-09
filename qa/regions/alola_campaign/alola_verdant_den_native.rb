# frozen_string_literal: true
require_relative "alola_starter_logic_native"
require_relative "alola_verdant_seaward_native"
require_relative "alola_melemele_save_native"

# The den is a QA actor on a blank reference map, not an installed encounter.
module AlolaVerdantDenProbe
  MAP = 6032
  START = [MAP,22,56].freeze
  ROUTE_START = [6011,13,34].freeze
  UPPER = [6011,22,1].freeze
  ROUTE_LIP = [6011,36,3].freeze
  ROUTE3_ARRIVAL = [6012,1,14].freeze
  ORDER = [:first,:second,:grunt,:final,:totem].freeze
  AURA = [:DEFENSE,1].freeze
  GRUNT = [:DROWZEE,0,11].freeze
  PRIZE = :NORMALIUMZ
  QA_TYPES = [:YOUNGSTER,:LASS,:ALOLAN_USUM_HAU].freeze
  MOVE = :TACKLE
  MARK = "ALOLA_AL01BA_NATIVE_GATED_ROUTE03_OK"
  MEADOW = "ALOLA_AL01BO_NATIVE_VERDANT_TO_MEADOW_OK"
  FORK = [6012,9,14].freeze
  MEADOW_LIP = [6012,35,1].freeze
  MEADOW_LAND = [6036,40,14].freeze
  CASES = {
    "ULTRA_SUN" => [:ROWLET,[:YUNGOOS,0,11].freeze,[:GUMSHOOS,0,11].freeze,
      [:GUMSHOOS,0,12].freeze,[:YUNGOOS,0,10].freeze].freeze,
    "ULTRA_MOON" => [:LITTEN,[:RATTATA,1,11].freeze,[:RATICATE,1,11].freeze,
      [:RATICATE,1,12].freeze,[:RATTATA,1,10].freeze].freeze
  }.freeze

  def self.need(ok,message)
    return if ok
    trace("assertion failed: #{message}")
    raise message
  end
  def self.trace(message)
    phase = ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
    File.open("Data/alola-verdant-#{phase}.trace","ab") { |file| file.puts(message) }
  end

  def self.position; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.active?; @active.equal?(true); end

  # Preserve ordinary wild scaling except for this actor's one exact battle in QA.
  def self.keep_fixed_den?(battle,args)
    return false unless active? && @trainer.nil? && position == @stand && @actor &&
      pbMapInterpreter.get_self.equal?(@actor) && $game_map.events[@actor.id].equal?(@actor) &&
      args[4].nil? && args[2].is_a?(Array) && args[2].length == 1 && args[2].first.equal?(@foe) &&
      $game_temp.battle_rules["canLose"].equal?(true)
    need(@fixed.nil?,"den scaler exception used twice")
    @fixed = battle
    true
  end

  def self.keep_fixed_grunt?(layer,battle,args)
    return false unless active? && @trainer && @actor.equal?(@actors[:grunt]) &&
      position == @stand && pbMapInterpreter.get_self.equal?(@actor) &&
      $game_map.events[@actor.id].equal?(@actor) &&
      args[4].is_a?(Array) && args[4].length == 1 && args[4].first.equal?(@trainer) &&
      args[2].is_a?(Array) && args[2].length == 1 && args[2].first.equal?(@foe) &&
      $game_temp.battle_rules["canLose"].equal?(true)
    need([:campaign,:story].include?(layer) && !@layers.include?(layer) &&
      (@fixed.nil? || @fixed.equal?(battle)),"grunt scaler guard repeated or drifted")
    @fixed = battle
    @layers << layer
    true
  end

  module Witness
    def pbStartBattle(battle)
      super
      AlolaVerdantDenProbe.started(battle)
    end

    def pbCommandMenu(*); AlolaVerdantDenProbe.trace("command menu"); 0; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(text,&animation); pbDisplayMessage(text,true,&animation); end

    def pbFightMenu(index,*)
      move = AlolaVerdantDenProbe.selected_move(@battle)
      slot = @battle.battlers[index].moves.index { |m| m && m.id == move }
      AlolaVerdantDenProbe.need(!slot.nil? && (yield slot),"den attack unavailable")
      AlolaVerdantDenProbe.played(@battle)
    end

    def pbChooseTarget(index,target_data,visibleSprites = nil)
      AlolaVerdantDenProbe.trace("target menu #{index}: #{target_data.id.inspect}")
      if AlolaVerdantDenProbe.confirm_sos_targets?(@battle,index,target_data)
        selected = pbFirstTarget(index,target_data)
        AlolaVerdantDenProbe.need(selected.is_a?(Integer) && selected >= 0,
          "engine did not offer a target after SOS")
        AlolaVerdantDenProbe.trace("confirmed engine target after SOS: #{selected}")
        return selected
      end
      super
    end

    def pbSOSJoin(index)
      AlolaVerdantDenProbe.trace("SOS presentation begins")
      value = super
      AlolaVerdantDenProbe.trace("SOS presentation returned")
      value
    end

    def pbEndBattle(result)
      AlolaVerdantDenProbe.ended(@battle,result)
      super
    end
  end

  module SceneAdapter
    def create_battle_scene
      scene = super
      AlolaVerdantDenProbe.active? ? scene.extend(Witness) : scene
    end
  end

  def self.started(battle)
    party = battle.pbParty(1).compact
    need(@battle.nil? && @fixed.equal?(battle) && position == @stand &&
      party.length == 1,"wrong native Verdant battle")
    p = party.first
    if @trainer
      need(battle.trainerBattle? && !battle.wildBattle? && Array(battle.opponent) == [@trainer] &&
        @layers.sort == [:campaign,:story] && p.equal?(@foe),"not the owned grunt")
    else
      need(battle.wildBattle? && !battle.trainerBattle? &&
        (p.equal?(@foe) || p.personalID == @foe.personalID),"not the owned den opponent")
    end
    need([p.species,p.form,p.level] == @expected,"native roster differs: #{[p.species,p.form,p.level].inspect}")
    @live_foe = p
    @battle = battle
  end

  def self.selected_move(battle)
    return MOVE unless @totem_phase
    trace("Totem move selection #{@commands}; chain #{battle.sos_chain.inspect}")
    # A harmless first turn allows the genuine automatic end-of-round SOS call.
    return :SPLASH if @commands == 0
    if @commands == 1
      leader = battle.battlers[1]
      found = battle.battlers.compact.select { |b| b.opposes? && !b.equal?(leader) && !b.fainted? }
      trace("Totem leader=#{leader&.totemBattler.inspect} defense=#{leader&.stages&.[](:DEFENSE).inspect} sos=#{battle.sosBattle.inspect} allies=#{found.length} can_run=#{battle.canRun.inspect} disabled_balls=#{battle.disablePokeBalls.inspect}")
      need(leader && leader.totemBattler && leader.pokemon.equal?(@live_foe) &&
        leader.stages[:DEFENSE] >= 1 && battle.sosBattle && battle.sos_chain == 1 &&
        !battle.canRun && battle.disablePokeBalls && found.one?,
        "Totem aura, rules or automatic SOS were not observed")
      ally = found.first
      p = ally.pokemon
      need(ally.wild? && !ally.totemBattler && !p.equal?(@live_foe) &&
        [p.species,p.form,p.level] == @ally_expected,
        "native SOS ally roster differs: #{[p.species,p.form,p.level].inspect}")
      @live_ally = p
      trace("owned SOS ally: #{[p.species,p.form,p.level].inspect}")
    end
    :SWIFT # engine resolves damage against both foes
  end

  def self.confirm_sos_targets?(battle,index,target_data)
    @totem_phase && @battle.equal?(battle) && index == 0 &&
      # Essentials asks for targets inside the fight-menu yield, before played()
      # counts the current command. The live ally is the gate for this turn.
      @commands >= 1 && @live_ally && target_data.id == :AllNearFoes
  end

  def self.played(battle)
    need(@battle.equal?(battle) && @commands < 18,"unowned den battle input")
    @commands += 1
  end

  def self.ended(battle,decision)
    need(@battle.equal?(battle) && @commands > 0 && decision == battle.decision,
      "native den result does not own the battle")
    @ended = decision
  end

  def self.callback(decision,can_lose)
    return unless active?
    need(@callback.nil? && can_lose.equal?(true) && decision == @ended && position == @stand,
      "wrong native post-battle callback")
    @callback = decision
  end

  def self.interact(den)
    need(@actor && @actors.fetch(den).equal?(@actor) &&
      pbMapInterpreter.get_self.equal?(@actor) && position == @stand,"wrong den actor")
    return claim_prize if den == :ilima_reward
    unless den == ORDER[@wins.length]
      @denied += 1
      return
    end
    @fixed = @battle = @callback = @ended = @live_foe = nil
    @commands = 0
    @layers = []
    @trainer = nil
    @totem_phase = den == :totem
    @live_ally = nil
    @expected = case den
                when :grunt then GRUNT
                when :final then @final_expected
                when :totem then @totem_expected
                else @den_expected
                end
    species,form,level = @expected
    @foe = Pokemon.new(species,level)
    @foe.form = form
    need([@foe.species,@foe.form,@foe.level] == @expected,"den seed roster differs")
    need(!$DEBUG && !BattleCreationHelperMethods.skip_battle? && $game_temp.battle_rules.empty?,
      "unexpected battle skip or lingering rules")
    begin
      if den == :grunt
        @trainer = NPCTrainer.new("Recruta (QA)",@qa_type,0)
        @trainer.party = [@foe]
        @trainer.lose_text = "Fim do teste."
        setBattleRule("single","canlose","cannotrun","noexp","nomoney","noanims","outcomevar",-1)
      elsif @totem_phase
        species,form,level = @ally_expected
        setBattleRule("single","canlose","cannotrun","noexp","nomoney","noanims","outcomevar",-1,
          "sosbattle","totembattle",AURA.dup,"setsospokemon",{species:species,form:form,level:level})
      else
        setBattleRule("single","canlose","noexp","nomoney","noanims","outcomevar",-1)
      end
      @active = true
      trace("native battle becomes active: #{den}")
      result = @trainer ? TrainerBattle.start_core(@trainer) : WildBattle.start_core(@foe)
      trace("native battle returned: #{den} #{result.inspect}")
      need(result == 1 && @ended == 1 && @callback == 1 && @live_foe.fainted? &&
        !$game_temp.player_transferring && position == @stand,"den victory was not confirmed in Game.exe: #{result.inspect}")
      if @totem_phase
        need(@live_ally && @live_ally.fainted?,"player did not defeat the native SOS ally")
        @sos_victories += 1
      end
      @wins << den
    rescue StandardError => e
      trace("native battle exception: #{e.full_message}")
      raise
    ensure
      @active = false
      @trainer = nil
      $game_temp.clear_battle_rules
    end
  end

  def self.inventory
    memo = {}
    GameData::Item.each do |item|
      quantity = $bag.quantity(item.id)
      memo[item.id] = quantity if quantity > 0
    end
    memo
  end

  def self.claim_prize
    if @wins != ORDER || @sos_victories != 1 || @prize
      @prize_denied += 1
      return
    end
    before = $bag.quantity(PRIZE)
    need(before == 0 && $bag.add(PRIZE,1) && $bag.quantity(PRIZE) == before + 1,
      "compiled Normalium Z was not added to the bag exactly once")
    @prize = true
    @route_receipt = Object.new.freeze
  end

  def self.action(scene,den)
    trace("event Action #{den}; wins #{@wins.length}")
    @actor = @actors.fetch(den)
    @stand = @stands.fetch(den)
    need(position == @stand,"event invoked away from its physical stand")
    map = $game_map
    need(map.events.empty?,"unexpected den actor before native Action")
    map.events[@actor.id] = @actor
    $game_player.turn_generic(8)
    need($game_player.check_event_trigger_there([0]) && @actor.starting,"native Action did not start den")
    deadline = System.uptime + 110
    while @actor.starting || pbMapInterpreter.running?
      Graphics.update
      Input.update
      scene.update
      need(System.uptime < deadline,"den Action timed out")
    end
  ensure
    if map && @actor
      need(map.events[@actor.id].equal?(@actor),"den actor displaced")
      map.events.delete(@actor.id)
    end
    @actor = nil
  end

  def self.physical_plan
    expected = [:ilima_reward,*ORDER,:exit]
    out = []
    File.readlines("Data/alola-verdant-physical.txt").each do |line|
      op,a,b,c = line.strip.split(",")
      x,y = [b,c].map { |v| Integer(v,10) }
      if op=="end"
        out << [a.to_sym,[MAP,x,y],[]]
      else
        need(op=="step" && !out.empty?,"bad physical itinerary")
        out.last[2] << [Integer(a,10),x,y]
      end
    end
    need(out.map(&:first)==expected && out.sum { |visit| visit[2].length }==168 &&
      out.all? { |visit| !visit[2].empty? } && out.last[1]==START,"itinerary not certified")
    out
  end

  def self.walk_leg(scene,steps)
    dirs = {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}
    steps.each do |direction,x,y|
      old = position
      dx,dy = dirs.fetch(direction)
      need(old[0]==MAP && [old[1]+dx,old[2]+dy]==[x,y] && !$game_player.through &&
        $game_player.passable?(old[1],old[2],direction),"invalid physical Verdant step #{old.inspect}")
      $game_player.move_generic(direction,true)
      deadline = System.uptime + 12
      settle = 0
      loop do
        Graphics.update
        Input.update
        scene.update
        need(System.uptime < deadline,"Verdant step did not reach #{[x,y].inspect}")
        quiet = !$game_player.moving? && !$game_player.jumping? &&
          !$game_temp.player_transferring && !pbMapInterpreter.running?
        settle = quiet && position==[MAP,x,y] ? settle+1 : 0
        break if settle>=3
      end
      edge = [old[1,2],[x,y]]
      @seams << edge if edge.sort==[[24,25],[24,26]]
      @walked += 1
    end
  end

  def self.quiet?
    !$game_player.moving? && !$game_player.jumping? && !$game_temp.player_transferring &&
      !pbMapInterpreter.running? && !$game_map.events.values.any?(&:starting)
  end

  def self.door_step(direction, dest, scene, allowed=true)
    old=position
    need(quiet? && !$game_player.through,"unstable movement before #{old.inspect}")
    need($game_player.passable?(old[1],old[2],direction)==allowed,
         "engine collision mismatch from #{old.inspect}/#{direction}")
    $game_player.move_generic(direction,true)
    deadline=System.uptime+12
    quiet_ticks=0
    loop do
      Graphics.update
      Input.update
      scene.update
      need(System.uptime<deadline,"expected #{dest.inspect}; actual #{position.inspect}")
      quiet_ticks=position==dest && quiet? ? quiet_ticks+1 : 0
      break if quiet_ticks>=3
    end
  end

  def self.door_seen
    owner,live,stand = @door
    need(owner.equal?($game_map) && owner.events[live.id].equal?(live) &&
      pbMapInterpreter.running? && pbMapInterpreter.get_self.equal?(live) &&
      position==stand && @touches==0,"foreign or duplicate Verdant door event")
    @touches += 1
  end

  def self.cross(stand,face,direction,destination,facing,scene)
    owner = $game_map
    need(position==stand && owner.events.empty? && @door.nil?,"wrong reciprocal door")
    need(!$game_player.passable?(stand[1],stand[2],direction),"solid face was unsealed by terrain")
    event=RPG::Event.new(*face)
    event.id=1
    event.name="Alola QA - ligação recíproca R02/Verdant"
    page=event.pages.fetch(0)
    page.trigger=0
    page.through=true
    page.list=[RPG::EventCommand.new(355,0,["AlolaVerdantDenProbe.door_seen"]),
      RPG::EventCommand.new(201,0,[0,*destination,facing,0]),RPG::EventCommand.new(0,0,[])]
    live=Game_Event.new(owner.map_id,event,owner)
    owner.events[live.id]=live
    @touches=0
    @door=[owner,live,stand]
    $game_player.turn_generic(direction)
    need($game_player.check_event_trigger_there([0]) && live.starting,"native Action failed at solid face")
    deadline=System.uptime+16
    settle=0
    loop do
      Graphics.update
      Input.update
      scene.update
      need(System.uptime<deadline,"native transfer did not arrive: #{position.inspect}")
      settle=quiet? && position==destination ? settle+1 : 0
      break if settle>=3
    end
    need(@touches==1 && $game_player.direction==facing && $game_map.events.empty?,
         "native door did not resolve cleanly")
  ensure
    if live
      need(owner.events[live.id].equal?(live),"door actor ownership changed")
      owner.events.delete(live.id)
    end
    @door=nil
  end

  def self.route_rows
    out = [[],[]]
    blocks = 0
    File.readlines("Data/alola-route02-verdant.txt").each do |row|
      fields = row.strip.split(",").map { |v| Integer(v,10) }
      allow,d,x,y = fields
      need(fields.size==4 && [0,1].include?(allow) && [2,4,6,8].include?(d),"bad Route 2 itinerary")
      blocks += 1 if allow==0
      out[blocks>=2 && allow==1 ? 1 : 0] << fields
    end
    allowed = out.flatten(1).count { |fields| fields.first==1 }
    need(blocks==2 && allowed>0 && allowed<116,
      "Route 2 replay differs from its verified plan")
    out
  end

  def self.walk_route(scene, rows)
    dirs={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}
    rows.each do |allow,d,x,y|
      from = position
      dx,dy=dirs.fetch(d)
      need(from[0]==6011 && (allow==1 ? [from[1]+dx,from[2]+dy]==[x,y] : from==[6011,x,y]),
        "Route 2 traversal is not local")
      door_step(d,[6011,x,y],scene,allow==1)
      if allow==1
        @route_steps+=1
      else
        @door_blocks+=1
        need((@door_blocks==1 && position==UPPER) || (@door_blocks==2 && position==ROUTE_LIP),
          "wrong closed external threshold")
        if position==UPPER
          need(!try_route3(Object.new,scene) && position==UPPER,"Route 3 opened before the trial")
        end
      end
    end
  end

  def self.try_route3(receipt,scene)
    return false unless position==UPPER
    unless @route_receipt && @route_receipt.equal?(receipt) && !@route3_used &&
        @wins==ORDER && @sos_victories==1 && @prize && $bag.quantity(PRIZE)==1
      @route3_refusals += 1
      return false
    end
    cross(UPPER,[22,0],8,ROUTE3_ARRIVAL,6,scene)
    @route3_used = true
    true
  end

  def self.meadow_pass?(receipt,scene)
    return false unless receipt && @route_receipt.equal?(receipt) && @route3_used &&
      @wins==ORDER && @sos_victories==1 && @prize && $bag.quantity(PRIZE)==1 &&
      position==MEADOW_LIP && !@meadow_used
    cross(MEADOW_LIP,[35,0],8,MEADOW_LAND,4,scene)
    @meadow_used=true
    true
  end

  def self.prove_meadow(scene,edition,nonce,saves)
    need(position==FORK && @route3_used && quiet? && @route_receipt,
      "physical Route 3 admission missing")
    stood=$player.party.first
    prior=Marshal.dump($bag)
    steps=File.readlines("Data/alola-verdant-meadow-itinerary.csv",chomp:true)
    need(steps.length==53,"wrong native Meadow itinerary")
    @meadow_used=false
    # Verdant remains under 300 steps by itself. Only the extension needs
    # this exact disposable callback suspended; all other save guards stay on.
    suspended=EventHandlers.remove(:on_player_step_taken,:auto_save)
    need(suspended.instance_of?(Proc) &&
      File.basename(suspended.source_location.fetch(0)).include?("Auto Multi Save.rb"),
      "verified step autosave callback missing")
    waypoint=false
    steps.each do |row|
      fields=row.split(",").map { |n| Integer(n,10) }
      d,x,y=fields
      dx,dy={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.fetch(d)
      mid,cx,cy=position
      need(fields.length==3 && mid==6012 && [cx+dx,cy+dy]==[x,y],"non-local Meadow walk")
      door_step(d,[6012,x,y],scene)
      waypoint=true if position==[6012,19,7]
    end
    need(position==MEADOW_LIP && waypoint && $game_map.events.empty?,
      "north flank or Meadow threshold was not reached")
    door_step(8,MEADOW_LIP,scene,false)
    need(!meadow_pass?(Object.new,scene) && position==MEADOW_LIP && Marshal.dump($bag)==prior,
      "forged trial receipt was allowed")
    need(meadow_pass?(@route_receipt,scene) && position==MEADOW_LAND &&
      $game_map.events.empty? && $player.party.first.equal?(stood) && Marshal.dump($bag)==prior &&
      Dir.empty?(saves),"Meadow did not receive the same native player and trial prize")
    side=edition.downcase
    File.binwrite("Data/alola-verdant-meadow-#{side}.txt",
      [nonce,MEADOW,edition,steps.length,1,1,1,*position,0].join(","))
    AlolaVerdantSeawardQA.prove(scene,edition,nonce,saves,@route_receipt,stood)
  ensure
    EventHandlers.add(:on_player_step_taken,:auto_save,suspended) if suspended
  end

  def self.prove(saves,edition)
    AlolaHomeNative.start_isolated_home
    nonce = ENV.fetch("BLUE_ALOLA_HOME6027_NONCE")
    starter,@den_expected,@final_expected,@totem_expected,@ally_expected = CASES.fetch(edition)
    pick = AlolaStarterTransaction::STARTERS.index(starter.to_s)
    need(pick && AlolaStarterEvent.begin_journey(edition,nonce),"missing disposable journey")
    AlolaHomeNative.visit_route
    AlolaHomeNative.script_choices([pick])
    AlolaHomeNative.with_action(saves) { |event| AlolaHomeNative.action(event,:granted) }
    chosen = $player.party.first
    need(chosen && chosen.species == starter && BlueCampaign.active? && BlueStory.story?,
      "starter or campaign context not confirmed")
    chosen.level = 60
    chosen.calc_stats
    chosen.heal
    chosen.moves = [MOVE,:SPLASH,:SWIFT].map { |id| Pokemon::Move.new(id) }
    $map_factory.setup(ROUTE_START[0])
    $game_player.moveto(*ROUTE_START[1..])
    need(position==ROUTE_START && $game_map.events.empty?,"wrong Route 2 start")
    route3 = load_data("Data/Map6012.rxdata")
    need([route3.width,route3.height]==[43,29] && route3.events.empty?,"wrong sealed Route 3 map")
    terrain = load_data("Data/Map6032.rxdata")
    need([terrain.width,terrain.height]==[44,58] && terrain.events.empty?,"Verdant is not the sealed candidate")
    @qa_type = QA_TYPES.find { |id| GameData::TrainerType.exists?(id) }
    need(@qa_type,"no placeholder grunt trainer class")
    item = GameData::Item.try_get(PRIZE)
    need(item && item.is_key_item? && item.has_flag?("ZCrystal"),"compiled Normalium Z is unavailable or incorrect")
    visits = physical_plan
    @stands = visits.to_h { |visit| [visit[0],visit[1]] }
    old_scene = $scene
    scene = Scene_Map.new
    $scene = scene
    $game_system.encounter_disabled = true
    @commands = @denied = @sos_victories = @prize_denied = 0
    @prize = false
    @route_receipt = nil
    @route3_used = false
    @route3_refusals = @route3_steps = 0
    @wins = []
    BattleCreationHelperMethods.singleton_class.prepend(SceneAdapter)
    EventHandlers.add(:on_end_battle,:blue_alola_verdant_qa,proc { |d,lose| callback(d,lose) })
    scene.send(:createSpritesets)
    Graphics.transition(0)
    bag = Marshal.dump($bag)
    contents = inventory
    map = nil
    joined = nil
    AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
      @route_steps = @door_blocks = @warps = 0
      forward,backward = route_rows
      walk_route(scene,forward)
      need(position==ROUTE_LIP && @door_blocks==2,"cave or R03 closure did not hold")
      cross(ROUTE_LIP,[36,2],8,START,8,scene)
      @warps += 1
      map = $game_map
      @actors = (ORDER + [:ilima_reward]).each_with_index.to_h do |den,index|
        _,x,y = @stands.fetch(den)
        event = RPG::Event.new(x,y-1)
        event.id = 71 + index
        event.name = "Alola QA - ator neutro #{den}"
        page = event.pages.fetch(0)
        page.graphic.character_name = "AlolaNeutralQASprite"
        page.trigger = 0
        page.list = [RPG::EventCommand.new(355,0,["AlolaVerdantDenProbe.interact(:#{den})"]),
          RPG::EventCommand.new(0,0,[])]
        [den,Game_Event.new(MAP,event,map)]
      end
      @walked = 0
      @seams = []
      visits.each do |role,stand,steps|
        walk_leg(scene,steps)
        need(position==stand,"physical landmark differs: #{role}")
        case role
        when :ilima_reward
          action(scene,role)
          need(@prize_denied == 1 && Marshal.dump($bag) == bag,"early Ilima changed the bag")
        when :exit
          next
        else
          previous = @battle
          action(scene,role)
          idx = ORDER.index(role)
          need(@wins==ORDER.take(idx+1) && @battle && !@battle.equal?(previous),
            "physical actor did not open its own native battle: #{role}")
          last = @battle
          action(scene,role)
          need(@denied==idx+1 && @battle.equal?(last),"physical actor opened twice: #{role}")
        end
      end
      need(position==START && @walked==168 && @seams==[[[24,26],[24,25]],[[24,25],[24,26]]],
        "did not reach the arena and return along the certified cave")
      # Ilima stands three steps north of the sealed entrance; the prize
      # interaction reuses the same owned actor at that exact physical stand.
      # Walk to it and back along the first tested leg, without moving the actor.
      route = visits.first[2]
      walk_leg(scene,route)
      need(@wins==ORDER && @sos_victories==1 && Marshal.dump($bag)==bag,"victory prerequisites drifted")
      action(scene,:ilima_reward)
      need(@prize && $bag.quantity(PRIZE)==1,"physical Ilima did not give the crystal")
      granted = Marshal.dump($bag)
      action(scene,:ilima_reward)
      need(@prize_denied==2 && Marshal.dump($bag)==granted &&
        inventory==contents.merge(PRIZE=>1),"duplicate prize or other bag changes")
      inverse = {2=>8,4=>6,6=>4,8=>2}
      prior = [START[1,2],*route.map { |step| step[1,2] }]
      back = route.each_with_index.to_a.reverse.map { |step,idx| [inverse.fetch(step[0]),*prior[idx]] }
      walk_leg(scene,back)
      need(position==START && @walked==174,"prize detour did not return to the sealed entrance")
      door_step(2,START,scene,false)
      @door_blocks += 1
      cross(START,[22,57],2,ROUTE_LIP,2,scene)
      @warps += 1
      walk_route(scene,backward)
      need(position==UPPER && @warps==2 && @door_blocks==3 && @route3_refusals==1 &&
        $game_map.events.empty? && $bag.quantity(PRIZE)==1,"crystal or guarded roundtrip did not survive the return")
      need(!try_route3(Object.new,scene) && position==UPPER && @route3_refusals==2,
        "the bag item alone permitted a forged passage")
      need(try_route3(@route_receipt,scene) && position==ROUTE3_ARRIVAL,"owned trial did not allow Route 3")
      @warps+=1
      (2..9).each do |x|
        door_step(6,[6012,x,14],scene)
        @route3_steps+=1
      end
      need($bag.quantity(PRIZE)==1 && @route_steps+@walked+@route3_steps<300 &&
        File.exist?("Data/Map6036.rxdata") && load_data("Data/Map6036.rxdata").events.empty? &&
        File.exist?("Data/Map6037.rxdata") && load_data("Data/Map6037.rxdata").events.empty?,
        "Route 3 arrival changed the bag or loaded an unexpected cave event")
      joined = prove_meadow(scene,edition,nonce,saves)
    end
    need(map.events.empty? && Dir.empty?(saves) && $bag.quantity(PRIZE) == 1 && $player.party.first.equal?(chosen),
      "den wrote a save, replaced starter or gave an item")
    case ENV["BLUE_ALOLA_MELEMELE_SAVE"]
    when "1"
      AlolaMelemeleSaveQA.save!(saves,edition,starter,nonce,joined.persisted_progress)
    when "auto"
      AlolaMelemeleSaveQA.autosave!(saves,edition,starter,nonce,joined.persisted_progress,scene)
    end
    phase = ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,MARK,edition,*@den_expected,*GRUNT,*@final_expected,*@totem_expected,*@ally_expected,@wins.length,@denied,@sos_victories,$bag.quantity(PRIZE),@prize_denied,@walked,@route_steps,@warps,@door_blocks,@route3_refusals,@route3_steps,0].join(","))
  ensure
    EventHandlers.remove(:on_end_battle,:blue_alola_verdant_qa)
    scene.send(:disposeSpritesets) if scene
    $scene = old_scene if old_scene
  end
end

module AlolaHomeNative
  class << self
    alias_method :verdant_baseline, :run
  end
  def self.run
    phase = ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
    return verdant_baseline if phase == "baseline"
    profile = File.realpath(ENV.fetch("BLUE_ALOLA_HOME6027_PROFILE"))
    saves = File.realpath(File.join(profile,"saves"))
    edition = ENV.fetch("BLUE_ALOLA_VERDANT_EDITION")
    nonce = ENV.fetch("BLUE_ALOLA_HOME6027_NONCE")
    reopen = phase == "reopen_#{edition.downcase}" && ["1","auto"].include?(ENV["BLUE_ALOLA_MELEMELE_SAVE"])
    need(AlolaVerdantDenProbe::CASES.key?(edition) && nonce.match?(/\A[0-9a-f]{24}\z/) &&
      (reopen || (phase == "verdant_#{edition.downcase}" && Dir.empty?(saves))) &&
      File.dirname(saves).casecmp?(profile),"not a disposable den profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    AlolaIkiSeamSaveBoundary.install!
    if reopen
      AlolaMelemeleSaveQA.reopen!(saves,edition,AlolaVerdantDenProbe::CASES.fetch(edition).first,nonce,phase)
    else
      AlolaVerdantDenProbe.prove(saves,edition)
    end
  end
end
