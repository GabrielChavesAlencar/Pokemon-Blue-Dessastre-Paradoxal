# Second Nemona battle, outside Mesagoza. This module is only loaded for Paldea QA.
module PaldeaOpeningMesagozaGate
  L=PaldeaOpeningLosPlatos
  A=L::A
  F=L::F
  TYPE=PaldeaOpeningBeachBattle::TYPE
  MAP=8012
  NAME="Paldea: Nemona challenges at the Mesagoza gate [QA]".freeze
  LABELS={MAP=>"Paldea: open south gate to Mesagoza [QA]",
          8002=>"Paldea: return from Mesagoza to Area One [QA]"}.freeze
  RESULT="mesagoza_nemona_result".freeze
  GIFT="mesagoza_nemona_revives".freeze
  WIN=540
  LEADS={
    "SPRIGATITO"=>[:QUAXLY,:TORRENT,[:POUND,:GROWL,:WATERGUN,:WORKUP].freeze].freeze,
    "FUECOCO"=>[:SPRIGATITO,:OVERGROW,[:SCRATCH,:TAILWHIP,:LEAFAGE,:BITE].freeze].freeze,
    "QUAXLY"=>[:FUECOCO,:BLAZE,[:TACKLE,:LEER,:EMBER,:ROUND].freeze].freeze,
  }.freeze

  def self.eligible?(global)
    L.visited?(global)
  end

  def self.ready?(global)
    eligible?(global) && %w[win loss].include?(A.current_state(global)[RESULT])
  end

  def self.roster(initial)
    lead=LEADS[initial]
    return nil unless lead
    [[lead[0],8,lead[1],lead[2].dup,nil],[:PAWMI,9,:STATIC,[:THUNDERSHOCK],:ELECTRIC]]
  end

  def self.give(global,bag)
    rows=A.current_state(global)
    return :no_prize unless rows[RESULT]=="win"
    return :already_finished if rows[GIFT]==true
    return :pending_revives unless bag.can_add?(:REVIVE,3)
    previous=bag.quantity(:REVIVE)
    pockets=bag.pockets
    copy=Marshal.load(Marshal.dump(pockets))
    begin
      unless bag.add_all(:REVIVE,3) && bag.quantity(:REVIVE)==previous+3
        pockets.replace(copy)
        return :pending_revives
      end
      global.instance_variable_set(A::STORE,rows.merge(GIFT=>true).freeze)
    rescue StandardError
      pockets.replace(copy)
      return :pending_revives
    end
    :revives_granted
  end

  def self.run(global:,map:,event:,id:,player:,bag:,battle:,heal:)
    return :wrong_owner unless map && map.map_id==MAP && F.owner?(map,event,id,NAME)
    return :town_required unless eligible?(global)
    return :busy if @handling
    rows=A.current_state(global)
    choices=roster(A::Fact.fact_species(rows))
    return :starter_required unless choices
    @handling=true
    begin
      unless ready?(global)
        decision=battle.call(choices)
        result={1=>"win",2=>"loss"}[decision]
        return :unfinished unless result && A.current_state(global)==rows
        cash=player.money
        begin
          player.money=cash+WIN if result=="win"
          global.instance_variable_set(A::STORE,rows.merge(RESULT=>result).freeze)
        rescue StandardError
          player.money=cash
          return :payout_failed
        end
        heal.call(player) if result=="loss"
        return :lost_continues if result=="loss"
      end
      give(global,bag)
    ensure
      @handling=false
    end
  end

  def self.active?
    @native_active==true
  end

  module PawmiOnly
    def pbRegisterEnemySpecialAction(index)
      result=super
      return result unless PaldeaOpeningMesagozaGate.active? && index.odd?
      actor=@battle.battlers[index]
      if actor && actor.species==:PAWMI && actor.tera_type==:ELECTRIC
        if @battle.pbCanTerastallize?(index) && !@battle.pbRegisteredTerastallize?(index)
          @battle.pbRegisterTerastallize(index)
        end
      elsif @battle.pbRegisteredTerastallize?(index)
        @battle.pbUnregisterTerastallize(index)
      end
      result
    end
  end

  module BlockPlayerTera
    def pbCanTerastallize?(index,*args,**kw,&block)
      return false if PaldeaOpeningMesagozaGate.active? && index.even?
      super
    end
  end

  def self.native(choices)
    return nil if BattleCreationHelperMethods.skip_battle?
    return nil unless GameData::TrainerType.exists?(TYPE)
    orb=GameData::Item.try_get(:TERAORB)
    return nil unless orb && orb.has_flag?("TeraOrb") &&
       Battle::AI.method_defined?(:pbRegisterEnemySpecialAction) &&
       Battle.method_defined?(:pbCanTerastallize?)
    party=choices.map do |s,lv,ability,moves,tera|
      return nil unless GameData::Species.exists?(s) && GameData::Ability.exists?(ability) &&
                         moves.all? { |m| GameData::Move.exists?(m) }
      {species:s,level:lv,ability:ability,ability_index:0,moves:moves.dup,gender:0,
       no_tera:tera.nil?,tera_type:tera}
    end
    spec=GameData::Trainer.new({id:[TYPE,"Nemona",1],trainer_type:TYPE,real_name:"Nemona",
                              version:1,items:[:TERAORB],pokemon:party})
    trainer=spec.to_trainer
    return nil unless trainer.party.length==choices.length
    choices.zip(trainer.party).each do |entry,opponent|
      species,level,ability,=entry
      return nil unless opponent.species==species && opponent.level==level
      opponent.ability=ability
      return nil unless opponent.ability_id==ability
    end
    Battle::AI.prepend(PawmiOnly) unless Battle::AI.ancestors.include?(PawmiOnly)
    Battle.prepend(BlockPlayerTera) unless Battle.ancestors.include?(BlockPlayerTera)
    setBattleRule("single")
    setBattleRule("canLose")
    setBattleRule("cannotRun")
    setBattleRule("noPartner")
    setBattleRule("noMoney")
    setBattleRule("outcomeVar",0)
    begin
      @native_active=true
      TrainerBattle.start_core(trainer)
    ensure
      @native_active=false
    end
  end

  def self.on_nemona(id,event)
    state=run(global:$PokemonGlobal,map:$game_map,event:event,id:id,player:$player,bag:$bag,
       battle:method(:native),heal:->(player) { player.heal_party })
    case state
    when :revives_granted
      pbMessage("Nemona: Você venceu meu Pawmi terastalizado! Leve estes três Revives. Pode seguir pelo portão.")
    when :lost_continues
      pbMessage("Nemona: Vamos recuperar seu time. Depois pode seguir para Mesagoza.")
    when :pending_revives
      pbMessage("Nemona: Guardei os Revives para quando você tiver espaço. O portão já está liberado.")
    end
    state
  end

  def self.gate_ready?(global,map,event,id)
    map && F.owner?(map,event,id,LABELS[map.map_id]) && ready?(global)
  end

  def self.on_gate?(id,event)
    return true if gate_ready?($PokemonGlobal,$game_map,event,id)
    pbMessage("Nemona quer falar com você antes de abrir o portão.")
    false
  end
end
