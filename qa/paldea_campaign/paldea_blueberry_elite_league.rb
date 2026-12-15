# Source-only. No binding is defined by this file; missing owned event, trial or
# authenticated battle presentation closes the gate instead of inventing gameplay.
module PaldeaBlueberryEliteLeague
  C=PaldeaBlueberryCampus
  A=C::A
  R=PaldeaBlueberryEliteRoster
  FOUR=[:crispin,:amarys,:lacey,:drayton].freeze
  TMS={crispin: :TM207,amarys: :TM225,lacey: :TM227,drayton: :TM226}.freeze
  MAPS={crispin:8082,amarys:8084,lacey:8083,drayton:8085,
        register:8081,kieran:8081,master_ball:8081}.freeze
  LOG="paldea.story.indigo_disk.elite_league.v1".freeze
  NEW={won:[].freeze,claimed:[].freeze,registered:false,champion:false,master_ball:false}.freeze

  def self.state(global)
    s=A.current_state(global).fetch(LOG,NEW)
    valid=s.is_a?(Hash) && s.keys.sort==NEW.keys.sort
    if valid
      w,c=s.values_at(:won,:claimed)
      valid=[w,c].all? { |a| a.is_a?(Array) && a.uniq==a && (a-FOUR).empty? } && (c-w).empty? &&
        [:registered,:champion,:master_ball].all? { |k| [false,true].include?(s[k]) } &&
        (!s[:registered] || (FOUR-w).empty?) && (!s[:champion] || s[:registered]) &&
        (!s[:master_ball] || s[:champion])
    end
    raise ArgumentError,"Invalid Blueberry League receipt" unless valid
    s
  end

  def self.member?(global,bag)
    C.open?(global,bag) && C.state(global)[:step]==:member
  end

  def self.trial?(who,global,bag)
    return false unless member?(global,bag)
    if who==:lacey
      return defined?(PaldeaBlueberryLaceyTrial) && PaldeaBlueberryLaceyTrial.cleared?(global,bag)
    end
    defined?(PaldeaBlueberryEliteTrials) && PaldeaBlueberryEliteTrials.cleared?(who,global,bag)
  end

  def self.at?(scene,ctx)
    rows=defined?(BLUE_PALDEA_BB_LEAGUE) ? BLUE_PALDEA_BB_LEAGUE : {}
    spec=rows[scene]
    map,event,id,hero,here=ctx.values_at(:map,:event,:id,:hero,:still_here)
    return false unless spec && map && hero && here && here.call
    mid,xy,label=spec
    mid==MAPS.fetch(scene) && map.map_id==mid && [hero.x,hero.y]==xy && C::F.owner?(map,event,id,label)
  end

  def self.commit(global,before,change)
    return false unless A.current_state(global)==before
    global.instance_variable_set(A::STORE,before.merge(LOG=>change.freeze).freeze)
    true
  end
  private_class_method :commit

  def self.register(ctx,confirm:)
    global,bag=ctx.values_at(:global,:bag)
    return :wrong_owner unless at?(:register,ctx)
    return :locked unless member?(global,bag)
    old=state(global)
    return :already_registered if old[:registered]
    return :locked unless (FOUR-old[:won]).empty?
    before=A.current_state(global)
    return :declined unless confirm.call==true
    return :stale unless at?(:register,ctx) && member?(global,bag) && commit(global,before,old.merge(registered:true))
    :registered
  end

  def self.champion?(global,bag)
    member?(global,bag) && state(global)[:champion]
  end

  def self.challenge(who,ctx,player:,battle:)
    global,bag=ctx.values_at(:global,:bag)
    return :wrong_owner unless R::TEAMS.key?(who) && at?(who,ctx)
    return :locked unless member?(global,bag)
    old=state(global)
    return :already_won if who==:kieran ? old[:champion] : old[:won].include?(who)
    return :locked unless who==:kieran ? old[:registered] : trial?(who,global,bag)
    return :need_two unless player && player.party.count(&:able?)>=2
    return :busy if @engaged
    before=A.current_state(global)
    money=player.money
    @engaged=true
    begin
      outcome=battle.call(who,R::TEAMS.fetch(who))
      return :unfinished unless [1,2].include?(outcome) && at?(who,ctx) && member?(global,bag) &&
        A.current_state(global)==before
      if outcome==2
        player.heal_party if player.party.none?(&:able?)
        return :lost
      end
      row=who==:kieran ? old.merge(champion:true) : old.merge(won:(old[:won]+[who]).freeze)
      begin
        player.money=money+R::CASH.fetch(who)
        return :won if commit(global,before,row)
      rescue StandardError
        player.money=money
        raise
      end
      player.money=money
      :unfinished
    ensure
      @engaged=false
    end
  end

  # Reward claims are separately idempotent; a full pocket never strands victory.
  def self.reward(who,ctx,item_ok:)
    scene=who==:kieran ? :master_ball : who
    return :wrong_owner unless (FOUR.include?(who) || who==:kieran) && at?(scene,ctx)
    global,bag=ctx.values_at(:global,:bag)
    return :locked unless member?(global,bag)
    old=state(global)
    if who==:kieran
      return :locked unless old[:champion]
      return :already_claimed if old[:master_ball]
      item=:MASTERBALL
      row=old.merge(master_ball:true)
    else
      return :locked unless old[:won].include?(who)
      return :already_claimed if old[:claimed].include?(who)
      item=TMS.fetch(who)
      row=old.merge(claimed:(old[:claimed]+[who]).freeze)
    end
    return :missing_asset unless item_ok.call(item, R::MOVES[who])
    before=A.current_state(global)
    quantity=bag.quantity(item)
    return :pocket_full unless bag.add(item,1)
    if bag.quantity(item)==quantity+1 && at?(scene,ctx) && commit(global,before,row)
      return :received
    end
    bag.remove(item,1) if bag.quantity(item)==quantity+1
    :unfinished
  end

  module TeraAI
    def pbRegisterEnemySpecialAction(index)
      result=super
      target=PaldeaBlueberryEliteLeague.tera
      return result unless target && index.odd?
      actor=@battle.battlers[index]
      if actor && [actor.species,actor.tera_type]==target
        if @battle.pbCanTerastallize?(index) && !@battle.pbRegisteredTerastallize?(index)
          @battle.pbRegisterTerastallize(index)
        end
      elsif @battle.pbRegisteredTerastallize?(index)
        @battle.pbUnregisterTerastallize(index)
      end
      result
    end
  end

  def self.tera; @tera; end

  def self.native_battle(who,team)
    return nil unless R::TEAMS[who].equal?(team)
    return nil if BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty? || @tera
    p=defined?(BLUE_PALDEA_BB_BATTLE_MEDIA) && BLUE_PALDEA_BB_BATTLE_MEDIA[who]
    return nil unless p && p.keys.sort==[:battle,:trainer,:victory] && p.values.all? { |v| v.is_a?(String) && !v.empty? }
    return nil unless FileTest.audio_exist?("Audio/BGM/#{p[:battle]}") && FileTest.audio_exist?("Audio/BGM/#{p[:victory]}")
    return nil unless pbResolveBitmap("Graphics/Trainers/#{p[:trainer]}") &&
                      pbResolveBitmap("Graphics/Characters/trainer_#{p[:trainer]}") &&
                      GameData::Item.exists?(:TERAORB) &&
                      Battle::AI.method_defined?(:pbRegisterEnemySpecialAction) &&
                      Battle.method_defined?(:pbCanTerastallize?)
    type=p[:trainer].to_sym
    owner="BluePaldeaIndigoLeague"
    kind=GameData::TrainerType.try_get(type)
    return nil if kind && !kind.flags.include?(owner)
    GameData::TrainerType.register(id:type,real_name:"Liga Blueberry",gender:2,base_money:1,
                                   skill_level:100,flags:[owner]) unless kind
    trainer_party=team.map do |species,level,ability,moves,item,tera,form,gender|
      return nil unless GameData::Species.exists?(species) &&
        GameData::Species.get_species_form(species,form)&.form==form &&
        GameData::Ability.exists?(ability) && GameData::Item.exists?(item) &&
        moves.all? { |id| GameData::Move.exists?(id) } && (!tera || GameData::Type.exists?(tera))
      {species:species,level:level,ability:ability,moves:moves.dup,item:item,form:form,
       gender:gender,tera_type:tera,no_tera:tera.nil?}.reject { |_,v| v.nil? }
    end
    display=who.to_s.capitalize
    trainer=GameData::Trainer.new(id:[type,display,0],trainer_type:type,real_name:display,
                                  version:0,items:[:TERAORB],pokemon:trainer_party).to_trainer
    return nil unless trainer.party.length==team.length
    trainer.party.zip(team).each do |mon,(species,level,ability,moves,item,tera,form,gender)|
      mon.ability=ability
      return nil unless [mon.species,mon.level,mon.ability_id,mon.moves.map(&:id),mon.item_id,mon.form,mon.gender]==
                        [species,level,ability,moves,item,form,gender] && (!tera || mon.tera_type==tera)
    end
    Battle::AI.prepend(TeraAI) unless Battle::AI.ancestors.include?(TeraAI)
    saved=[$PokemonGlobal.nextBattleBGM,$PokemonGlobal.nextBattleVictoryBGM]
    ace=team.last
    begin
      $PokemonGlobal.nextBattleBGM=pbResolveAudioFile(p[:battle])
      $PokemonGlobal.nextBattleVictoryBGM=pbResolveAudioFile("../../Audio/BGM/#{p[:victory]}")
      %w[double canLose cannotRun noPartner noMoney].each { |rule| setBattleRule(rule) }
      setBattleRule("outcomeVar",0)
      @tera=[ace[0],ace[5]].freeze
      TrainerBattle.start_core(trainer)
    ensure
      @tera=nil
      $PokemonGlobal.nextBattleBGM,$PokemonGlobal.nextBattleVictoryBGM=saved
      $game_temp.clear_battle_rules
    end
  end

  def self.event(id,event,scene)
    ctx=C.live(id,event)
    if scene==:register
      return register(ctx,confirm:-> {
        pbConfirmMessage("Recepção: Você venceu os quatro líderes. Registrar o desafio ao campeão?")
      })
    end
    if scene==:master_ball
      who=:kieran
    else
      who=scene
      result=challenge(who,ctx,player:$player,battle:method(:native_battle))
      return result unless FOUR.include?(who) && [:won,:already_won].include?(result)
    end
    reward(who,ctx,item_ok:->(item,move) {
      d=GameData::Item.try_get(item)
      d && (!move || d.move==move)
    })
  end
end
