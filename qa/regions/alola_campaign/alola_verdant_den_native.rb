# frozen_string_literal: true
require_relative "alola_starter_logic_native"

# The den is a QA actor on a blank reference map, not an installed encounter.
module AlolaVerdantDenProbe
  MAP = 6032
  STAND = [MAP,12,12].freeze
  ORDER = [:first,:second,:grunt,:final,:totem].freeze
  AURA = [:DEFENSE,1].freeze
  GRUNT = [:DROWZEE,0,11].freeze
  PRIZE = :NORMALIUMZ
  QA_TYPES = [:YOUNGSTER,:LASS,:ALOLAN_USUM_HAU].freeze
  MOVE = :TACKLE
  MARK = "ALOLA_AL01AU_NATIVE_VERDANT_NORMALIUM_OK"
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
    return false unless active? && @trainer.nil? && position == STAND && @actor &&
      pbMapInterpreter.get_self.equal?(@actor) && $game_map.events[@actor.id].equal?(@actor) &&
      args[4].nil? && args[2].is_a?(Array) && args[2].length == 1 && args[2].first.equal?(@foe) &&
      $game_temp.battle_rules["canLose"].equal?(true)
    need(@fixed.nil?,"den scaler exception used twice")
    @fixed = battle
    true
  end

  def self.keep_fixed_grunt?(layer,battle,args)
    return false unless active? && @trainer && @actor.equal?(@actors[:grunt]) &&
      position == STAND && pbMapInterpreter.get_self.equal?(@actor) &&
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
    need(@battle.nil? && @fixed.equal?(battle) && position == STAND &&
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
    need(@callback.nil? && can_lose.equal?(true) && decision == @ended && position == STAND,
      "wrong native post-battle callback")
    @callback = decision
  end

  def self.interact(den)
    need(@actor && @actors.fetch(den).equal?(@actor) &&
      pbMapInterpreter.get_self.equal?(@actor) && position == STAND,"wrong den actor")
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
        !$game_temp.player_transferring && position == STAND,"den victory was not confirmed in Game.exe: #{result.inspect}")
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
    $game_player.moveto(*STAND[1..])
    map = $game_map
    need(position == STAND && map.events.empty? &&
      [6011,6012].none? { |id| File.exist?(format("Data/Map%03d.rxdata",id)) },"den is not isolated")
    @qa_type = QA_TYPES.find { |id| GameData::TrainerType.exists?(id) }
    need(@qa_type,"no placeholder grunt trainer class")
    item = GameData::Item.try_get(PRIZE)
    need(item && item.is_key_item? && item.has_flag?("ZCrystal"),"compiled Normalium Z is unavailable or incorrect")
    @actors = (ORDER + [:ilima_reward]).each_with_index.to_h do |den,index|
      event = RPG::Event.new(12,11)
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
      action(scene,:ilima_reward)
      need(@prize_denied == 1 && Marshal.dump($bag) == bag,"early Ilima changed the bag")
      action(scene,:totem)
      need(@wins.empty? && @denied == 1 && @battle.nil?,"Totem opened before the trial")
      action(scene,:final)
      need(@wins.empty? && @denied == 2 && @battle.nil?,"final den opened before the trial")
      action(scene,:grunt)
      need(@wins.empty? && @denied == 3 && @battle.nil?,"grunt opened before the dens")
      action(scene,:second)
      need(@wins.empty? && @denied == 4 && @battle.nil?,"second den opened early")
      action(scene,:first)
      need(@wins == [:first] && @commands > 0,"first den not won")
      first_battle = @battle
      action(scene,:first)
      need(@denied == 5 && @battle.equal?(first_battle),"first den opened twice")
      action(scene,:grunt)
      need(@denied == 6 && @battle.equal?(first_battle),"grunt opened after only one den")
      action(scene,:second)
      need(@wins == ORDER.take(2) && @commands > 0 && !@battle.equal?(first_battle),"second den not won independently")
      second_battle = @battle
      action(scene,:second)
      need(@denied == 7 && @battle.equal?(second_battle),"second den opened twice")
      action(scene,:final)
      need(@denied == 8 && @battle.equal?(second_battle),"final den opened before the grunt")
      action(scene,:grunt)
      need(@wins == ORDER.take(3) && @commands > 0 && !@battle.equal?(second_battle),"player did not defeat the grunt in a distinct battle")
      grunt_battle = @battle
      action(scene,:grunt)
      need(@denied == 9 && @battle.equal?(grunt_battle),"grunt opened twice")
      action(scene,:ilima_reward)
      need(@prize_denied == 2 && Marshal.dump($bag) == bag,"grunt unlocked the prize")
      action(scene,:totem)
      need(@denied == 10 && @battle.equal?(grunt_battle),"Totem opened before the final den")
      action(scene,:final)
      need(@wins == ORDER.take(4) && @commands > 0 && !@battle.equal?(grunt_battle),
        "ending the Skull battle did not unlock an independent final den")
      final_battle = @battle
      action(scene,:final)
      need(@denied == 11 && @battle.equal?(final_battle),"final den opened twice")
      action(scene,:totem)
      need(@wins == ORDER && @sos_victories == 1 && !@battle.equal?(final_battle),
        "Totem account lacks the genuine ally and its defeat")
      totem_battle = @battle
      action(scene,:totem)
      need(@denied == 12 && @sos_victories == 1 && @battle.equal?(totem_battle),"Totem opened twice")
      need(Marshal.dump($bag) == bag,"Totem victory itself changed the bag")
      action(scene,:ilima_reward)
      need(@prize && @prize_denied == 2 && $bag.quantity(PRIZE) == 1,"Ilima did not give the compiled crystal")
      granted = Marshal.dump($bag)
      action(scene,:ilima_reward)
      need(@prize_denied == 3 && Marshal.dump($bag) == granted,"duplicate Ilima changed the bag")
      need(inventory == contents.merge(PRIZE => 1),"Ilima changed something else in the bag")
    end
    need(map.events.empty? && Dir.empty?(saves) && $bag.quantity(PRIZE) == 1 && $player.party.first.equal?(chosen),
      "den wrote a save, replaced starter or gave an item")
    phase = ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,MARK,edition,*@den_expected,*GRUNT,*@final_expected,*@totem_expected,*@ally_expected,@wins.length,@denied,@sos_victories,$bag.quantity(PRIZE),@prize_denied,0].join(","))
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
