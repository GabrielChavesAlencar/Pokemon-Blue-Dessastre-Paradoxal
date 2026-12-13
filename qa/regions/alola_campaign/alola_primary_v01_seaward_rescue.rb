# frozen_string_literal: true
require_relative "alola_primary_v01_meadow_path"

module BlueAlolaV01SeawardRescue
  M=BlueAlolaV01MeadowPath
  X=BlueAlolaV01Route2Beach
  L=BlueAlolaPrimaryV01Lab
  A=BlueAlolaFirstHauPrimary
  MAP=6037
  FIELD=:@blue_alola_v01_seaward_rescue
  HOOK=:blue_alola_v01_seaward_rescue
  TYPE=:ALOLA_V01_ULTRA_RECON_QA
  BILL=12
  MOVES=[:GROWL,:SANDATTACK,:BABYDOLLEYES,:HEADBUTT].freeze
  CAST={"ULTRA_SUN"=>["Dulse","Zossie",0].freeze,"ULTRA_MOON"=>["Soliera","Phyco",1].freeze}.freeze
  ROWS={
    fight:[3,[25,19],[25,20],8,"Esquadrao em Seaward","AlolaV01KukuiKanto"],
    nebby:[5,[26,20],[25,20],6,"Nebby em Seaward","AlolaV01Nebby"]
  }.transform_values(&:freeze).freeze
  PHASES=%w[search won rescued].freeze
  DEPART=[3,4].freeze

  class << self
    attr_reader :outcome
    def active?; !!@fighting; end
    def say(line); pbMessage(line.dup); end
    def name(tag); "Alola V01: "+ROWS.fetch(tag)[4]; end

    def state
      base=M.state
      return nil unless base && base["asked_lillie"] && CAST.key?(base["edition"])
      value=$PokemonGlobal.instance_variable_get(FIELD)
      if value.nil?
        return nil if [3,4,5].any? { |id| $game_self_switches[[MAP,id,"A"]]==true }
        return base.merge("seaward"=>"search").freeze
      end
      return nil unless value.is_a?(Hash) && PHASES.drop(1).include?(value["seaward"]) &&
        value==base.merge("seaward"=>value["seaward"])
      flags=DEPART.map { |id| $game_self_switches[[MAP,id,"A"]]==true }
      return nil unless flags.all? && (value["seaward"]=="rescued")==($game_self_switches[[MAP,5,"A"]]==true)
      value
    end

    def actor?(tag)
      id,tile,stand,face,_,sprite=ROWS.fetch(tag)
      event=X.actor(MAP,[34,27],id,tile,stand,face,name(tag))
      event && !event.through && L.actor?(id,name(tag),*tile,sprite) &&
        L.exact_commands?(event.list,[355,0],[["BlueAlolaV01SeawardRescue.#{tag}"],[]])
    end

    def register_type
      if GameData::TrainerType.exists?(TYPE)
        record=GameData::TrainerType.get(TYPE)
        return record.real_name=="Esquadrão de Reconhecimento Ultra" && record.base_money==BILL
      end
      return false unless pbResolveBitmap("Graphics/Trainers/#{TYPE}")
      GameData::TrainerType.register({id:TYPE,real_name:"Esquadrão de Reconhecimento Ultra",
        gender:2,base_money:BILL,skill_level:100})
      GameData::TrainerType.exists?(TYPE)
    end

    def authentic_foe(mark)
      return nil unless GameData::Species.exists?(:FURFROU) && GameData::Ability.exists?(:FURCOAT) &&
        MOVES.all? { |id| GameData::Move.exists?(id) }
      challenger,_,gender=CAST.fetch(mark["edition"])
      dog=Pokemon.new(:FURFROU,13)
      dog.gender=gender
      dog.ability=:FURCOAT
      dog.moves=MOVES.map { |id| Pokemon::Move.new(id) }
      dog.item=nil
      t=NPCTrainer.new(challenger,TYPE,ROWS.fetch(:fight).first)
      t.party=[dog]
      t.lose_text="É assim que vocês lutam em Alola?"
      t
    end

    def fight; @outcome=battle; end
    def battle
      attached=false
      mark=state
      return :unavailable unless mark && M.ready? && actor?(:fight) && !@fighting &&
        !$player.party.empty? && $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
      return :unavailable unless mark["seaward"]=="search"
      return :missing_catalog unless register_type && (trainer=authentic_foe(mark))
      challenger,partner,_=CAST.fetch(mark["edition"])
      say("#{challenger}: Estamos procurando quem consiga proteger Aquele Que Cega. Vamos ver como vocês lutam.")
      return :unavailable unless state==mark && actor?(:fight)
      observed=nil
      @fighting=true
      attached=true
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      EventHandlers.add(:on_end_battle,HOOK,proc { |decision,can_lose| observed=decision if can_lose })
      result=TrainerBattle.start_core(trainer)
      A.need(observed==result && state==mark && actor?(:fight),"Seaward battle did not return to its authentic encounter")
      return :retry if result==2
      A.need(result==1,"Seaward victory was not delivered by the engine")
      say("#{partner}: A luz da Megalo Tower está sumindo. Cosmog pode abrir fendas entre mundos.")
      A.need(state==mark && actor?(:fight),"Seaward outcome lost its legitimate owner")
      DEPART.each { |id| $game_self_switches[[MAP,id,"A"]]=true }
      $PokemonGlobal.instance_variable_set(FIELD,mark.merge("seaward"=>"won").freeze)
      $game_map.need_refresh=true
      :won
    ensure
      if attached
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @fighting=false
      end
    end

    def nebby
      mark=state
      @outcome=:unavailable
      return unless mark && mark["seaward"]=="won" && M.ready? && actor?(:nebby)
      say("Lillie: Nebby! Ainda bem que você está aqui. Obrigada por buscar por ele.")
      return unless state==mark && actor?(:nebby)
      $player.heal_party
      $game_self_switches[[MAP,5,"A"]]=true
      $PokemonGlobal.instance_variable_set(FIELD,mark.merge("seaward"=>"rescued").freeze)
      $game_map.need_refresh=true
      @outcome=:rescued
    end
  end
end
