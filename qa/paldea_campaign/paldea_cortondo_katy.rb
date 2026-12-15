# Katy's proof is regional and separate from native global badge indexes.
module PaldeaCortondoKaty
  O=PaldeaCortondoOlive
  A=O::A
  F=O::F
  MAP=8003
  NAME="Paldea: Katy at the Cortondo battle court [QA]".freeze
  WON="paldea.cortondo.katy.won.v1".freeze
  TM="paldea.cortondo.katy.pounce.v1".freeze
  TRAINER=:PALDEA_QA_KATY
  ITEM=:TM021
  WIN=2700
  TEAM=[
    [:NYMBLE,14,:SWARM,[:STRUGGLEBUG,:DOUBLEKICK].freeze,0,nil].freeze,
    [:TAROUNTULA,14,:INSOMNIA,[:BUGBITE,:ASSURANCE].freeze,1,nil].freeze,
    [:TEDDIURSA,15,:PICKUP,[:FURYCUTTER,:FURYSWIPES].freeze,1,:BUG].freeze,
  ].freeze

  def self.badge?(global)
    O.passed?(global) && A.current_state(global)[WON]==true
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
                               O.event_is_adjacent?(hero,event)
    return :trial_required unless O.passed?(global)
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
      return result unless PaldeaCortondoKaty.native_active? && index.odd?
      actor=@battle.battlers[index]
      if actor && actor.species==:TEDDIURSA && actor.tera_type==:BUG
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
    return nil if BattleCreationHelperMethods.skip_battle?
    return nil unless GameData::TrainerType.exists?(TRAINER) && GameData::Item.exists?(:TERAORB) &&
       Battle::AI.method_defined?(:pbRegisterEnemySpecialAction) && Battle.method_defined?(:pbCanTerastallize?)
    party=team.map do |species,level,ability,moves,gender,tera|
      return nil unless GameData::Species.exists?(species) && GameData::Ability.exists?(ability) &&
                        moves.all? { |m| GameData::Move.exists?(m) }
      {species:species,level:level,ability:ability,ability_index:0,moves:moves.dup,gender:gender,
       no_tera:tera.nil?,tera_type:tera}
    end
    spec=GameData::Trainer.new({id:[TRAINER,"Katy",0],trainer_type:TRAINER,real_name:"Katy",version:0,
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
    end
  end

  def self.tm_compatible?
    item=GameData::Item.try_get(ITEM)
    item && item.move==:POUNCE
  end
end
