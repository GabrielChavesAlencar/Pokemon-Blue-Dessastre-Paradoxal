# Owned native battles for new Paldea gyms. No shared content is edited during a fight.
module PaldeaGymBattleKit
  module AceTeraOnly
    def pbRegisterEnemySpecialAction(index)
      result=super
      ace=PaldeaGymBattleKit.active_ace
      return result unless ace && index.odd?
      actor=@battle.battlers[index]
      if actor && actor.species==ace[0] && actor.tera_type==ace[1]
        if @battle.pbCanTerastallize?(index) && !@battle.pbRegisteredTerastallize?(index)
          @battle.pbRegisterTerastallize(index)
        end
      elsif @battle.pbRegisteredTerastallize?(index)
        @battle.pbUnregisterTerastallize(index)
      end
      result
    end
  end

  module OwnedTypes
    def types
      PaldeaGymBattleKit.battle_types_for(self) || super
    end
  end

  # The typed object is a specific temporary enemy, not species-wide or Pokemon save data.
  def self.battle_types_for(pokemon)
    types=@profile && @profile[pokemon]
    types&.dup
  end

  def self.with_owned_types(owned)
    prior=@profile
    @profile={}.compare_by_identity
    owned.each { |pokemon,types| @profile[pokemon]=types.dup.freeze }
    yield
  ensure
    @profile=prior
  end

  def self.active_ace
    @active_ace
  end

  def self.register(type,flag,title,gender)
    existing=GameData::TrainerType.try_get(type)
    return existing.flags.include?(flag) if existing
    identity=type.to_s
    return false unless pbResolveBitmap("Graphics/Trainers/#{identity}") &&
                        pbResolveBitmap("Graphics/Characters/trainer_#{identity}")
    GameData::TrainerType.register({id:type,real_name:title,gender:gender,
      base_money:1,skill_level:100,flags:[flag]})
    true
  end

  def self.battle(type,name,team,types:{},forms:{},format: :single,style:nil)
    return nil if @in_match || BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty?
    return nil unless GameData::TrainerType.exists?(type) && [:single,:double].include?(format)
    return nil if format==:double && (team.length<2 || $player.party.count(&:able?)<2)
    return nil unless team.count { |row| row[5] }<=1
    tera=team.find { |row| row[5] }
    if tera
      return nil unless GameData::Item.exists?(:TERAORB) &&
        Battle::AI.method_defined?(:pbRegisterEnemySpecialAction) &&
        Battle.method_defined?(:pbCanTerastallize?)
    end
    return nil unless forms.all? { |i,n| i.is_a?(Integer) && i>=0 && i<team.length && n.is_a?(Integer) && n>=0 }
    party=team.each_with_index.map do |(species,level,ability,moves,gender,tera_type),index|
      return nil unless GameData::Species.exists?(species) &&
        (!ability || GameData::Ability.exists?(ability)) &&
        (!moves || moves.all? { |id| GameData::Move.exists?(id) })
      out={species:species,level:level,no_tera:!tera_type,tera_type:tera_type}
      out[:gender]=gender if gender
      out[:form]=forms.fetch(index) if forms.key?(index)
      out[:moves]=moves.dup if moves
      out
    end
    trainer=GameData::Trainer.new({id:[type,name,0],trainer_type:type,real_name:name,version:0,
                     items:tera ? [:TERAORB] : [],pokemon:party}).to_trainer
    return nil unless trainer.party.length==team.length
    team.zip(trainer.party).each do |(species,level,ability,moves,gender,tera_type),foe|
      return nil unless foe.species==species && foe.level==level && (!gender || foe.gender==gender)
      foe.ability=ability if ability
      return nil if ability && foe.ability_id!=ability
      return nil if moves && foe.moves.map(&:id)!=moves
      return nil if tera_type && foe.tera_type!=tera_type
    end
    if tera && !Battle::AI.ancestors.include?(AceTeraOnly)
      Battle::AI.prepend(AceTeraOnly)
    end
    return nil unless types.keys.all? { |i| i.is_a?(Integer) && i>=0 && i<trainer.party.length }
    return nil unless forms.all? { |index,form| trainer.party[index].form==form }
    if !types.empty? && !Pokemon.ancestors.include?(OwnedTypes)
      Pokemon.prepend(OwnedTypes)
    end
    qualified=types.map { |index,profile| [trainer.party[index],profile] }
    begin
      @in_match=true
      @active_ace=tera ? [tera[0],tera[5]].freeze : nil
      setBattleRule(format.to_s)
      %w[canLose cannotRun noPartner noMoney].each { |rule| setBattleRule(rule) }
      setBattleRule("outcomeVar",0)
      with_owned_types(qualified) do
        style ? style.call(trainer) { TrainerBattle.start_core(trainer) } : TrainerBattle.start_core(trainer)
      end
    ensure
      @active_ace=nil
      @in_match=false
      $game_temp.clear_battle_rules
    end
  end

  def self.machine(id,flag,number,move)
    item=GameData::Item.try_get(id)
    return item.is_TM? && item.move==move && item.has_flag?(flag) if item
    donor=GameData::Item.try_get(:TM021)
    return false unless donor && donor.is_machine? && GameData::Move.exists?(move)
    GameData::Item.register({id:id,real_name:number,real_name_plural:number,
      real_description:"Ensina o golpe #{GameData::Move.get(move).name}.",move:move,
      pocket:donor.pocket,field_use:3,price:0,sell_price:0,consumable:false,flags:[flag]})
    item=GameData::Item.try_get(id)
    item && item.is_TM? && item.move==move && item.has_flag?(flag)
  end
end
