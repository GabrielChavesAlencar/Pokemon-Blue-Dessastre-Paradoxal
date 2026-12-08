# frozen_string_literal: true
require_relative "alola_starter_logic_native"

# The den is a QA actor on a blank reference map, not an installed encounter.
module AlolaVerdantDenProbe
  MAP = 6032
  START = [MAP,22,56].freeze
  ORDER = [:first,:second,:grunt,:final,:totem].freeze
  AURA = [:DEFENSE,1].freeze
  GRUNT = [:DROWZEE,0,11].freeze
  PRIZE = :NORMALIUMZ
  QA_TYPES = [:YOUNGSTER,:LASS,:ALOLAN_USUM_HAU].freeze
  MOVE = :TACKLE
  MARK = "ALOLA_AL01AX_NATIVE_VERDANT_TRIAL_ON_TERRAIN_OK"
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
    $map_factory.setup(MAP)
    $game_player.moveto(*START[1..])
    map = $game_map
    terrain = load_data("Data/Map6032.rxdata")
    need(position == START && [terrain.width,terrain.height]==[44,58] && map.events.empty? &&
      [6011,6012].none? { |id| File.exist?(format("Data/Map%03d.rxdata",id)) },"den is not isolated")
    @qa_type = QA_TYPES.find { |id| GameData::TrainerType.exists?(id) }
    need(@qa_type,"no placeholder grunt trainer class")
    item = GameData::Item.try_get(PRIZE)
    need(item && item.is_key_item? && item.has_flag?("ZCrystal"),"compiled Normalium Z is unavailable or incorrect")
    visits = physical_plan
    @stands = visits.to_h { |visit| [visit[0],visit[1]] }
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
    old_scene = $scene
    scene = Scene_Map.new
    $scene = scene
    $game_system.encounter_disabled = true
    @commands = @denied = @sos_victories = @prize_denied = 0
    @prize = false
    @wins = []
    BattleCreationHelperMethods.singleton_class.prepend(SceneAdapter)
    EventHandlers.add(:on_end_battle,:blue_alola_verdant_qa,proc { |d,lose| callback(d,lose) })
    scene.send(:createSpritesets)
    Graphics.transition(0)
    bag = Marshal.dump($bag)
    contents = inventory
    AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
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
    end
    need(map.events.empty? && Dir.empty?(saves) && $bag.quantity(PRIZE) == 1 && $player.party.first.equal?(chosen),
      "den wrote a save, replaced starter or gave an item")
    phase = ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,MARK,edition,*@den_expected,*GRUNT,*@final_expected,*@totem_expected,*@ally_expected,@wins.length,@denied,@sos_victories,$bag.quantity(PRIZE),@prize_denied,@walked,0].join(","))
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
    need(AlolaVerdantDenProbe::CASES.key?(edition) && phase == "verdant_#{edition.downcase}" &&
      File.dirname(saves).downcase == profile.downcase && Dir.empty?(saves),"not a disposable den profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    AlolaIkiSeamSaveBoundary.install!
    AlolaVerdantDenProbe.prove(saves,edition)
  end
end
