# Levincia's native leader battle, after the full local livestream challenge.
module PaldeaLevinciaIono
  Q=PaldeaLevinciaStream
  A=Q::A
  F=Q::F
  MAP=8005
  STAND=[43,40].freeze
  ACTOR=[43,39].freeze
  NAME="Paldea: Iono at the Levincia battle court [QA]".freeze
  WON="paldea.levincia.iono.won.v1".freeze
  TM="paldea.levincia.iono.volt_switch.v1".freeze
  TRAINER=:PALDEA_QA_IONO
  ITEM=:PALDEA_TM048_VOLT_SWITCH
  WIN=4320
  TEAM=[
    [:WATTREL,23,:WINDPOWER,[:PLUCK,:QUICKATTACK,:SPARK].freeze,0,nil].freeze,
    [:BELLIBOLT,23,:ELECTROMORPHOSIS,[:WATERGUN,:SPARK].freeze,0,nil].freeze,
    [:LUXIO,23,:INTIMIDATE,[:SPARK,:BITE].freeze,1,nil].freeze,
    [:MISMAGIUS,24,:LEVITATE,[:CHARGEBEAM,:HEX,:CONFUSERAY].freeze,1,:ELECTRIC].freeze,
  ].freeze

  def self.badge?(global)
    Q.complete?(global) && A.current_state(global)[WON]==true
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
    return :trial_required unless Q.complete?(global)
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
      return result unless PaldeaLevinciaIono.native_active? && index.odd?
      actor=@battle.battlers[index]
      if actor && actor.species==:MISMAGIUS && actor.tera_type==:ELECTRIC
        if @battle.pbCanTerastallize?(index) && !@battle.pbRegisteredTerastallize?(index)
          @battle.pbRegisterTerastallize(index)
        end
      elsif @battle.pbRegisteredTerastallize?(index)
        @battle.pbUnregisterTerastallize(index)
      end
      result
    end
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
    spec=GameData::Trainer.new({id:[TRAINER,"Iono",0],trainer_type:TRAINER,real_name:"Iono",version:0,
                               items:[:TERAORB],pokemon:party})
    trainer=spec.to_trainer
    return nil unless trainer.party.length==team.length
    team.zip(trainer.party).each do |entry,foe|
      species,level,ability,=entry
      return nil unless foe.species==species && foe.level==level
      foe.ability=ability
      return nil unless foe.ability_id==ability
    end
    Battle::AI.prepend(FinalTeraOnly) unless Battle::AI.ancestors.include?(FinalTeraOnly)
    %w[single canLose cannotRun noPartner noMoney].each { |rule| setBattleRule(rule) }
    setBattleRule("outcomeVar",0)
    begin
      @native_active=true
      TrainerBattle.start_core(trainer)
    ensure
      @native_active=false
      $game_temp.clear_battle_rules
    end
  end

  ITEM_FLAG="PaldeaLevinciaVolt Switch".freeze
  def self.prepare_tm
    # Regional aliases avoid the donor's differently named/numbered TMs.
    candidate=GameData::Item.try_get(ITEM)
    return candidate.is_TM? && candidate.move==:VOLTSWITCH &&
           candidate.has_flag?(ITEM_FLAG) if candidate
    return false unless GameData::Move.exists?(:VOLTSWITCH)
    donor=GameData::Item.try_get(:TM021)
    return false unless donor && donor.is_machine?
    GameData::Item.register({id:ITEM,real_name:"MT048",real_name_plural:"MT048",
      real_description:"Ensina o golpe Volt Switch.",move: :VOLTSWITCH,
      pocket:donor.pocket,field_use:3,price:0,sell_price:0,
      consumable:false,flags:[ITEM_FLAG]})
    obj=GameData::Item.try_get(ITEM)
    obj && obj.is_TM? && obj.move==:VOLTSWITCH && obj.has_flag?(ITEM_FLAG)
  end

  COURT_EXIT="Paldea: Exit Iono's court [QA]".freeze

  def self.event?(id,event,label)
    Q::H.briefed?($PokemonGlobal) && $game_map&.map_id==MAP &&
      F.owner?($game_map,event,id,label) && Q.adjacent?($game_player,event)
  end

  def self.court?(id,event)
    event?(id,event,Q::LABELS.fetch(:desk)) && Q.court_access?($PokemonGlobal) &&
      Q.stage($PokemonGlobal)!=6
  end

  def self.leave_court?(id,event)
    event?(id,event,COURT_EXIT) && [$game_player.x,$game_player.y]==[41,44]
  end

  STREET_DOOR="Paldea: Levincia gym door [QA]".freeze
  LOBBY_EXIT="Paldea: Exit Levincia reception [QA]".freeze

  def self.lobby?(id,event)
    event?(id,event,STREET_DOOR) && [$game_player.x,$game_player.y]==[49,53]
  end

  def self.leave_lobby?(id,event)
    event?(id,event,LOBBY_EXIT) && [$game_player.x,$game_player.y]==[114,20]
  end

  def self.register
    flag="PaldeaLevinciaIonoQA"
    existing=GameData::TrainerType.try_get(TRAINER)
    return existing.flags.include?(flag) if existing
    return false unless pbResolveBitmap("Graphics/Trainers/#{TRAINER}") &&
                        pbResolveBitmap("Graphics/Characters/trainer_PALDEA_QA_IONO")
    GameData::TrainerType.register({id:TRAINER,real_name:"Líder de Ginásio",gender:1,
      base_money:180,skill_level:100,flags:[flag]})
    true
  end

  def self.match(id,event)
    return unless event?(id,event,NAME) && [$game_player.x,$game_player.y,$game_player.direction]==[*STAND,8] && Q.complete?($PokemonGlobal) && register
    already=badge?($PokemonGlobal)
    result=challenge(global:$PokemonGlobal,map:$game_map,event:event,id:id,player:$player,
      hero:$game_player,bag:$bag,battle:method(:native),heal:->(p) { p.heal_party },
      compatible:method(:prepare_tm))
    pbMessage("Iono: A Insígnia Elétrica é sua!") if !already && badge?($PokemonGlobal)
    case result
    when :tm_granted then pbMessage("Iono: Leve também a MT048, Volt Switch!")
    when :tm_pending then pbMessage("Iono: Volte quando tiver espaço na Bolsa para a MT048.")
    when :tm_unavailable then pbMessage("Iono: Sua insígnia está registrada. A MT048 ainda não está disponível.")
    when :lost_retry then pbMessage("Iono: Recupere sua equipe e volte a me desafiar.")
    end
    result
  end
end

# Item database is in-memory; restore the regional record after a cold Continue
# before opening the bag, including saves that left Paldea after claiming it.
if defined?(EventHandlers)
  EventHandlers.add(:on_enter_map,:paldea_restore_iono_tm,proc { |_prior|
    gym=PaldeaLevinciaIono
    world=$PokemonGlobal
    gym.prepare_tm if world && gym::A.current_state(world)[gym::TM]==true
  })
end
