# frozen_string_literal: true
require_relative "alola_starter_logic_native"
require_relative "alola_first_hau_gate"
require_relative "alola_hau_scaler_exemption"

module AlolaHauBattleProbe
  SITE=AlolaFirstHauGate::APPROACH
  TYPE=AlolaFirstHauGate::TYPE
  MARKER="ALOLA_AL01I_FIRST_HAU_NATIVE_OUTCOMES_OK"
  CHARACTER="NPC_USUM_Hau"

  def self.need(ok,msg); raise msg unless ok; end
  def self.position; [$game_map.map_id,$game_player.x,$game_player.y]; end

  def self.owns_result?(proof)
    !!(proof && @gate && @gate.result.equal?(proof) && @receipt.equal?(proof))
  end
  def self.active; @active; end
  def self.move; @move; end

  def self.with_owned_result(proof)
    need(owns_result?(proof),"foreign first Hau continuation")
    yield @gate
  end

  module WitnessScene
    def pbStartBattle(battle)
      super
      AlolaHauBattleProbe.start(battle)
    end

    def pbCommandMenu(*); 0; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(text,&animation); pbDisplayMessage(text,true,&animation); end

    def pbFightMenu(index,*)
      slot=@battle.battlers[index].moves.index { |m| m && m.id==AlolaHauBattleProbe.move }
      AlolaHauBattleProbe.need(slot && (yield slot),"expected native move input")
      AlolaHauBattleProbe.command(@battle)
    end

    def pbEndBattle(result)
      AlolaHauBattleProbe.finish(@battle,result)
      super
    end
  end

  module SceneAdapter
    def create_battle_scene
      scene=super
      return scene unless AlolaHauBattleProbe.active
      AlolaHauBattleProbe.need(scene.is_a?(Battle::Scene),"not a native battle scene")
      scene.extend(WitnessScene)
    end
  end

  def self.start(battle)
    scope=Thread.current[AlolaFirstHauRoster::STATE_KEY]
    need(scope && scope.battle.equal?(battle) && scope.layers.sort==[:campaign,:story] &&
         BlueStory.story? && BlueCampaign.active?,"owned scaler fence not used")
    party=battle.pbParty(1).compact.map { |p| [p.species,p.level,p.gender,p.ability_id,p.item_id,p.moves.map(&:id)] }
    opp=Array(battle.opponent)
    need(opp==[@foe] && @gate.witness_start(battle,opp.first.trainer_type,party,true),"unexpected first Hau roster")
    @battle=battle
  end

  def self.command(battle)
    need(@battle.equal?(battle) && @commands<36,"non-native or excessive commands")
    @commands+=1
  end

  def self.finish(battle, result)
    need(@battle.equal?(battle) && result==battle.decision && @commands.positive? &&
         [1,2].include?(result),"unowned or invalid native battle ending")
    @finished=result
  end

  def self.callback(raw,can_lose)
    return unless @active
    need(can_lose.equal?(true) && raw==@finished && @gate.witness_callback(@battle,raw,position),
         "after-battle callback or no-blackout witness missing")
  end

  def self.mount
    need($game_map.events.empty? && File.file?("Graphics/Characters/#{CHARACTER}.png") &&
      File.file?("Graphics/Trainers/#{TYPE}.png") && GameData::TrainerType.exists?(TYPE),
      "approved original actor or trainer type missing")
    e=RPG::Event.new(8,5)
    e.id=2
    e.name="Alola QA - primeiro Hau Rota 1"
    page=e.pages.fetch(0)
    page.graphic.character_name=CHARACTER
    page.graphic.direction=4
    page.direction_fix=true
    page.trigger=0
    page.list=[RPG::EventCommand.new(355,0,[AlolaFirstHauRoster::CALLBACK]),RPG::EventCommand.new(0,0,[])]
    event=Game_Event.new(6010,e,$game_map)
    $game_map.events[2]=event
    event
  end

  def self.party_snapshot
    $player.party.map { |mon| [mon,mon.hp,mon.totalhp] }
  end

  def self.interact
    ev=pbMapInterpreter.get_self
    owns=AlolaFirstHauRoster.actor_owned?($game_map,$game_player,pbMapInterpreter,ev)
    @response=@gate.offer(position:position,facing:$game_player.direction,accepted:@accept,owned_actor:owns)
    return unless @response==:accepted

    original=party_snapshot
    $player.party.each(&:heal)
    need(@gate.witness_heal(original,party_snapshot),"Kukui heal did not touch the same party")
    species,level,gender,ability,item,moves=@gate.expected_party
    mon=Pokemon.new(species,level)
    mon.gender=gender
    mon.ability=ability
    mon.item=item
    mon.moves=moves.map { |m| Pokemon::Move.new(m) }
    @foe=NPCTrainer.new("Hau",TYPE,@variant)
    @foe.party=[mon]
    @foe.lose_text="Fim do teste de batalha."
    saved_rules=$game_temp.battle_rules.dup
    need(saved_rules.empty?,"unowned rules pending")
    setBattleRule("single","canlose","cannotrun","noexp","nomoney","noanims","outcomevar",-1)
    need($game_temp.battle_rules["outcomeVar"]==-1 && $game_temp.battle_rules["canLose"].equal?(true),
      "scratch no-blackout rule unavailable")
    attempt=AlolaFirstHauRoster::Attempt.new(match:AlolaFirstHauRoster::MATCH,edition:@edition.to_sym,
      starter:@starter.to_sym,status: :first_rival_pending,receipt:nil,accepted:true,owner_event:ev,used:false)
    @active=true
    raw=AlolaFirstHauRoster.with_attempt(map:$game_map,player:$game_player,interpreter:pbMapInterpreter,
      event:ev,attempt:attempt,trainer:@foe) { TrainerBattle.start_core(@foe) }
    need(attempt.used.equal?(true) && !Thread.current[AlolaFirstHauRoster::STATE_KEY],"roster scope leaked")
    @receipt=@gate.witness_return(@battle,raw,position,
      blackout:($game_temp.player_transferring || $player.party.all?(&:fainted?)))
    need(@receipt && @receipt==@gate.result,"native outcome did not issue the correct receipt")
  ensure
    @active=false
    if saved_rules
      $game_temp.clear_battle_rules
      saved_rules.each { |k,v| $game_temp.battle_rules[k]=v }
    end
  end

  def self.action(event, scene)
    @response=nil
    need(position==SITE && !event.starting && !pbMapInterpreter.running?,"wrong Hau approach")
    $game_player.turn_generic(6)
    need($game_player.check_event_trigger_there([0]) && event.starting,"Action did not start Hau")
    deadline=System.uptime+145
    loop do
      Graphics.update
      Input.update
      scene.update
      need(System.uptime<deadline,"Hau action timed out")
      break unless event.starting || pbMapInterpreter.running?
    end
    need(position==SITE && !$game_temp.player_transferring && @response,"Hau moved the player or lost response")
  end

  # Uses the caller's existing player, map scene and write-denial fence.
  def self.battle_on_route(scene,starter,outcome)
    @starter=starter
    @variant=AlolaStarterTransaction::STARTERS.index(starter)
    need(@variant && %w[win loss].include?(outcome) && position==SITE &&
      $scene.equal?(scene) && AlolaIkiSeamSaveBoundary.active,"invalid witnessed first Hau case")
    @edition=@variant==1 ? "ULTRA_MOON" : "ULTRA_SUN"
    starter_receipt=AlolaStarterEvent.receipt
    need(starter_receipt && starter_receipt["species"]==starter &&
      $player.party.one? && $player.party.first.species==starter.to_sym,"missing actual starter gift")
    @gate=AlolaFirstHauGate.new(owner:starter_receipt.fetch("owner"),edition:@edition,starter_receipt:starter_receipt)
    need(BlueStory.story? && BlueCampaign.active? && !$DEBUG && !BattleCreationHelperMethods.skip_battle?,
         "native campaign inactive or battle skip enabled")
    chosen=$player.party.first
    # Only the player's test strength/moves vary. The opponent is exact USUM
    # and the game computes the result; neither damage nor decision is mocked.
    chosen.level=outcome=="win" ? 50 : 1
    chosen.calc_stats
    @move=outcome=="win" ? [:LEAFAGE,:SCRATCH,:WATERGUN].fetch(@variant) : :GROWL
    chosen.moves=[Pokemon::Move.new(@move)]
    chosen.hp=1
    event=mount
    owner=$game_map
    BattleCreationHelperMethods.singleton_class.prepend(SceneAdapter)
    EventHandlers.add(:on_end_battle,:blue_alola_first_hau_gate_qa,proc { |d,lose| callback(d,lose) })
    @commands=0
    @accept=false
    action(event,scene)
    need(@response==:declined && @commands==0 && chosen.hp==1 && @gate.result.nil?,
         "decline healed the party or advanced")
    @accept=true
    action(event,scene)
    need(@receipt && @receipt["outcome"]==outcome && @receipt["starter"]==starter,
         "native battle did not produce the expected directional outcome")
    moves=@commands
    action(event,scene)
    need(@response==:already_completed && moves==@commands && @receipt.equal?(@gate.result) &&
      $player.party.first.equal?(chosen),"repeat re-ran the duel or replaced the partner")
    @receipt
  ensure
    EventHandlers.remove(:on_end_battle,:blue_alola_first_hau_gate_qa)
    need(owner.events.delete(2).equal?(event),"Hau event owner drifted") if event
  end

  def self.exercise(nonce,_profile,saves,starter,outcome)
    variant=AlolaStarterTransaction::STARTERS.index(starter)
    need(variant && %w[win loss].include?(outcome),"invalid native case selection")
    edition=variant==1 ? "ULTRA_MOON" : "ULTRA_SUN"
    AlolaHomeNative.start_isolated_home
    need(AlolaStarterEvent.begin_journey(edition,nonce),"native scratch Alola new-game authority absent")
    AlolaHomeNative.visit_route
    AlolaHomeNative.script_choices([variant])
    AlolaHomeNative.with_action(saves) { |ev| AlolaHomeNative.action(ev,:granted) }
    $game_player.moveto(*SITE[1..])
    original_scene=$scene
    scene=Scene_Map.new
    $scene=scene
    $game_system.encounter_disabled=true
    scene.send(:createSpritesets)
    Graphics.transition(0)
    AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
      battle_on_route(scene,starter,outcome)
    end
    need(Dir.empty?(saves),"battle wrote a save")
    File.binwrite("Data/alola-home6027-hau_#{starter.downcase}_#{outcome}.txt",[nonce,MARKER,starter,outcome].join(","))
  ensure
    scene.send(:disposeSpritesets) if scene
    $scene=original_scene if original_scene
  end
end

module BlueAlolaFirstHau
  def self.interact; AlolaHauBattleProbe.interact; end
end

module AlolaHomeNative
  class << self
    alias_method :prior_starter_logic_run, :run
  end

  def self.run
    phase=ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
    return prior_starter_logic_run if phase=="baseline"
    profile=File.realpath(ENV.fetch("BLUE_ALOLA_HOME6027_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    starter=ENV.fetch("BLUE_ALOLA_STARTER")
    outcome=ENV.fetch("BLUE_ALOLA_HAU_TARGET")
    nonce=ENV.fetch("BLUE_ALOLA_HOME6027_NONCE")
    need(phase=="hau_#{starter.downcase}_#{outcome}" && nonce.match?(/\A[0-9a-f]{24}\z/) &&
         File.dirname(saves).downcase==profile.downcase && Dir.empty?(saves),"not a disposable battle profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    AlolaIkiSeamSaveBoundary.install!
    AlolaHauBattleProbe.exercise(nonce,profile,saves,starter,outcome)
  end
end
