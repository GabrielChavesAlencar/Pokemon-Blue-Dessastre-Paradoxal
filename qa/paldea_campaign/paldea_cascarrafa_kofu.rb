# Cascarrafa's native battle and rewards. Only the completed Kofu auction permits access.
module PaldeaCascarrafaKofu
  Q=PaldeaKofuTest
  A=Q::A
  F=Q::F
  MAP=8006
  STAND=[40,39].freeze
  ACTOR=[40,38].freeze
  NAME="Paldea: Kofu at the Cascarrafa battle court [QA]".freeze
  WON="paldea.cascarrafa.kofu.won.v1".freeze
  TM="paldea.cascarrafa.kofu.chilling_water.v1".freeze
  TRAINER=:PALDEA_QA_KOFU
  ITEM=:PALDEA_TM022_CHILLING_WATER
  WIN=5400
  TEAM=[
    [:VELUZA,29,:MOLDBREAKER,[:SLASH,:PLUCK,:AQUACUTTER].freeze,0,nil].freeze,
    [:WUGTRIO,29,:GOOEY,[:MUDSLAP,:WATERPULSE,:HEADBUTT].freeze,0,nil].freeze,
    [:CRABOMINABLE,30,:IRONFIST,[:CRABHAMMER,:ROCKSMASH,:SLAM].freeze,0,:WATER].freeze,
  ].freeze

  def self.badge?(global)
    Q.ready_for_gym?(global) && A.current_state(global)[WON]==true
  end

  def self.reward(global,bag,compatible)
    return :no_badge unless badge?(global)
    rows=A.current_state(global)
    return :already_claimed if rows[TM]
    return :tm_unavailable unless compatible.call
    return :tm_pending unless bag.can_add?(ITEM,1)
    prior=bag.quantity(ITEM)
    pockets=bag.pockets
    snapshot=Marshal.load(Marshal.dump(pockets))
    begin
      unless bag.add_all(ITEM,1) && bag.quantity(ITEM)==prior+1
        pockets.replace(snapshot)
        return :tm_pending
      end
      global.instance_variable_set(A::STORE,rows.merge(TM=>true).freeze)
    rescue StandardError
      pockets.replace(snapshot)
      return :tm_pending
    end
    :tm_granted
  end

  def self.challenge(global:,map:,event:,id:,player:,hero:,bag:,battle:,heal:,compatible:)
    return :wrong_owner unless map && map.map_id==MAP && F.owner?(map,event,id,NAME) &&
                               [hero.x,hero.y,hero.direction]==[*STAND,8] && [event.x,event.y]==ACTOR
    return :trial_required unless Q.ready_for_gym?(global)
    return :busy if @engaged
    @engaged=true
    begin
      unless badge?(global)
        before=A.current_state(global)
        result=battle.call(TEAM)
        return :unfinished unless A.current_state(global)==before
        if result==2
          heal.call(player)
          return :lost_retry
        end
        return :unfinished unless result==1
        cash=player.money
        begin
          player.money=cash+WIN
          global.instance_variable_set(A::STORE,before.merge(WON=>true).freeze)
        rescue StandardError
          player.money=cash
          return :payout_failed
        end
      end
      reward(global,bag,compatible)
    ensure
      @engaged=false
    end
  end

  def self.native_active?
    @native_active==true
  end

  module FinalTeraOnly
    def pbRegisterEnemySpecialAction(index)
      result=super
      return result unless PaldeaCascarrafaKofu.native_active? && index.odd?
      actor=@battle.battlers[index]
      if actor && actor.species==:CRABOMINABLE && actor.tera_type==:WATER
        if @battle.pbCanTerastallize?(index) && !@battle.pbRegisteredTerastallize?(index)
          @battle.pbRegisterTerastallize(index)
        end
      elsif @battle.pbRegisteredTerastallize?(index)
        @battle.pbUnregisterTerastallize(index)
      end
      result
    end
  end

  module RegionalWugtrio
    def types
      return [:WATER] if PaldeaCascarrafaKofu.original_wugtrio?(self)
      super
    end
  end

  def self.original_wugtrio?(foe)
    foe.species==:WUGTRIO && foe.equal?(@water_foe)
  end

  def self.with_water_foe(foe)
    old=@water_foe
    @water_foe=foe
    yield
  ensure
    @water_foe=old
  end

  def self.native(team)
    return nil if BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty?
    return nil unless GameData::TrainerType.exists?(TRAINER) && GameData::Item.exists?(:TERAORB) &&
       Battle::AI.method_defined?(:pbRegisterEnemySpecialAction) && Battle.method_defined?(:pbCanTerastallize?)
    party=team.map do |species,level,ability,moves,gender,tera|
      return nil unless GameData::Species.exists?(species) && GameData::Ability.exists?(ability) &&
                        moves.all? { |m| GameData::Move.exists?(m) }
      {species:species,level:level,ability:ability,ability_index:0,moves:moves.dup,gender:gender,
       no_tera:tera.nil?,tera_type:tera}
    end
    spec=GameData::Trainer.new({id:[TRAINER,"Kofu",0],trainer_type:TRAINER,real_name:"Kofu",version:0,
                               items:[:TERAORB],pokemon:party})
    trainer=spec.to_trainer
    return nil unless trainer.party.length==team.length
    team.zip(trainer.party).each do |entry,foe|
      species,level,ability,=entry
      return nil unless foe.species==species && foe.level==level
      foe.ability=ability
      return nil unless foe.ability_id==ability

    end
    Pokemon.prepend(RegionalWugtrio) unless Pokemon.ancestors.include?(RegionalWugtrio)
    water_foe=trainer.party.find { |p| p.species==:WUGTRIO }
    Battle::AI.prepend(FinalTeraOnly) unless Battle::AI.ancestors.include?(FinalTeraOnly)
    %w[single canLose cannotRun noPartner noMoney].each { |rule| setBattleRule(rule) }
    setBattleRule("outcomeVar",0)
    begin
      @native_active=true
      with_water_foe(water_foe) { TrainerBattle.start_core(trainer) }
    ensure
      @native_active=false
      $game_temp.clear_battle_rules
    end
  end

  ITEM_FLAG="PaldeaCascarrafaChillingWater".freeze
  def self.prepare_tm
    # Regional aliases avoid the donor's differently named/numbered TMs.
    candidate=GameData::Item.try_get(ITEM)
    return candidate.is_TM? && candidate.move==:CHILLINGWATER &&
           candidate.has_flag?(ITEM_FLAG) if candidate
    return false unless GameData::Move.exists?(:CHILLINGWATER)
    donor=GameData::Item.try_get(:TM021)
    return false unless donor && donor.is_machine?
    GameData::Item.register({id:ITEM,real_name:"MT022",real_name_plural:"MT022",
      real_description:"Ensina o golpe Chilling Water.",move: :CHILLINGWATER,
      pocket:donor.pocket,field_use:3,price:0,sell_price:0,
      consumable:false,flags:[ITEM_FLAG]})
    obj=GameData::Item.try_get(ITEM)
    obj && obj.is_TM? && obj.move==:CHILLINGWATER && obj.has_flag?(ITEM_FLAG)
  end

  EXTERIOR_CLERK=Q::MAPS.fetch(:desk).last
  LOBBY_EXIT="Paldea: Exit Cascarrafa reception [QA]".freeze
  COURT_CLERK="Paldea: Reception escort to Kofu's court [QA]".freeze
  COURT_EXIT="Paldea: Exit Kofu's court [QA]".freeze

  def self.event?(id,event,label,x,y,face)
    Q::H.briefed?($PokemonGlobal) && $game_map&.map_id==MAP &&
      F.owner?($game_map,event,id,label) &&
      [$game_player.x,$game_player.y,$game_player.direction]==[x,y,face]
  end

  def self.lobby?(id,event)
    event?(id,event,EXTERIOR_CLERK,33,42,6) && Q.ready_for_gym?($PokemonGlobal)
  end

  def self.leave_lobby?(id,event)
    event?(id,event,LOBBY_EXIT,86,20,2)
  end

  def self.court?(id,event)
    event?(id,event,COURT_CLERK,87,10,8) && Q.ready_for_gym?($PokemonGlobal)
  end

  def self.leave_court?(id,event)
    event?(id,event,COURT_EXIT,37,40,2)
  end

  def self.register
    flag="PaldeaCascarrafaKofuQA"
    existing=GameData::TrainerType.try_get(TRAINER)
    return existing.flags.include?(flag) if existing
    return false unless pbResolveBitmap("Graphics/Trainers/#{TRAINER}") &&
                        pbResolveBitmap("Graphics/Characters/PaldeaQAKofuHost")
    GameData::TrainerType.register({id:TRAINER,real_name:"Líder de Ginásio",gender:0,
      base_money:180,skill_level:100,flags:[flag]})
    true
  end

  def self.match(id,event)
    return unless event?(id,event,NAME,*STAND,8) && Q.ready_for_gym?($PokemonGlobal) && register
    already=badge?($PokemonGlobal)
    result=challenge(global:$PokemonGlobal,map:$game_map,event:event,id:id,player:$player,
      hero:$game_player,bag:$bag,battle:method(:native),heal:->(p) { p.heal_party },
      compatible:method(:prepare_tm))
    pbMessage("Kofu: A Insígnia da Água é sua!") if !already && badge?($PokemonGlobal)
    case result
    when :tm_granted then pbMessage("Kofu: Leve também a MT022, Chilling Water!")
    when :tm_pending then pbMessage("Kofu: Volte quando tiver espaço na Bolsa para a MT022.")
    when :tm_unavailable then pbMessage("Kofu: Sua insígnia está registrada. A MT022 ainda não está disponível.")
    when :lost_retry then pbMessage("Kofu: Recupere sua equipe e volte a me desafiar.")
    end
    result
  end
end

# Item database is in-memory; restore the regional record after a cold Continue
# before opening the bag, including saves that left Paldea after claiming it.
if defined?(EventHandlers)
  EventHandlers.add(:on_enter_map,:paldea_restore_kofu_tm,proc { |_prior|
    gym=PaldeaCascarrafaKofu
    world=$PokemonGlobal
    gym.prepare_tm if world && gym::A.current_state(world)[gym::TM]==true
  })
end
