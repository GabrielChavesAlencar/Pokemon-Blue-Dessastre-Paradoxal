# Native, opt-in finale adapter. Source QA only: no global map bindings are supplied.
module PaldeaIndigoStellarNative
  D=PaldeaIndigoUnderdepths
  R=PaldeaBlueberryEliteRoster
  P=PaldeaIndigoStellarPolicy
  OWNER="BluePaldeaIndigoFinale".freeze
  HANDLER=:blue_paldea_indigo_stellar_native
  # Kieran had already withdrawn Politoed; his remaining five fight next to the player.
  ALLY={
    carmine:[R.mon(:SINISTCHA,75,:HOSPITALITY,[:MATCHAGOTCHA,:LIFEDEW,:SHADOWBALL,:RAGEPOWDER],nil)].freeze,
    kieran:[
      R.mon(:HYDRAPPLE,82,:SUPERSWEETSYRUP,[:SYRUPBOMB,:FICKLEBEAM,:DRAGONCHEER,:BODYPRESS],nil,nil,0,0),
      *R::TEAMS.fetch(:kieran).values_at(0,2,3,4).map { |species,level,ability,moves,_held,_tera,form,gender|
        R.mon(species,level,ability,moves.dup,nil,nil,form,gender)
      }
    ].freeze
  }.freeze

  def self.media
    defined?(BLUE_PALDEA_BB_FINALE_MEDIA) ? BLUE_PALDEA_BB_FINALE_MEDIA : {}
  end

  def self.load_cue(id,part)
    slot=media[id]
    name=slot && slot[part]
    return nil unless name.is_a?(String) && !name.empty? && FileTest.audio_exist?("Audio/BGM/#{name}")
    part==:victory ? pbResolveAudioFile("../../Audio/BGM/#{name}") : pbResolveAudioFile(name)
  end

  def self.init_trainer(who)
    spec=media[who]
    str=spec && spec[:trainer]
    return nil unless str.is_a?(String) && str.match?(/\APALDEA_QA_BB_FINALE_[A-Z]+\z/) &&
      pbResolveBitmap("Graphics/Trainers/#{str}") && pbResolveBitmap("Graphics/Characters/trainer_#{str}")
    key=str.to_sym
    data=GameData::TrainerType.try_get(key)
    return nil if data && !data.flags.include?(OWNER)
    GameData::TrainerType.register(id:key,real_name:"Treinador Pokémon",gender:(who==:carmine ? 1 : 0),
                                   base_money:1,skill_level:100,flags:[OWNER]) unless data
    NPCTrainer.new(who.to_s.capitalize,key)
  end

  def self.make_mon(species,level,ability,moves,item,form,gender,hp_boost)
    return nil unless GameData::Species.exists?(species) &&
      GameData::Species.get_species_form(species,form)&.form==form &&
      GameData::Ability.exists?(ability) && (!item || GameData::Item.exists?(item)) &&
      moves.all? { |move| GameData::Move.exists?(move) }
    mon=Pokemon.new(species,level)
    mon.form=form
    mon.gender=gender if gender && gender<2
    mon.ability=ability
    mon.item=item
    mon.moves=moves.map { |m| Pokemon::Move.new(m) }
    mon.shiny=false
    mon.hp_level=hp_boost
    mon.calc_stats
    mon.hp=mon.totalhp
    return nil unless mon.form==form && mon.ability_id==ability && (!gender || mon.gender==gender) &&
      mon.moves.map(&:id)==moves && mon.item_id==item && mon.hp_boost==hp_boost && !mon.shiny?
    mon
  end

  def self.phase_foe?(battler)
    @phase && battler && @phase[:mon].equal?(battler.pokemon)
  end

  def self.defensive_type(battler)
    phase_foe?(battler) ? @phase[:row][:type] : nil
  end

  def self.shielded?(battler)
    phase_foe?(battler) && @phase[:shield]
  end

  def self.tera_ready?
    !@phase || @phase[:hits]>=P::REQUIRED_HITS
  end

  # v21/DBK heals the player's party after every battle that has a temporary partner.
  # Suppress only that automatic heal for this exact scoped ally, not on ordinary battles.
  module NoPartnerHeal
    def after_battle(*args)
      ally=PaldeaIndigoStellarNative.active_ally
      return super unless ally && $PokemonGlobal.partner.equal?(ally)
      begin
        $PokemonGlobal.partner=nil
        super
      ensure
        $PokemonGlobal.partner=ally
      end
    end
  end

  module PhaseTypeAndAbility
    def pbTypes(*args)
      type=PaldeaIndigoStellarNative.defensive_type(self)
      type ? [type] : super
    end
    def abilityActive?(*args)
      return false if PaldeaIndigoStellarNative.phase_foe?(self) && ability_id==:TERAFORMZERO
      super
    end
  end

  module Charge
    def pbCanTerastallize?(index)
      return false if pbOwnedByPlayer?(index) && !PaldeaIndigoStellarNative.tera_ready?
      super
    end
  end

  module Shield
    def pbCalcDamageMultipliers(user,target,num_targets,type,base,multipliers)
      result=super
      if PaldeaIndigoStellarNative.shielded?(target)
        multipliers[:final_damage_multiplier] *= P.shield_factor(user.tera?)
      end
      result
    end
  end

  def self.active_ally; @active_ally; end

  def self.install_hooks
    return false unless defined?(MidbattleHandlers) && MidbattleHandlers.respond_to?(:exists?) &&
      MidbattleHandlers.respond_to?(:add) && Battle.respond_to?(:method_defined?) &&
      Battle.method_defined?(:pbCanTerastallize?) && Battle.method_defined?(:wildBattleMode) &&
      Battle::Battler.method_defined?(:damageThreshold=) && Battle::Battler.method_defined?(:abilityActive?) &&
      Battle::Move.method_defined?(:pbCalcDamageMultipliers) &&
      BattleCreationHelperMethods.respond_to?(:after_battle) && $player.respond_to?(:tera_charge=)
    return false if !@registered && MidbattleHandlers.exists?(:midbattle_scripts,HANDLER)
    unless @registered
      MidbattleHandlers.add(:midbattle_scripts,HANDLER,method(:trigger).to_proc)
      @registered=MidbattleHandlers.exists?(:midbattle_scripts,HANDLER)
    end
    return false unless @registered
    [[BattleCreationHelperMethods.singleton_class,NoPartnerHeal],[Battle::Battler,PhaseTypeAndAbility],
     [Battle,Charge],[Battle::Move,Shield]].each do |klass,patch|
      klass.prepend(patch) unless klass.ancestors.include?(patch)
    end
    true
  end

  def self.trigger(battle,idx,target_idx,kind)
    return unless @phase && battle.wildBattle?
    foe=battle.battlers[1]
    return unless phase_foe?(foe)
    case kind
    when "RoundStartCommand_1_foe"
      return if @phase[:cast]
      prior=battle.wildBattleMode
      begin
        battle.wildBattleMode=:tera
        return unless battle.pbCanTerastallize?(1)
        battle.pbTerastallize(1)
        return unless foe.tera? && foe.tera_type==:STELLAR && foe.pokemon.form==2
        @phase[:cast]=true
        n,_,last,cap=P.hp_segments(foe.totalhp)
        foe.hp=@phase[:index]==2 ? last : n
        foe.damageThreshold=P::TAIL if @phase[:index]==2
        @phase[:cap]=cap if @phase[:index]==2
      ensure
        battle.wildBattleMode=prior
      end
    when "AfterDamagingMove_player"
      return unless @phase[:cast] && target_idx==1 && battle.pbOwnedByPlayer?(idx)
      hit=foe.damageState.totalHPLost>0 && !foe.damageState.substitute
      before=@phase[:hits]
      @phase[:hits]=P.hit(before,hit)
      $player.tera_charge=true if before<P::REQUIRED_HITS && tera_ready?
    when "BattlerReachedHPCap_foe"
      return unless @phase[:index]==2 && @phase[:shield] && @phase[:cap] && foe.hp<=@phase[:cap]
      @phase[:shield]=false
      @phase[:mon].immunities=[:PPLOSS]
    end
  end

  def self.with_rules(scene,rules)
    return nil if !($game_temp.battle_rules.empty?) || BattleCreationHelperMethods.skip_battle?
    bgm=load_cue(scene,:battle)
    win=load_cue(scene,:victory)
    return nil unless bgm && win
    g=$PokemonGlobal
    saved=[g.nextBattleBGM,g.nextBattleVictoryBGM]
    begin
      g.nextBattleBGM=bgm
      g.nextBattleVictoryBGM=win
      rules.each { |rule| setBattleRule(rule) }
      setBattleRule("outcomeVar",0)
      yield
    ensure
      g.nextBattleBGM,g.nextBattleVictoryBGM=saved
      $game_temp.clear_battle_rules
    end
  end

  def self.duel(profile)
    return nil unless profile.equal?(D::PROFILES[:kieran]) && !$PokemonGlobal.partner
    species,level,form,ability,moves,hp=profile
    return nil unless GameData::Item.exists?(:MASTERBALL)
    mon=make_mon(species,level,ability,moves,nil,form,0,hp)
    return nil unless mon
    mon.poke_ball=:MASTERBALL
    k=init_trainer(:kieran)
    return nil unless k
    k.party=[mon]
    with_rules(:kieran,["single","canLose","cannotRun","noPartner","noMoney"]) do
      result=TrainerBattle.start_core(k)
      [2,5].include?(result) ? 2 : result
    end
  end

  def self.construct_ally(who)
    return nil unless who
    actor=init_trainer(who)
    return nil unless actor
    actor.party=ALLY.fetch(who).map do |species,level,ability,moves,item,_tera,form,gender|
      make_mon(species,level,ability,moves,item,form,gender,1)
    end
    return nil if actor.party.any?(&:nil?)
    [actor.trainer_type,actor.name,actor.id,actor.party].freeze
  end

  def self.stellar(profile,parts,ctx)
    return nil unless profile.equal?(D::PROFILES[:stellar]) && !$PokemonGlobal.partner && !@phase &&
      $bag.has?(:TERAORB) && install_hooks && GameData::Type.exists?(:STELLAR)
    return nil unless [:stellar,:stellar_allies].all? { |cue| load_cue(cue,:battle) && load_cue(cue,:victory) }
    allies=ALLY.keys.to_h { |k| [k,construct_ally(k)] }
    return nil if allies.values.any?(&:nil?)
    species,level,form,ability,moves,boost=profile
    mons=Array.new(3) do
      mon=make_mon(species,level,ability,moves,nil,form,0,boost)
      next nil unless mon
      mon.tera_type=:STELLAR
      mon.tera_type==:STELLAR ? mon : nil
    end
    return nil if mons.any?(&:nil?)
    charge=$player.tera_charge
    begin
      P.run(parts,still_here:-> {D.at?(:stellar,ctx)},party_able:-> {$player.party.any?(&:able?)},
        phase:-> (index,row) {run_phase(index,row,mons.fetch(index),allies[row[:ally]])})
    ensure
      $player.tera_charge=charge
    end
  end

  def self.run_phase(index,row,mon,ally)
    charge=$player.tera_charge
    begin
      @active_ally=ally
      $PokemonGlobal.partner=ally
      $player.tera_charge=false
      @phase={mon:mon,row:row,index:index,cast:false,shield:true,hits:0}
      mon.immunities=[:ALLSTATUS,:CONFUSED,:ATTRACT,:OHKO,:PPLOSS]
      # Start with the correct segment HP; recalculate after the first native Stellar transformation.
      n,_,last,_=P.hp_segments(mon.totalhp)
      mon.hp=index==2 ? last : n
      rules=[ally ? "2v1" : "single","canLose","cannotRun","noMoney","disablePokeBalls","neverCapture"]
      rules<<"noPartner" unless ally
      result=with_rules(index==2 ? :stellar_allies : :stellar,rules) do
        setBattleRule("midbattleScript",HANDLER)
        WildBattle.start_core(mon)
      end
      return nil unless @phase[:cast] || [2,5].include?(result)
      return nil if result==1 && index==2 && @phase[:shield]
      result
    ensure
      @phase=nil
      $PokemonGlobal.partner=nil if $PokemonGlobal.partner.equal?(ally)
      @active_ally=nil
      $player.tera_charge=charge
    end
  end

  def self.owned
    list=[]
    pbEachPokemon { |mon,_loc| list<<mon if mon.species==:TERAPAGOS }
    list
  end

  def self.capture(ctx,ball)
    return nil if pbBoxesFull? || !D.at?(:capture,ctx)
    D.capture(ctx,owned:method(:owned),catch_mon:-> (species,level) {
      base=make_mon(species,level,:TERASHIFT,[:ZENHEADBUTT,:EARTHPOWER,:WATERPULSE],nil,0,0,1)
      next nil unless base
      P.catch_with_ball(ctx[:bag],ball,base,
        ball_valid:-> (it) {GameData::Item.try_get(it)&.is_poke_ball?},
        store:-> (mon) {pbAddPokemonSilent(mon)},
        recorded:-> (mon) {owned.any? { |present| present.equal?(mon) }})
    })
  end

  def self.event(id,event,scene,ball=nil)
    ctx=D::P::C.live(id,event)
    case scene
    when :battle
      return :wrong_owner unless D.at?(:kieran,ctx) && D.at?(:stellar,ctx)
      return :locked unless D::P.champion?(ctx[:global],ctx[:bag]) && D.state(ctx[:global])[:step]==:exploring &&
        D::BLOCKERS.all? { |name| D.barrier_open?(name,ctx[:global]) }
      return :missing_asset unless [:kieran,:stellar,:stellar_allies].all? { |cue| load_cue(cue,:battle) && load_cue(cue,:victory) } &&
        [:kieran,:carmine].all? { |ally| init_trainer(ally) } && $bag.has?(:TERAORB) && install_hooks
      D.finale(ctx,ctx,player:$player,duel:method(:duel),raid:-> (p,parts) {stellar(p,parts,ctx)})
    when :capture
      return :wrong_owner unless D.at?(:capture,ctx)
      return :locked unless D::P.champion?(ctx[:global],ctx[:bag]) && D.state(ctx[:global])[:step]==:stellar_won
      return :no_space if pbBoxesFull?
      if ball.nil?
        choices=[]
        GameData::Item.each { |it| choices<<it if it.is_poke_ball? && $bag.quantity(it.id)>0 }
        return :no_ball if choices.empty?
        picked=pbMessage("Qual Poké Bola você quer usar para capturar Terapagos?",choices.map(&:name)+["Agora não"],choices.length+1)
        return :cancelled unless picked.is_a?(Integer) && picked>=0 && picked<choices.length
        ball=choices.fetch(picked).id
      end
      result=capture(ctx,ball)
      pbMessage("Terapagos foi capturado!") if result==:captured
      result
    else
      :wrong_owner
    end
  end
end
