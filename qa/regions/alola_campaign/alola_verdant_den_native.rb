# frozen_string_literal: true
require_relative "alola_starter_logic_native"

# The den is a QA actor on a blank reference map, not an installed encounter.
module AlolaVerdantDenProbe
  MAP = 6032
  STAND = [MAP,12,12].freeze
  DENS = [:first,:second].freeze
  MOVE = :TACKLE
  MARK = "ALOLA_AL01AQ_NATIVE_VERDANT_TWO_DENS_OK"
  CASES = {
    "ULTRA_SUN" => [:ROWLET,:YUNGOOS,0,11].freeze,
    "ULTRA_MOON" => [:LITTEN,:RATTATA,1,11].freeze
  }.freeze

  def self.need(ok,message); raise message unless ok; end
  def self.position; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.active?; @active.equal?(true); end

  # Preserve ordinary wild scaling except for this actor's one exact battle in QA.
  def self.keep_fixed_den?(battle,args)
    return false unless active? && position == STAND && @actor &&
      pbMapInterpreter.get_self.equal?(@actor) && $game_map.events[@actor.id].equal?(@actor) &&
      args[4].nil? && args[2].is_a?(Array) && args[2].length == 1 && args[2].first.equal?(@foe) &&
      $game_temp.battle_rules["canLose"].equal?(true)
    need(@fixed.nil?,"den scaler exception used twice")
    @fixed = battle
    true
  end

  module Witness
    def pbStartBattle(battle)
      super
      AlolaVerdantDenProbe.started(battle)
    end

    def pbCommandMenu(*); 0; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(text,&animation); pbDisplayMessage(text,true,&animation); end

    def pbFightMenu(index,*)
      slot = @battle.battlers[index].moves.index { |m| m && m.id == MOVE }
      AlolaVerdantDenProbe.need(!slot.nil? && (yield slot),"den attack unavailable")
      AlolaVerdantDenProbe.played(@battle)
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
    need(@battle.nil? && @fixed.equal?(battle) && battle.wildBattle? && !battle.trainerBattle? &&
      position == STAND && party.length == 1,"wrong native den battle")
    p = party.first
    need((p.equal?(@foe) || p.personalID == @foe.personalID) &&
      [p.species,p.form,p.level] == @expected,"native den roster differs: #{[p.species,p.form,p.level].inspect}")
    @live_foe = p
    @battle = battle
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
    unless den == DENS[@wins.length]
      @denied += 1
      return
    end
    @fixed = @battle = @callback = @ended = @live_foe = nil
    @commands = 0
    species,form,level = @expected
    @foe = Pokemon.new(species,level)
    @foe.form = form
    need([@foe.species,@foe.form,@foe.level] == @expected,"den seed roster differs")
    need(!$DEBUG && !BattleCreationHelperMethods.skip_battle? && $game_temp.battle_rules.empty?,
      "unexpected battle skip or lingering rules")
    begin
      setBattleRule("single","canlose","noexp","nomoney","noanims","outcomevar",-1)
      @active = true
      result = WildBattle.start_core(@foe)
      need(result == 1 && @ended == 1 && @callback == 1 && @live_foe.fainted? &&
        !$game_temp.player_transferring && position == STAND,"den victory was not confirmed in Game.exe: #{result.inspect}")
      @wins << den
    ensure
      @active = false
      $game_temp.clear_battle_rules
    end
  end

  def self.action(scene,den)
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
    selected = CASES.fetch(edition)
    starter = selected.first
    @expected = selected.drop(1)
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
    chosen.moves = [Pokemon::Move.new(MOVE)]
    $map_factory.setup(MAP)
    $game_player.moveto(*STAND[1..])
    map = $game_map
    need(position == STAND && map.events.empty? &&
      [6011,6012].none? { |id| File.exist?(format("Data/Map%03d.rxdata",id)) },"den is not isolated")
    @actors = DENS.each_with_index.to_h do |den,index|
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
    @commands = @denied = 0
    @wins = []
    BattleCreationHelperMethods.singleton_class.prepend(SceneAdapter)
    EventHandlers.add(:on_end_battle,:blue_alola_verdant_qa,proc { |d,lose| callback(d,lose) })
    scene.send(:createSpritesets)
    Graphics.transition(0)
    bag = Marshal.dump($bag)
    AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
      action(scene,:second)
      need(@wins.empty? && @denied == 1 && @battle.nil?,"second den opened early")
      action(scene,:first)
      need(@wins == [:first] && @commands > 0,"first den not won")
      first_battle = @battle
      action(scene,:first)
      need(@denied == 2 && @battle.equal?(first_battle),"first den opened twice")
      action(scene,:second)
      need(@wins == DENS && @commands > 0 && !@battle.equal?(first_battle),"second den not won independently")
      second_battle = @battle
      action(scene,:second)
      need(@denied == 3 && @battle.equal?(second_battle),"second den opened twice")
    end
    need(map.events.empty? && Dir.empty?(saves) && Marshal.dump($bag) == bag && $player.party.first.equal?(chosen),
      "den wrote a save, replaced starter or gave an item")
    phase = ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,MARK,edition,*@expected,@wins.length,@denied,0].join(","))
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
