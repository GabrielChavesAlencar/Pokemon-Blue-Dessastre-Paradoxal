# Indigo and Mochi progression from 22d48a9d. Missing scene bindings stay closed.
module PaldeaIndigoUnderdepths
  P=PaldeaBlueberryEliteLeague
  A=P::A
  KEY="paldea.story.indigo_disk.underdepths.v1".freeze
  ENDING="paldea.story.indigo_disk.ending.v1".freeze
  DISK=:INDIGODISK
  MAPS={briar:8091,geeta:8091,elevator:8056,return_to_lab:8057,
        glimmora:8057,noivern:8057,paradox:8057,garganacl:8057,
        kieran:8057,stellar:8057,capture:8057,epilogue:8081}.freeze
  BLOCKERS=[:glimmora,:noivern,:paradox,:garganacl].freeze
  PROFILES={
    glimmora:[:GLIMMORA,78,:STELLAR].freeze,
    noivern:[:NOIVERN,78,:STELLAR].freeze,
    Scarlet:[:SANDYSHOCKS,79,:STELLAR].freeze,
    Violet:[:IRONTHORNS,79,:STELLAR].freeze,
    garganacl:[:GARGANACL,80,:STELLAR].freeze,
    kieran:[:TERAPAGOS,85,1,:TERASHELL,[:ZENHEADBUTT,:EARTHPOWER,:WATERPULSE].freeze,2].freeze,
    stellar:[:TERAPAGOS,85,2,:TERAFORMZERO,[:TERASTARSTORM,:ZENHEADBUTT,:EARTHPOWER,:WATERPULSE].freeze,4].freeze
  }.freeze
  PARTS=[[:NORMAL,:carmine,27].freeze,[:PSYCHIC,nil,27].freeze,[:WATER,:kieran,27].freeze].freeze
  STAGES=[:absent,:briefed,:disk,:exploring,:stellar_won,:captured,:ended].freeze
  EMPTY={step: :absent,blocks:0,edition:nil,caught:nil}.freeze

  def self.state(global)
    s=(A.current_state(global)[KEY].nil? ? EMPTY : A.current_state(global)[KEY])
    valid=s.is_a?(Hash) && s.keys.sort==EMPTY.keys.sort && STAGES.include?(s[:step]) &&
      s[:blocks].is_a?(Integer) && s[:blocks].between?(0,BLOCKERS.length) &&
      ([:absent,:briefed,:disk].include?(s[:step]) ? s[:edition].nil? && s[:blocks]==0 : [:Scarlet,:Violet].include?(s[:edition])) &&
      ([:stellar_won,:captured,:ended].include?(s[:step]) ? s[:blocks]==BLOCKERS.length : true) &&
      ([:captured,:ended].include?(s[:step]) ? s[:caught].is_a?(Integer) : s[:caught].nil?)
    raise ArgumentError,"Invalid Indigo Disk expedition receipt" unless valid
    s
  end

  def self.install_bindings!(incoming)
    rows=@physical || {}.freeze
    incoming.each do |kind,(mid,xy,label)|
      unless MAPS[kind]==mid && xy.is_a?(Array) && xy.length==2 && xy.all? { |p| p.is_a?(Integer) && p>=0 } &&
        label.is_a?(String) && !label.empty? && (!rows[kind] || rows[kind]==[mid,xy,label])
        raise ArgumentError,"Unrecognized or duplicate Indigo binding"
      end
    end
    @physical=rows.merge(incoming.transform_values { |m,p,n| [m,p.dup.freeze,n.dup.freeze].freeze }).freeze
  end

  def self.at?(kind,ctx)
    rows=defined?(BLUE_PALDEA_BB_UNDERDEPTHS) ? BLUE_PALDEA_BB_UNDERDEPTHS : {}
    physical=@physical && @physical[kind]
    return false if physical && rows[kind] && physical!=rows[kind]
    row=physical || rows[kind]
    map,event,id,hero,still_here=ctx.values_at(:map,:event,:id,:hero,:still_here)
    return false unless row && map && hero && still_here && still_here.call
    mid,xy,label=row
    MAPS[kind]==mid && map.map_id==mid && [hero.x,hero.y]==xy && P::C::F.owner?(map,event,id,label)
  end

  def self.write(global,before,s,ending=false)
    return false unless A.current_state(global)==before
    row=before.merge(KEY=>s.freeze)
    row[ENDING]=true if ending
    global.instance_variable_set(A::STORE,row.freeze)
    true
  end
  private_class_method :write

  def self.step(kind,ctx,edition:nil,present:,item_ok:->(_) {false})
    return :wrong_owner unless at?(kind,ctx)
    g,bag=ctx.values_at(:global,:bag)
    return :locked unless P.champion?(g,bag)
    s=state(g)
    from,to=({briar:[:absent,:briefed],geeta:[:briefed,:disk],elevator:[:disk,:exploring],
              epilogue:[:captured,:ended]})[kind]
    return :locked unless from && s[:step]==from
    return :locked if kind==:elevator && (![:Scarlet,:Violet].include?(edition) || bag.quantity(DISK)<1)
    return :missing_asset if kind==:geeta && !item_ok.call(DISK)
    before=A.current_state(g)
    return :declined unless present.call==true
    return :stale unless at?(kind,ctx) && P.champion?(g,bag) && A.current_state(g)==before
    if kind==:geeta
      old=bag.quantity(DISK)
      return :pocket_full unless old.zero? ? bag.add(DISK,1) : true
      return :unfinished unless bag.quantity(DISK)==(old.zero? ? 1 : old)
    end
    row=s.merge(step:to)
    row[:edition]=edition if kind==:elevator
    if write(g,before,row,kind==:epilogue)
      return to
    end
    bag.remove(DISK,1) if kind==:geeta && old.zero? && bag.quantity(DISK)==1
    :unfinished
  end

  def self.barrier_open?(kind,g)
    idx=BLOCKERS.index(kind)
    idx && state(g)[:blocks]>idx
  end

  def self.blocker(kind,ctx,player:,battle:)
    return :wrong_owner unless BLOCKERS.include?(kind) && at?(kind,ctx)
    g,bag=ctx.values_at(:global,:bag)
    s=state(g)
    return :locked unless P.champion?(g,bag) && s[:step]==:exploring
    return :already if barrier_open?(kind,g)
    return :locked unless BLOCKERS[s[:blocks]]==kind
    return :need_party unless player && player.party.any?(&:able?)
    return :busy if @busy
    before=A.current_state(g)
    @busy=true
    begin
      profile=PROFILES.fetch(kind==:paradox ? s[:edition] : kind)
      outcome=battle.call(kind,profile)
      return :stale unless at?(kind,ctx) && A.current_state(g)==before
      return :lost if outcome==2
      return :unfinished unless outcome==1 && write(g,before,s.merge(blocks:s[:blocks]+1))
      :cleared
    ensure
      @busy=false
    end
  end

  # The two fights are one sequence with no healing or party menu inserted.
  # A Stellar loss records nothing, so a retry starts with Kieran's duel.
  def self.finale(duel_ctx,raid_ctx,player:,duel:,raid:)
    return :wrong_owner unless at?(:kieran,duel_ctx) && at?(:stellar,raid_ctx)
    g,bag=duel_ctx.values_at(:global,:bag)
    return :wrong_owner unless raid_ctx[:global].equal?(g) && raid_ctx[:bag].equal?(bag)
    s=state(g)
    return :locked unless P.champion?(g,bag) && s[:step]==:exploring && s[:blocks]==BLOCKERS.length
    return :need_party unless player && player.party.any?(&:able?)
    return :busy if @busy
    before=A.current_state(g)
    @busy=true
    begin
      outcome=duel.call(PROFILES.fetch(:kieran))
      return :stale unless at?(:kieran,duel_ctx) && at?(:stellar,raid_ctx) && A.current_state(g)==before
      return :lost if outcome==2
      return :unfinished unless outcome==1 && player.party.any?(&:able?)
      outcome=raid.call(PROFILES.fetch(:stellar),PARTS)
      return :stale unless at?(:stellar,raid_ctx) && A.current_state(g)==before
      return :lost if outcome==2
      return :unfinished unless outcome==1 && write(g,before,s.merge(step: :stellar_won))
      :stellar_won
    ensure
      @busy=false
    end
  end

  def self.capture(ctx,owned:,catch_mon:)
    return :wrong_owner unless at?(:capture,ctx)
    g,bag=ctx.values_at(:global,:bag)
    s=state(g)
    return :locked unless P.champion?(g,bag) && s[:step]==:stellar_won
    return :busy if @busy
    before=A.current_state(g)
    @busy=true
    begin
      prior=owned.call
      return :unfinished unless prior.is_a?(Array)
      return :already_owned if prior.any? { |mon| mon.species==:TERAPAGOS }
      outcome=catch_mon.call(:TERAPAGOS,85)
      return :unfinished unless outcome.is_a?(Integer) && at?(:capture,ctx) && A.current_state(g)==before
      acquired=owned.call.find { |mon| mon.species==:TERAPAGOS && mon.personalID==outcome &&
        mon.form==0 && mon.level==85 && !mon.shiny? }
      return :unfinished unless acquired && write(g,before,s.merge(step: :captured,caught:outcome))
      :captured
    ensure
      @busy=false
    end
  end
end

module PaldeaIndigoStellarPolicy
  SHIELD=27
  TAIL=19
  REQUIRED_HITS=2
  PHASES=[
    {type: :NORMAL,ally: :carmine,health:SHIELD,threshold:nil}.freeze,
    {type: :PSYCHIC,ally:nil,health:SHIELD,threshold:nil}.freeze,
    {type: :WATER,ally: :kieran,health:SHIELD+TAIL,threshold:TAIL}.freeze
  ].freeze

  def self.plan(parts)
    return nil unless parts==PHASES.map { |s| [s[:type],s[:ally],SHIELD] }
    PHASES
  end

  def self.hp_segments(maximum)
    raise ArgumentError,"Invalid max HP" unless maximum.is_a?(Integer) && maximum>=100
    shield=(maximum*SHIELD/100.0).round
    tail=(maximum*TAIL/100.0).round
    [shield,shield,maximum-shield*2,tail].freeze
  end

  def self.run(parts,still_here:,party_able:,phase:)
    rows=plan(parts)
    return nil unless rows
    rows.each_with_index do |row,i|
      return nil unless still_here.call && party_able.call
      outcome=phase.call(i,row)
      return nil unless still_here.call
      return 2 if [2,5].include?(outcome)
      return nil unless outcome==1
    end
    1
  end

  def self.hit(before,qualifies)
    return before unless qualifies && before<REQUIRED_HITS
    before+1
  end

  def self.shield_factor(terastallized)
    terastallized ? 0.75 : 0.25
  end

  # Selection is a guaranteed post-victory capture, but the bag and collection
  # are native and no receipt may be issued without a successful storage write.
  def self.catch_with_ball(bag,ball,pokemon,ball_valid:,store:,recorded:)
    return nil unless ball && ball_valid.call(ball) && bag.quantity(ball)>=1
    return nil unless bag.remove(ball,1)
    pokemon.poke_ball=ball
    begin
      if store.call(pokemon)==true && recorded.call(pokemon)
        return pokemon.personalID
      end
    ensure
      bag.add(ball,1) unless recorded.call(pokemon)
    end
    nil
  end
end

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

module PaldeaAcademyAceTournament
  KEY="paldea.story.academy_ace.first.v1".freeze
  ACADEMY=8031
  COURTYARD=8002
  GYMS={katy:8003,brassius:8004,iono:8005,kofu:8006,larry:8009,ryme:8011,tulip:8010,grusha:8041}.freeze
  FIRST=[:arven,:jacq,:dendra,:geeta].freeze
  FULL=(1<<GYMS.size)-1
  PHASES=[:not_started,:inspection,:ready,:running,:won,:complete].freeze
  EMPTY={phase: :not_started,gyms:0,round:0,participated:false}.freeze
  ADMIN={briefing:[:not_started,:inspection],report:[:inspection,:ready],
    entry:[:ready,:running],ceremony:[:won,:complete]}.transform_values(&:freeze).freeze

  def self.storage; PaldeaBlueberryEliteLeague::A; end
  def self.snapshot(g); storage.current_state(g); end
  def self.unlocked?(g); g && PaldeaExpansionGate.base_ending?(g)==true; end
  def self.state(g)
    s=(snapshot(g)[KEY].nil? ? EMPTY : snapshot(g)[KEY])
    return nil unless s.is_a?(Hash) && s.keys.sort==EMPTY.keys.sort && PHASES.include?(s[:phase]) &&
      s[:gyms].is_a?(Integer) && s[:gyms].between?(0,FULL) &&
      s[:round].is_a?(Integer) && s[:round].between?(0,FIRST.length) &&
      [true,false].include?(s[:participated])
    valid=case s[:phase]
    when :not_started then s==EMPTY
    when :inspection then s[:round]==0 && !s[:participated]
    when :ready then s[:gyms]==FULL && s[:round]==0
    when :running then s[:gyms]==FULL && s[:round]<FIRST.length && (s[:round]==0 || s[:participated])
    when :won,:complete then s[:gyms]==FULL && s[:round]==FIRST.length && s[:participated]
    end
    valid ? s : nil
  end

  def self.gym_credit?(g,gym)
    s=state(g)
    n=GYMS.keys.index(gym)
    !!(unlocked?(g) && s && n && s[:gyms][n]==1)
  end

  # Query only; neither loading a game nor displaying a menu grants a receipt.
  def self.participated?(g); !!(unlocked?(g) && state(g)&.fetch(:participated)); end
  def self.mochi_prerequisite?(g); !!(unlocked?(g) && state(g)&.fetch(:phase)==:complete); end

  def self.at?(kind,ctx)
    map,actor,id,hero,still=ctx.values_at(:map,:event,:id,:hero,:still_here)
    expected=GYMS[kind] || (ADMIN.key?(kind) ? ACADEMY : (COURTYARD if FIRST.include?(kind)))
    return false unless expected && map && actor && hero && still && still.call==true
    bindings=defined?(BLUE_PALDEA_ACADEMY_ACE_BINDINGS) ? BLUE_PALDEA_ACADEMY_ACE_BINDINGS : {}
    row=bindings[kind]
    return false unless row.is_a?(Array) && row.length==4
    mid,signed_id,xy,label=row
    mid==expected && map.map_id==mid && signed_id==id && id.is_a?(Integer) && id>0 &&
      xy.is_a?(Array) && xy.length==2 && xy.all? { |v| v.is_a?(Integer) && v>=0 } && [hero.x,hero.y]==xy &&
      label.is_a?(String) && label.start_with?("Paldea: Academy Ace ") &&
      PaldeaBlueberryEliteLeague::C::F.owner?(map,actor,id,label)
  end

  def self.write(g,before,body)
    return false unless snapshot(g)==before
    g.instance_variable_set(storage::STORE,before.merge(KEY=>body.freeze).freeze)
    true
  end

  def self.locked_action(kind,ctx)
    return :wrong_owner unless at?(kind,ctx)
    g=ctx[:global]
    return :locked unless unlocked?(g)
    s=state(g)
    return :locked unless s
    return :busy if @busy
    before=snapshot(g)
    now=-> { at?(kind,ctx) && unlocked?(g) && snapshot(g)==before }
    @busy=true
    begin
      yield g,s,before,now
    ensure
      @busy=false
    end
  end

  def self.dialogue(kind,ctx)
    from,to=ADMIN[kind]
    return :wrong_owner unless from
    locked_action(kind,ctx) do |g,s,before,now|
      return :locked unless s[:phase]==from && (kind!=:report || s[:gyms]==FULL)
      return :missing_scene unless defined?(PaldeaAcademyAceOwnedScenes) &&
        PaldeaAcademyAceOwnedScenes.respond_to?(:present)
      return :cancelled unless PaldeaAcademyAceOwnedScenes.present(kind,ctx)==true
      return :stale unless now.call
      write(g,before,s.merge(phase:to)) ? to : :unfinished
    end
  end

  def self.battle(kind,ctx,player)
    locked_action(kind,ctx) do |g,s,before,now|
      at_gym=GYMS.key?(kind)
      if at_gym
        return :locked unless s[:phase]==:inspection
        return :already if gym_credit?(g,kind)
      else
        return :locked unless s[:phase]==:running && FIRST[s[:round]]==kind
      end
      return :need_party unless player && player.party.count(&:able?)>=(kind==:ryme ? 2 : 1)
      result=PaldeaAcademyAceNativeBattle.run(kind,ctx)
      return :stale unless now.call
      if [2,5].include?(result)
        return :lost if at_gym
        return write(g,before,s.merge(phase: :ready,round:0,participated:true)) ? :lost : :unfinished
      end
      return :unfinished unless result==1
      if at_gym
        updated=s.merge(gyms:s[:gyms] | (1<<GYMS.keys.index(kind)))
      else
        round=s[:round]+1
        updated=s.merge(round:round,phase:(round==FIRST.length ? :won : :running),participated:true)
      end
      write(g,before,updated) ? :won : :unfinished
    end
  end
  private_class_method :write,:locked_action,:dialogue,:battle

  def self.use(id,actor,kind)
    return :wrong_owner unless ADMIN.key?(kind) || GYMS.key?(kind) || FIRST.include?(kind)
    ctx=PaldeaBlueberryEliteLeague::C.live(id,actor)
    return dialogue(kind,ctx) if ADMIN.key?(kind)
    battle(kind,ctx,$player)
  end
end

module PaldeaAcademyAceRosters
  # Pin exact game-extraction rows after review, including both ROM edition and original
  # event selector. A guide, filename, roster resemblance or externally injected hash
  # cannot write this constant. Today no primary full roster dump is present.
  SIGNED_RETAIL_ROSTERS={}.freeze
  EDITIONS=[:Scarlet,:Violet].freeze
  FIRST=[:arven,:jacq,:dendra,:geeta].freeze

  def self.profile(kind,edition,variant)
    return nil unless EDITIONS.include?(edition) && [:first,:after_terapagos,:inspection].include?(variant)
    return nil if FIRST.include?(kind)==(variant==:inspection)
    entry=SIGNED_RETAIL_ROSTERS[[kind,edition,variant]]
    return nil unless entry.is_a?(Hash) && entry[:rows].is_a?(Array) && entry[:rows].length.between?(2,6) &&
      entry[:extract_git_sha].is_a?(String) && entry[:extract_git_sha].match?(/\A[0-9a-f]{40}\z/) &&
      entry[:extraction_row].is_a?(String) && !entry[:extraction_row].empty?
    entry
  end

  def self.selector(kind,ctx)
    return nil unless defined?(PaldeaAreaZeroFinale) && PaldeaAreaZeroFinale.respond_to?(:opening_edition)
    g=ctx[:global]
    edition=PaldeaAreaZeroFinale.opening_edition(g)
    return nil unless EDITIONS.include?(edition)
    return [edition,:inspection] unless FIRST.include?(kind)
    return nil unless defined?(PaldeaIndigoUnderdepths) && PaldeaIndigoUnderdepths.respond_to?(:state)
    indigo=PaldeaIndigoUnderdepths.state(g)
    return nil unless indigo.is_a?(Hash)
    # The alternate post-Terapagos data must be signed separately, never silently recycled.
    [edition,indigo[:caught].is_a?(Integer) ? :after_terapagos : :first]
  rescue ArgumentError,KeyError,TypeError
    nil
  end

  def self.witness(mon)
    [mon.species,mon.form,mon.level,mon.gender,mon.ability_id,mon.moves.map(&:id),
      mon.item_id,mon.tera_type,mon.shiny?,mon.nature_id,
      mon.iv.sort_by { |k,_| k.to_s },mon.ev.sort_by { |k,_| k.to_s }]
  end

  # DBK's native ReserveLastPokemon flags the ace the first time it enters command
  # phase. Supplies the actual trainer's Tera Orb; cannot affect unrelated combat.
  def self.prepare_tera!(trainer,expected)
    return false unless expected.is_a?(Hash) && expected[:tera].is_a?(Symbol) &&
      GameData::Type.exists?(expected[:tera]) && GameData::Item.try_get(:TERAORB)&.has_flag?("TeraOrb")
    ti=GameData::TrainerType.try_get(trainer.trainer_type)
    return false unless ti && ti.flags.include?("ReserveLastPokemon") &&
      trainer.items.is_a?(Array) && trainer.items==[:TERAORB] && trainer.party.length>=2
    return false unless trainer.party.all? { |pkmn| pkmn.respond_to?(:terastal_able=) } &&
      trainer.party.last.tera_type==expected[:tera]
    trainer.party.each_with_index { |pkmn,i| pkmn.terastal_able=(i==trainer.party.length-1) }
    trainer.party.last.terastal_able? &&
      trainer.party[0...-1].none?(&:terastal_able?)
  end
end

module PaldeaAcademyAceNativeBattle
  A=PaldeaAcademyAceTournament
  R=PaldeaAcademyAceRosters
  MARK="PaldeaAcademyAceQA".freeze

  def self.audio(cue,win=false)
    return nil unless cue.is_a?(String) && cue.match?(/\A[A-Za-z0-9 _!'().,-]{1,180}\z/) &&
      FileTest.audio_exist?("Audio/BGM/#{cue}")
    pbResolveAudioFile(win ? "../../Audio/BGM/#{cue}" : cue)
  end

  def self.verified_trainer(kind,ctx)
    return nil unless A.at?(kind,ctx) && defined?(BLUE_PALDEA_ACADEMY_ACE_NATIVE)
    selection=R.selector(kind,ctx)
    return nil unless selection
    retail=R.profile(kind,*selection)
    return nil unless retail
    row=BLUE_PALDEA_ACADEMY_ACE_NATIVE[[kind,*selection]]
    return nil unless row.is_a?(Hash) && row.keys.sort==[:battle,:name,:trainer_type,:version,:victory] &&
      row[:trainer_type].to_s.match?(/\APALDEA_ACE_QA_[A-Z_]+\z/) &&
      row[:name].is_a?(String) && !row[:name].empty? && row[:version].is_a?(Integer) && row[:version]>=0
    type=GameData::TrainerType.try_get(row[:trainer_type])
    return nil unless type && type.flags.include?(MARK) && pbResolveBitmap("Graphics/Trainers/#{type.id}") &&
      pbResolveBitmap("Graphics/Characters/trainer_#{type.id}")
    tr=pbLoadTrainer(type.id,row[:name],row[:version])
    return nil unless tr && tr.trainer_type==type.id && tr.name==row[:name] && tr.party.map { |mon| R.witness(mon) }==retail[:rows] &&
      R.prepare_tera!(tr,retail)
    battle,victory=audio(row[:battle]),audio(row[:victory],true)
    battle && victory ? [tr,battle,victory] : nil
  end

  def self.run(kind,ctx)
    return nil unless A.at?(kind,ctx) && A.unlocked?(ctx[:global]) && defined?(BLUE_PALDEA_ACADEMY_ACE_NATIVE) &&
      !BattleCreationHelperMethods.skip_battle? && $game_temp.battle_rules.empty?
    built=verified_trainer(kind,ctx)
    return nil unless built
    trainer,battle,victory=built
    old=[$PokemonGlobal.nextBattleBGM,$PokemonGlobal.nextBattleVictoryBGM]
    begin
      $PokemonGlobal.nextBattleBGM,$PokemonGlobal.nextBattleVictoryBGM=battle,victory
      setBattleRule(kind==:ryme ? "double" : "single")
      %w[canLose cannotRun noPartner noMoney].each { |v| setBattleRule(v) }
      setBattleRule("outcomeVar",0)
      TrainerBattle.start_core(trainer)
    ensure
      $PokemonGlobal.nextBattleBGM,$PokemonGlobal.nextBattleVictoryBGM=old
      $game_temp.clear_battle_rules
    end
  end
end

module PaldeaMochiMayhem
  KEY="paldea.story.mochi_mayhem.v1".freeze
  BERRY=:MYTHICALPECHABERRY
  EMPTY={next:0,caught:nil}.freeze
  # These are owning maps, not a claim that each storefront/interior has been authored.
  OWNERS={gift:[8031],peachys:[8063],letter:[8027],departure:[8002],
    reunion:[8063],remote:[8063],shige_aya:[8063],yukito_hideko:[8073,8074],
    arven_penny:[8063],nemona:[8075],pecharunt:[8075],capture:[8075],farewell:[8063]
  }.transform_values(&:freeze).freeze
  ORDER=OWNERS.keys.freeze
  TRAINERS=[:shige_aya,:yukito_hideko,:arven_penny,:nemona].freeze
  FIGHTS=(TRAINERS+[:pecharunt]).freeze
  LEVEL=88
  MOVES=[:NASTYPLOT,:TOXIC,:MALIGNANTCHAIN,:SHADOWBALL].freeze
  MS=:PECHARUNT
  SOCIAL=[:nemona,:arven,:penny].freeze

  def self.store; PaldeaBlueberryEliteLeague::A; end
  def self.snapshot(g); store.current_state(g); end
  def self.state(g)
    s=(snapshot(g)[KEY].nil? ? EMPTY : snapshot(g)[KEY])
    return nil unless s.is_a?(Hash) && s.keys.sort==EMPTY.keys.sort &&
      s[:next].is_a?(Integer) && s[:next].between?(0,ORDER.length)
    required=s[:next]>ORDER.index(:capture)
    return nil unless required ? s[:caught].is_a?(Integer) && s[:caught].between?(0,0xffffffff) : s[:caught].nil?
    s
  end

  def self.eligible?(g)
    return false unless g && defined?(PaldeaAcademyAceTournament) &&
      PaldeaAcademyAceTournament.respond_to?(:mochi_prerequisite?) &&
      defined?(PaldeaExpansionGate) && defined?(PaldeaKitakamiEnding) && defined?(PaldeaIndigoUnderdepths)
    return false unless PaldeaExpansionGate.base_ending?(g)==true &&
      PaldeaExpansionGate.kitakami_ending?(g)==true && PaldeaExpansionGate.blueberry_ending?(g)==true &&
      PaldeaAcademyAceTournament.mochi_prerequisite?(g)==true
    teal=PaldeaKitakamiEnding.state(g)
    indigo=PaldeaIndigoUnderdepths.state(g)
    teal[:step]==:ended && teal[:personal_id].is_a?(Integer) &&
      indigo[:step]==:ended && indigo[:caught].is_a?(Integer)
  rescue ArgumentError,KeyError,TypeError
    false
  end

  def self.at?(kind,ctx)
    bindings=defined?(BLUE_PALDEA_MOCHI_BINDINGS) ? BLUE_PALDEA_MOCHI_BINDINGS : nil
    row=bindings && bindings[kind]
    return false unless row.is_a?(Array) && row.length==4
    mid,id,xy,label=row
    map,actor,actual,hero,still=ctx.values_at(:map,:event,:id,:hero,:still_here)
    return false unless map && actor && hero && still && OWNERS.fetch(kind,[]).include?(mid) &&
      id.is_a?(Integer) && id>0 && actual==id &&
      xy.is_a?(Array) && xy.length==2 && xy.all? { |p| p.is_a?(Integer) && p>=0 } &&
      label.is_a?(String) && label.start_with?("Paldea: Mochi ") &&
      [hero.x,hero.y]==xy && map.map_id==mid &&
      PaldeaBlueberryEliteLeague::C::F.owner?(map,actor,id,label)
    still.call==true
  end

  def self.commit(g,before,s,personal_id=s[:caught])
    return false unless snapshot(g)==before
    g.instance_variable_set(store::STORE,before.merge(KEY=>{next:s[:next]+1,caught:personal_id}.freeze).freeze)
    true
  end
  private_class_method :commit

  def self.change(kind,ctx)
    return :wrong_owner unless at?(kind,ctx)
    g=ctx.fetch(:global,nil)
    return :locked unless eligible?(g)
    current=state(g)
    return :locked unless current && ORDER[current[:next]]==kind
    return :busy if @busy
    before=snapshot(g)
    fresh=-> { at?(kind,ctx) && snapshot(g)==before && eligible?(g) }
    @busy=true
    begin
      yield g,current,before,fresh
    ensure
      @busy=false
    end
  end
  private_class_method :change

  def self.scene(kind,ctx,present:,key_item:)
    return :wrong_owner if FIGHTS.include?(kind) || kind==:capture
    change(kind,ctx) do |g,s,before,fresh|
      bag=ctx[:bag]
      key_scene=[:gift,:peachys].include?(kind)
      return :missing_item_data if key_scene && (!bag || key_item.call(BERRY)!=true)
      old=bag.quantity(BERRY) if key_scene
      return :item_conflict if kind==:gift && old!=0
      return :missing_berry if kind==:peachys && old!=1
      return :cancelled unless present.call(kind)==true
      return :stale unless fresh.call && (!key_scene || bag.quantity(BERRY)==old)
      if kind==:gift
        return :pocket_full unless bag.add(BERRY,1) && bag.quantity(BERRY)==1
      elsif kind==:peachys
        return :unfinished unless bag.remove(BERRY,1) && bag.quantity(BERRY)==0
      end
      return kind if commit(g,before,s)
      bag.remove(BERRY,1) if kind==:gift && bag.quantity(BERRY)==1
      bag.add(BERRY,1) if kind==:peachys && bag.quantity(BERRY)==0
      :unfinished
    end
  end

  def self.fight(kind,ctx,player:,battle:)
    return :wrong_owner unless FIGHTS.include?(kind)
    change(kind,ctx) do |g,s,before,fresh|
      return :need_party unless player && player.party.any?(&:able?)
      result=battle.call(kind,ctx)
      return :stale unless fresh.call
      return :lost if [2,5].include?(result)
      return :unfinished unless result==1 && commit(g,before,s)
      :won
    end
  end

  def self.exact_mon?(mon)
    mon.species==MS && mon.form==0 && mon.level==LEVEL && mon.gender==2 && !mon.shiny? &&
      mon.ability_id==:POISONPUPPETEER && mon.nature_id==:TIMID && mon.tera_type==:POISON &&
      mon.moves.map(&:id)==MOVES && mon.item_id.nil?
  end

  def self.capture(ctx,owned:,catch_mon:)
    change(:capture,ctx) do |g,s,before,fresh|
      prior=owned.call
      return :unfinished unless prior.is_a?(Array)
      return :already_owned if prior.any? { |mon| mon.species==MS }
      accepted=catch_mon.call(fresh)
      return :cancelled if accepted==:cancelled
      return :unfinished unless accepted.is_a?(Integer) && fresh.call
      found=owned.call
      return :unfinished unless found.is_a?(Array) && found.count { |mon| mon.personalID==accepted &&
        !prior.any? { |old| old.personalID==accepted } && exact_mon?(mon) }==1
      commit(g,before,s,accepted) ? :captured : :unfinished
    end
  end

  def self.coach_available?(global,who)
    eligible?(global) && SOCIAL.include?(who) && state(global)&.fetch(:next)==ORDER.length
  end
end

module PaldeaMochiMayhemNative
  M=PaldeaMochiMayhem
  PARTY=[:shige_aya,:yukito_hideko,:arven_penny,:nemona].freeze

  def self.key_item?(id)
    item=GameData::Item.try_get(id)
    item && item.is_key_item?
  end

  def self.owned
    list=[]
    pbEachPokemon { |mon,_place| list<<mon if mon.species==M::MS }
    list
  end

  def self.build(boost)
    return nil unless GameData::Type.exists?(:POISON) && GameData::Nature.exists?(:TIMID)
    mon=PaldeaIndigoStellarNative.make_mon(M::MS,M::LEVEL,:POISONPUPPETEER,M::MOVES,nil,0,2,boost)
    return nil unless mon && mon.respond_to?(:tera_type=) && mon.respond_to?(:nature=)
    mon.nature=:TIMID
    mon.tera_type=:POISON
    mon.obtain_method=4 if mon.respond_to?(:obtain_method=) # fateful encounter
    mon.calc_stats
    mon.hp=mon.totalhp
    M.exact_mon?(mon) ? mon : nil
  end

  def self.cue(part)
    media=defined?(BLUE_PALDEA_MOCHI_MEDIA) ? BLUE_PALDEA_MOCHI_MEDIA : nil
    expected=media && media[part]
    return nil unless expected.is_a?(String) && expected.match?(/\A[A-Za-z0-9 _!'().,-]{1,180}\z/) &&
      FileTest.audio_exist?("Audio/BGM/#{expected}")
    part==:victory ? pbResolveAudioFile("../../Audio/BGM/#{expected}") : pbResolveAudioFile(expected)
  end

  def self.pecharunt(ctx)
    return nil unless M.at?(:pecharunt,ctx) && !BattleCreationHelperMethods.skip_battle? && $game_temp.battle_rules.empty?
    # Match the captured Windows 50% effect only in the authored enemy encounter.
    return nil unless defined?(PaldeaAndroidMochiMoveScope) &&
      PaldeaAndroidMochiMoveScope.safe_donor? &&
      defined?(PaldeaMochiOwnedBattleMedia) &&
      PaldeaMochiOwnedBattleMedia.respond_to?(:pecharunt_rules_verified?) &&
      PaldeaMochiOwnedBattleMedia.pecharunt_rules_verified? == true
    song,win=cue(:battle),cue(:victory)
    mon=build(2)
    return nil unless song && win && mon
    previous=[$PokemonGlobal.nextBattleBGM,$PokemonGlobal.nextBattleVictoryBGM]
    begin
      $PokemonGlobal.nextBattleBGM,$PokemonGlobal.nextBattleVictoryBGM=song,win
      %w[single canLose cannotRun noPartner noMoney disablePokeBalls neverCapture].each { |rule| setBattleRule(rule) }
      setBattleRule("outcomeVar",0)
      PaldeaAndroidMochiMoveScope.with_native_foe(mon,ctx) { WildBattle.start_core(mon) }
    ensure
      $PokemonGlobal.nextBattleBGM,$PokemonGlobal.nextBattleVictoryBGM=previous
      $game_temp.clear_battle_rules
    end
  end

  def self.battle(kind,ctx)
    return pecharunt(ctx) if kind==:pecharunt
    return nil unless PARTY.include?(kind) && M.at?(kind,ctx) &&
      defined?(PaldeaMochiOwnedTrainerBattles) && !BattleCreationHelperMethods.skip_battle? &&
      $game_temp.battle_rules.empty?
    # A later staging compiler must provide the actual player+Kieran vs two opponents
    # actor/roster/media pair (or owned solo Nemona). Do not fake it with wild foes.
    PaldeaMochiOwnedTrainerBattles.run_owned(kind,ctx)
  end

  def self.capture(ctx)
    M.capture(ctx,owned:method(:owned),catch_mon:-> (fresh) {
      next nil if pbBoxesFull?
      choices=[]
      GameData::Item.each { |it| choices<<it if it.is_poke_ball? && ctx[:bag].quantity(it.id)>0 }
      next nil if choices.empty?
      index=pbMessage("Qual Poké Bola você quer usar para capturar Pecharunt?",choices.map(&:name)+["Agora não"],choices.length+1)
      next :cancelled unless index.is_a?(Integer) && index>=0 && index<choices.length
      next nil unless fresh.call
      mon=build(1)
      next nil unless mon
      PaldeaIndigoStellarNative::P.catch_with_ball(ctx[:bag],choices.fetch(index).id,mon,
        ball_valid:-> (ball) { GameData::Item.try_get(ball)&.is_poke_ball? },
        store:-> (pkmn) { pbAddPokemonSilent(pkmn) },
        recorded:-> (pkmn) { owned.any? { |seen| seen.equal?(pkmn) } })
    })
  end

  def self.event(id,actor,kind)
    ctx=PaldeaBlueberryEliteLeague::C.live(id,actor)
    return :wrong_owner unless M.at?(kind,ctx)
    return M.fight(kind,ctx,player:$player,battle:method(:battle)) if M::FIGHTS.include?(kind)
    return capture(ctx) if kind==:capture
    # Never advance from a free action or an unauthored cutscene.
    return :missing_scene unless defined?(PaldeaMochiOwnedScenes)
    M.scene(kind,ctx,present:-> (key) { PaldeaMochiOwnedScenes.play(key,ctx) },key_item:method(:key_item?))
  end
end

# Add the Indigo itinerary to the existing Zero Lab elevator without erasing its base route.
module PaldeaIndigoDepthsEntry
  D=PaldeaIndigoUnderdepths
  OPEN=[:exploring,:stellar_won,:captured,:ended].freeze

  def self.redirect(ctx,edition:,confirm:)
    return :wrong_owner unless D.at?(:elevator,ctx)
    g,bag=ctx.values_at(:global,:bag)
    return :locked unless D::P.champion?(g,bag) && [:Scarlet,:Violet].include?(edition) && bag.quantity(D::DISK)>0
    row=D.state(g)
    if row[:step]==:disk
      return D.step(:elevator,ctx,edition:edition,present:confirm)==:exploring ? :redirect : :locked
    end
    return :locked unless OPEN.include?(row[:step]) && row[:edition]==edition
    before=D::A.current_state(g)
    return :declined unless confirm.call==true
    return :stale unless D.at?(:elevator,ctx) && D::A.current_state(g)==before
    :redirect
  end

  def self.return_route?(ctx)
    D.at?(:return_to_lab,ctx) && PaldeaIntegrated.approved?(8056)
  end

  def self.elevator?(id,event)
    return false unless defined?(PaldeaAreaZeroFinale) && PaldeaAreaZeroFinale.respond_to?(:opening_edition)
    # The verified entry does not reach the four barriers yet.
    # Never strand a player with a prior disk receipt in an isolated sector.
    return false unless D.expedition_connected?
    ctx=D::P::C.live(id,event)
    edition=PaldeaAreaZeroFinale.opening_edition(ctx[:global])
    redirect(ctx,edition:edition,confirm:-> {pbConfirmMessage("Usar o Disco Índigo para descer às Profundezas?")})==:redirect
  end

  def self.back?(id,event)
    ctx=D::P::C.live(id,event)
    return_route?(ctx)
  end
end

PaldeaIndigoUnderdepths.install_bindings!({elevator: [8056, [21, 24], "Paldea: Zero Lab elevator [QA]"],return_to_lab: [8057, [85, 30], "Paldea: retorno da entrada de Indigo [QA]"]})
# Pinned DBK native adapter for the four mandatory, uncatchable Stellar wild foes.
# Not an adapter for Kieran's enhanced duel or the final multi-phase Terapagos raid.
module PaldeaIndigoCrystalBattles
  D=PaldeaIndigoUnderdepths
  OWNER=:blue_paldea_indigo_crystal_native
  DATA={
    GLIMMORA:[:TOXICDEBRIS,[:ROCKSLIDE,:POWERGEM,:ACIDARMOR,:SLUDGEWAVE].freeze,0].freeze,
    NOIVERN:[:FRISK,[:ROOST,:TAILWIND,:HURRICANE,:BOOMBURST].freeze,0].freeze,
    SANDYSHOCKS:[:PROTOSYNTHESIS,[:DISCHARGE,:EARTHPOWER,:MIRRORCOAT,:GRAVITY].freeze,2].freeze,
    IRONTHORNS:[:QUARKDRIVE,[:WILDCHARGE,:PINMISSILE,:EARTHQUAKE,:STEALTHROCK].freeze,2].freeze,
    GARGANACL:[:PURIFYINGSALT,[:HAMMERARM,:HEAVYSLAM,:EARTHQUAKE,:STONEEDGE].freeze,0].freeze
  }.freeze

  def self.install_handler
    return false unless defined?(MidbattleHandlers) && MidbattleHandlers.respond_to?(:exists?) &&
                        MidbattleHandlers.respond_to?(:add)
    return @handler==true if MidbattleHandlers.exists?(:midbattle_scripts,OWNER)
    MidbattleHandlers.add(:midbattle_scripts,OWNER,proc { |battle,_user,_target,trigger|
      apply_stellar(battle) if trigger=="RoundStartCommand_1_foe"
    })
    @handler=MidbattleHandlers.exists?(:midbattle_scripts,OWNER)
  end

  def self.apply_stellar(battle)
    return false unless @active && !@active[:cast] && battle.wildBattle?
    foe=battle.battlers[1]
    return false unless foe && foe.wild? && foe.pokemon.equal?(@active[:mon])
    battle.disablePokeBalls=true
    old=battle.wildBattleMode
    begin
      # Enable DBK's native Tera check without enabling its default capture-at-20% routine.
      battle.wildBattleMode=:tera
      return false unless battle.pbCanTerastallize?(foe.index)
      battle.pbTerastallize(foe.index)
      @active[:cast]=foe.tera? && foe.tera_type==:STELLAR
    ensure
      battle.wildBattleMode=old
    end
    @active[:cast]
  end

  def self.battle(kind,profile)
    return nil unless D::BLOCKERS.include?(kind) && D::PROFILES.value?(profile)
    return nil if @active || BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty?
    media=defined?(BLUE_PALDEA_BB_CRYSTAL_MEDIA) && BLUE_PALDEA_BB_CRYSTAL_MEDIA[kind]
    return nil unless media && media.keys.sort==[:battle,:victory] &&
      media.values.all? { |v| v.is_a?(String) && !v.empty? && FileTest.audio_exist?("Audio/BGM/#{v}") }
    species,level,tera=profile
    info=DATA[species]
    return nil unless info && tera==:STELLAR && GameData::Type.exists?(tera) && GameData::Species.exists?(species) &&
      Battle.method_defined?(:wildBattleMode) && Battle.method_defined?(:disablePokeBalls=) &&
      Battle.method_defined?(:pbTerastallize) && install_handler
    ability,moves,gender=info
    return nil unless GameData::Ability.exists?(ability) && moves.all? { |m| GameData::Move.exists?(m) }
    mon=Pokemon.new(species,level)
    return nil unless mon.respond_to?(:shiny=) && mon.respond_to?(:tera_type=)
    mon.shiny=false
    mon.gender=gender if gender<2
    mon.ability=ability
    mon.moves.clear
    moves.each { |m| mon.learn_move(m) }
    mon.tera_type=tera
    return nil unless mon.ability_id==ability && mon.moves.map(&:id)==moves && mon.gender==gender &&
      mon.tera_type==tera && !mon.shiny?
    saved=[$PokemonGlobal.nextBattleBGM,$PokemonGlobal.nextBattleVictoryBGM]
    @active={mon:mon,cast:false}
    begin
      $PokemonGlobal.nextBattleBGM=pbResolveAudioFile(media[:battle])
      $PokemonGlobal.nextBattleVictoryBGM=pbResolveAudioFile("../../Audio/BGM/#{media[:victory]}")
      %w[single canLose cannotRun noPartner noMoney disablePokeBalls neverCapture].each { |rule| setBattleRule(rule) }
      setBattleRule("outcomeVar",0)
      setBattleRule("midbattleScript",OWNER)
      outcome=WildBattle.start_core(mon)
      return nil unless @active[:cast]
      outcome
    ensure
      @active=nil
      $PokemonGlobal.nextBattleBGM,$PokemonGlobal.nextBattleVictoryBGM=saved
      $game_temp.clear_battle_rules
    end
  end

  def self.event(id,event,kind)
    D.blocker(kind,D::P::C.live(id,event),player:$player,battle:method(:battle))
  end
end
PaldeaIndigoUnderdepths.install_bindings!({kieran: [8057, [413, 28], "Paldea: camara de Terapagos [QA]"]})
PaldeaIndigoUnderdepths.install_bindings!({stellar: [8057, [413, 28], "Paldea: camara de Terapagos [QA]"]})
PaldeaIndigoUnderdepths.install_bindings!({capture: [8057, [413, 28], "Paldea: camara de Terapagos [QA]"]})
# Authentication of the approved E10 crystal scene is independent of media.
# Without the optional asset manifest the adapter refuses to launch anything.
module PaldeaIndigoChamberEvent
  def self.use(id,event)
    ctx=PaldeaIndigoUnderdepths::P::C.live(id,event)
    state=PaldeaIndigoUnderdepths.state(ctx[:global])[:step]
    if state==:stellar_won
      PaldeaIndigoStellarNative.event(id,event,:capture)
    elsif [:captured,:ended].include?(state)
      :already_captured
    else
      PaldeaIndigoStellarNative.event(id,event,:battle)
    end
  end
end

module PaldeaIndigoUnderdepths
  def self.expedition_connected?
    false
  end
end
