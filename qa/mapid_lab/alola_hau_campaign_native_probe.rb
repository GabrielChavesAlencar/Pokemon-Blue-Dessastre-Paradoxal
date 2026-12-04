# Parked AP06f. Only loaded by the runner-local Main hook on the parked branch.
module AlolaHauCampaignNative
  MARKER="MAPID_ALOLA_AP06F_SCRATCH_CAMPAIGN_FIXED_HAU_AND_CONTROL_OK"
  BASELINE="MAPID_ALOLA_AP06F_SCRATCH_KANTO_BASELINE_OK"
  MAP=6010
  ACTOR=2
  TYPE=:ALOLAN_USUM_HAU
  NAME="Hau"
  CHARACTER="NPC_USUM_Hau"
  END_KEY=:blue_ap06d_hau_qa_terminal
  def self.need(ok,msg); raise "AP06f: #{msg}" unless ok; end
  def self.active; @witness; end
  def self.player_move; @player_move; end
  def self.foe; @foe; end
  def self.money_trace; @money_trace; end
  def self.scope
    Thread.current[AlolaFirstHauRoster::STATE_KEY]
  end
  def self.pos; [$game_map.map_id,$game_player.x,$game_player.y]; end

  module AssistedScene
    def pbStartBattle(battle)
      super
      opponent=Array(battle.opponent)
      party=battle.pbParty(1).compact
      expected=[[:POPPLIO,5,1,:TORRENT,nil,[:POUND,:WATERGUN,:GROWL]]]
      shape=party.map { |p| [p.species,p.level,p.gender,p.ability_id,p.item_id,p.moves.map(&:id)] }
      ctx=AlolaHauCampaignNative.scope
      AlolaHauCampaignNative.need(ctx && ctx.battle.equal?(battle) &&
        ctx.layers.sort==[:campaign,:story] && BlueStory.story? && BlueCampaign.active?,
        "both scoped roster guards must be called in active Story mode for this Battle object")
      owned=opponent.length==1 && opponent.first.equal?(AlolaHauCampaignNative.foe) &&
            opponent.first.trainer_type==AlolaHauCampaignNative::TYPE && opponent.first.name==AlolaHauCampaignNative::NAME &&
            opponent.first.version==0 && battle.decision==0 &&
            shape==expected && party.all? { |p| p.hp>0 }
      unless owned
        t=opponent.first
        actual=[opponent.length,t&.equal?(AlolaHauCampaignNative.foe),t&.trainer_type,t&.name,
                t&.version,battle.decision,shape,party.map(&:hp)]
        AlolaHauCampaignNative.need(false,"native seed mismatch: #{actual.inspect}; expected=#{expected.inspect}")
      end
      AlolaHauCampaignNative.active.started(battle,true)
    end

    def pbCommandMenu(*); 0; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(text,&animation); pbDisplayMessage(text,true,&animation); end

    def pbFightMenu(index,*)
      battler=@battle.battlers[index]
      move=battler.moves.index { |m| m && m.id==AlolaHauCampaignNative.player_move }
      AlolaHauCampaignNative.need(move && (yield move),"legal move selection was not accepted")
      AlolaHauCampaignNative.active.command(@battle)
    end

    def pbEndBattle(result)
      AlolaHauCampaignNative.active.graphical_end(@battle,result,@battle.decision)
      super
    end
  end

  module SceneSelector
    def create_battle_scene
      scene=super
      return scene unless AlolaHauCampaignNative.active
      AlolaHauCampaignNative.need(scene.is_a?(Battle::Scene) && scene.respond_to?(:pbForceEndSpeech,true),
                         "native graphical scene/DBK not present")
      scene.extend(AssistedScene)
      scene
    end
  end

  # Observe the native campaign award; do not disable or replace its logic.
  # This is used in a disposable profile, never credited to any live player.
  module NativeMoneyTrace
    def pbGainMoney(*)
      trace=AlolaHauCampaignNative.money_trace if AlolaHauCampaignNative.active
      before=$player.money if trace
      ret=super
      trace << [:gain,$player.money-before] if trace
      ret
    end
    def pbLoseMoney(*)
      trace=AlolaHauCampaignNative.money_trace if AlolaHauCampaignNative.active
      before=$player.money if trace
      ret=super
      trace << [:loss,$player.money-before] if trace
      ret
    end
  end

  def self.unowned_roster_control
    need(BlueStory.story? && BlueCampaign.active? && !scope,"ordinary control must run unscoped in Story mode")
    foil=NPCTrainer.new("Hau (later fight control)",TYPE,0)
    member=Pokemon.new(:POPPLIO,5)
    foil.party=[member]
    expect=BlueCampaign.trainer_level(foil)
    scene=BattleCreationHelperMethods.create_battle_scene
    # Constructor only: no UI/start/end callbacks, no player battle reward.
    battle=Battle.new(scene,$player.party,[member],[$player],[foil])
    picked=Array(battle.opponent).first
    need(picked && !picked.equal?(foil) && picked.party.first.level==expect && member.level==5 &&
         expect!=5,"unowned same-type control stopped following native campaign rules")
    expect
  end

  def self.actor
    event=RPG::Event.new(8,5)
    event.id=ACTOR
    event.name="AP06f scratch Hau"
    page=event.pages.fetch(0)
    page.graphic.character_name=CHARACTER
    page.graphic.direction=4
    page.direction_fix=true
    page.move_type=0
    page.through=false
    page.trigger=0
    page.list=[RPG::EventCommand.new(355,0,[AlolaFirstHauRoster::CALLBACK]),
               RPG::EventCommand.new(0,0,[])]
    event
  end

  def self.interaction
    ev=pbMapInterpreter.get_self
    need(pos==[MAP,7,5] && ev && ev.id==ACTOR && $game_map.events[ACTOR].equal?(ev),
         "battle was not offered by the exact scratch actor")
    return if !@choice || @completed
    need($player.party.length==1 && $player.party.first.species==:ROWLET && !$DEBUG &&
         !Input.press?(Input::CTRL) && !$game_temp.waiting_trainer && !BattleCreationHelperMethods.skip_battle?,
         "wrong selected partner fixture or an engine bypass is active")
    @witness=AlolaHauNativeWitness::Contract.new
    # Acceptance heals the actual in-memory party before invoking battle.
    $player.party.first.heal
    need($player.party.first.hp==$player.party.first.totalhp,"Kukui heal was not applied to the QA party")
    pkmn=Pokemon.new(:POPPLIO,5)
    pkmn.gender=1
    pkmn.ability=:TORRENT
    pkmn.item=nil
    pkmn.moves=[:POUND,:WATERGUN,:GROWL].map { |m| Pokemon::Move.new(m) }
    @foe=NPCTrainer.new(NAME,TYPE,0)
    @foe.party=[pkmn]
    @foe.lose_text="Fim do teste de batalha."
    rules=$game_temp.battle_rules.dup
    need(rules.empty?,"unowned battle rules already present")
    # Stock Essentials pbSet ignores negative IDs. The QA asserts that
    # variables and switches remain unchanged; no variable slot is claimed.
    setBattleRule("single","canlose","cannotrun","noexp","nomoney","noanims","outcomevar",-1)
    need($game_temp.battle_rules["outcomeVar"]==-1 && $game_temp.battle_rules["canLose"].equal?(true),
         "negative result variable or no-blackout rule unavailable")
    accepted=AlolaFirstHauRoster::Attempt.new(match:AlolaFirstHauRoster::MATCH,edition: :ULTRA_SUN,
      starter: :ROWLET,status: :first_rival_pending,receipt:nil,accepted:true,owner_event:ev,used:false)
    @money_trace=[]
    raw=AlolaFirstHauRoster.with_attempt(map:$game_map,player:$game_player,interpreter:pbMapInterpreter,
      event:ev,attempt:accepted,trainer:@foe) do
      TrainerBattle.start_core(@foe)
    end
    need(accepted.used.equal?(true) && !scope && BlueStory.story? && BlueCampaign.active?,
         "accepted attempt failed to consume its roster scope or changed mode")
    @completed=@witness.returned(raw)
    @moves_witnessed=@witness.commands
  ensure
    @foe=nil
    @witness=nil
    if rules
      $game_temp.clear_battle_rules
      rules.each { |k,v| $game_temp.battle_rules[k]=v }
    end
  end

  def self.use_actor(scene,event)
    need(!event.starting && !pbMapInterpreter.running? && pos==[MAP,7,5],"actor started outside QA stand")
    $game_player.turn_generic(6)
    need($game_player.check_event_trigger_there([0]) && event.starting,"did not interact with original stock Hau graphic")
    deadline=System.uptime+145
    loop do
      Graphics.update
      Input.update
      scene.update
      raise "AP06f interaction timed out" if System.uptime>deadline
      break unless event.starting || pbMapInterpreter.running?
    end
    need(pos==[MAP,7,5] && !$game_temp.player_transferring,"unexpected blackout, warp or side effect")
  end

  def self.progress_snapshot
    sources={
      variables:$game_variables.instance_variable_get(:@data),
      switches:$game_switches.instance_variable_get(:@data),
      self_switches:$game_self_switches.instance_variable_get(:@data),
      badges:$player.badges,
      money:$player.money
    }
    need(sources.values.none?(&:nil?),"progress data no longer uses expected storage")
    Marshal.load(Marshal.dump(sources))
  end

  def self.progress_delta(old, current)
    changes={}
    project=proc do |value|
      case value
      when Integer, Symbol, String, NilClass, TrueClass, FalseClass then value
      else value.class.to_s
      end
    end
    old.each do |field, value|
      changed=current.fetch(field)
      next if Marshal.dump(value)==Marshal.dump(changed)
      if value.is_a?(Array) && changed.is_a?(Array)
        changes[field]=(0...[value.length,changed.length].max).select { |i| Marshal.dump(value[i])!=Marshal.dump(changed[i]) }.first(12)
                        .map { |i| [i,project.call(value[i]),project.call(changed[i])] }
      elsif value.is_a?(Hash) && changed.is_a?(Hash)
        changes[field]=(value.keys | changed.keys).select { |i| Marshal.dump(value[i])!=Marshal.dump(changed[i]) }.first(12)
                        .map { |i| [i,project.call(value[i]),project.call(changed[i])] }
      else
        changes[field]=[project.call(value),project.call(changed)]
      end
    end
    changes
  end

  def self.exercise(goal, saves)
    $map_factory.setup(MAP)
    $game_player.moveto(7,5)
    need(pos==[MAP,7,5] && $game_map.events.empty? && GameData::TrainerType.exists?(TYPE),
         "sealed Rota 1 or approved stock trainer type absent")
    need(!$game_player.passable?(7,1,8) && !$game_player.passable?(32,24,6),"source caps unexpectedly open")
    placed=Game_Event.new(MAP,actor,$game_map)
    $game_map.events[ACTOR]=placed
    scene=Scene_Map.new
    before_scene=$scene
    $scene=scene
    sprite=$game_map.events[ACTOR]
    need(sprite.character_name==CHARACTER && [sprite.x,sprite.y,sprite.direction]==[8,5,4],
         "wrong actor art or unaudited placement")
    @player_move=(goal==1) ? :LEAFAGE : :GROWL
    # The player level is a directional QA fixture only. Hau stays exactly Lv.5;
    # no forced engine result, fake callback, hidden damage or changed foe roster.
    ally=Pokemon.new(:ROWLET,goal==1 ? 50 : 1)
    ally.moves=[Pokemon::Move.new(@player_move)]
    ally.hp=1
    $player.party.replace([ally])
    control=unowned_roster_control
    before_warm=progress_snapshot
    @completed=nil
    @moves_witnessed=0
    @choice=false
    begin
      scene.send(:createSpritesets)
      Graphics.transition(0)
      # Stock DexNav allocates its variable-44 cache on the first battle even
      # when no search is active. Warm only that real accessor on this map,
      # then compare all variable contents structurally for each action.
      need(defined?(DexNavMapData) && Settings::DEXNAX_GLOBAL_STORAGE_VARIABLE_ID==44 &&
           respond_to?(:safeAccessDexNav,true),"stock DexNav setup unavailable")
      dexnav=safeAccessDexNav
      need(dexnav.instance_of?(DexNavMapData) && !dexnav.is_active? && !dexnav.in_battle &&
           dexnav.active_chain==0 && $game_variables[44].equal?(dexnav),
           "DexNav is not the neutral stock cache")
      snapshot=progress_snapshot
      warm_delta=progress_delta(before_warm,snapshot)
      need(warm_delta.empty? || warm_delta=={variables:[[44,nil,"DexNavMapData"]]},
           "unexpected pre-battle map warm-up changes: #{warm_delta.inspect}")
      use_actor(scene,placed)
      decline_delta=progress_delta(snapshot,progress_snapshot)
      need(@completed.nil? && ally.hp==1 && @moves_witnessed==0 && decline_delta.empty?,
           "decline healed, battled or advanced: #{decline_delta.inspect}")
      @choice=true
      use_actor(scene,placed)
      need(@completed==goal && @moves_witnessed>0 && !ally.fainted?,"wrong game outcome, no action or blackout")
      played=@moves_witnessed
      after_battle=progress_snapshot
      use_actor(scene,placed)
      after_repeat=progress_snapshot
      ordinary_delta=after_battle.fetch(:money)-snapshot.fetch(:money)
      accounted=@money_trace.sum { |_event,n| n }
      money_ok=@money_trace.length<=1 && ordinary_delta==accounted && ordinary_delta.abs<=5000 &&
        (goal==1 ? @money_trace.all? { |k,n| k==:gain && n>=0 } :
                   @money_trace.all? { |k,n| k==:loss && n<=0 })
      # Modify only the local comparison copy, never the player's money field.
      comparison=snapshot.merge(money:after_battle.fetch(:money))
      battle_delta=progress_delta(comparison,after_battle)
      repeat_delta=progress_delta(after_battle,after_repeat)
      need(@completed==goal && played==@moves_witnessed && money_ok &&
           battle_delta.empty? && repeat_delta.empty? && Dir.empty?(saves),
           "strict campaign guard goal=#{goal} battle_delta=#{battle_delta.inspect} " +
           "repeat_delta=#{repeat_delta.inspect} unaccounted_money=#{ordinary_delta-accounted} " +
           "scratch_save_files=#{Dir.children(saves).size} repeated=#{played!=@moves_witnessed}")
      need(!$game_player.passable?(7,1,8) && !$game_player.passable?(32,24,6),"battle opened a route cap")
      return [played,ordinary_delta,control]
    ensure
      $game_map.events.delete(ACTOR) if $game_map.map_id==MAP
      scene.send(:disposeSpritesets) if scene.respond_to?(:disposeSpritesets,true)
      $scene=before_scene
      @completed=nil
      @choice=false
    end
  end

  def self.run
    nonce=ENV.fetch("BLUE_ALOLA_HAU_CAMPAIGN_NONCE")
    profile=File.realpath(ENV.fetch("BLUE_ALOLA_HAU_CAMPAIGN_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).downcase==profile.downcase &&
         Dir.empty?(saves),"not a disposable empty profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    Game.start_new
    need(pos.first==278 && GameData::Species.exists?(:ROWLET),"compiled Kanto start or starter registry missing")
    if ENV.fetch("BLUE_ALOLA_HAU_CAMPAIGN_PHASE")=="baseline"
      need(!File.exist?("Data/Map6010.rxdata"),"Route 1 was already mounted for baseline")
      File.binwrite("Data/blue-alola-hau-campaign-baseline.txt",[nonce,BASELINE].join(","))
      return
    end
    need(ENV.fetch("BLUE_ALOLA_HAU_CAMPAIGN_PHASE")=="hau" && File.exist?("Data/Map6010.rxdata") &&
         File.exist?("Graphics/Characters/#{CHARACTER}.png") && File.exist?("Graphics/Trainers/#{TYPE}.png"),
         "approved stock sprites or isolated Route 1 omitted")
    need(defined?(BlueStory) && defined?(BlueCampaign) && BlueStory.story? &&
         BlueCampaign.active? && !scope,"native Campaign and Story mode were not already active")
    untouched_mode=$PokemonGlobal.blue_story_mode
    Battle.prepend(NativeMoneyTrace)
    BattleCreationHelperMethods.singleton_class.prepend(SceneSelector)
    EventHandlers.add(:on_end_battle,END_KEY,proc { |decision, can_lose|
      @witness.callback(decision,can_lose) if @witness
    })
    begin
      original=$player.party.dup
      win=exercise(1,saves)
      loss=exercise(2,saves)
      need($game_map.events.empty? && Dir.empty?(saves) && !scope && BlueStory.story? &&
           BlueCampaign.active? && $PokemonGlobal.blue_story_mode==untouched_mode,
           "scratch actor, scope, save or Story setting leaked out of proof")
      File.binwrite("Data/blue-alola-hau-campaign-pass.txt",[nonce,MARKER,*win,*loss].join(","))
    ensure
      EventHandlers.remove(:on_end_battle,END_KEY)
      $player.party.replace(original) if original
    end
  end
end

# Only this runner-local Main hook defines the owned callback; it is never
# emitted into a source map or loaded by a normal install.
raise "unexpected already-installed first Hau callback" if defined?(BlueAlolaFirstHau)
module BlueAlolaFirstHau
  def self.interact; AlolaHauCampaignNative.interaction; end
end
