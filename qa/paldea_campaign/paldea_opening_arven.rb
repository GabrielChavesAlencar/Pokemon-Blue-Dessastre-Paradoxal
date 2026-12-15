# First Arven battle contract. No runtime registration at load or map event yet.
module PaldeaOpeningArven
  L=PaldeaOpeningLedge
  A=L::A
  F=L::F
  V=L::G::V
  # The approved Poco Path exterior owns the scene; not the lighthouse lab.
  MAP=8028
  NAME="Paldea: Arven at lighthouse facade [QA]".freeze
  TYPE=:PALDEA_QA_ARVEN
  SPECIES=:SKWOVET
  ABILITY=:CHEEKPOUCH
  MOVES=[:TACKLE,:TAILWHIP,:BITE].freeze
  LEVEL=5
  PAYOUT=300
  WIN="poco_arven_battle_won".freeze
  BALL="poco_arven_ball_given".freeze
  KEYS={KORAIDON: :PALDEA_KORAIDON_BALL,MIRAIDON: :PALDEA_MIRAIDON_BALL}.freeze

  def self.finished?(global)
    state=A.current_state(global)
    wanted=KEYS[V.companion(global)]
    L.complete?(global) && wanted && state[WIN]==true && state[BALL]==wanted.to_s
  end

  def self.register_native_ball(key)
    species=KEYS.key(key)
    return nil unless species && GameData::Species.exists?(species)
    slot=GameData::Item.get(:BICYCLE).pocket
    if GameData::Item.exists?(key)
      known=GameData::Item.get(key)
      return nil unless known.is_key_item? && known.pocket==slot &&
                        known.has_flag?("PaldeaArvenCompanionBall")
    else
      name=GameData::Species.get(species).name
      GameData::Item.register({
        id:key,real_name:"Poké Bola de #{name}",real_name_plural:"Poké Bolas de #{name}",
        real_description:"A Poké Bola do companheiro de Paldea que Arven confiou a você.",
        pocket:slot,price:0,sell_price:0,consumable:false,flags:["KeyItem","PaldeaArvenCompanionBall"]
      })
    end
    key
  end

  def self.grant(global,bag,key,register)
    return :ball_unavailable unless register.call(key)==key
    return :unexpected_ball if bag.quantity(key)!=0
    return :bag_full unless bag.can_add?(key,1)
    pockets=bag.pockets
    prior=Marshal.load(Marshal.dump(pockets))
    begin
      unless bag.add_all(key,1) && bag.quantity(key)==1
        pockets.replace(prior)
        return :bag_full
      end
      global.instance_variable_set(A::STORE,A.current_state(global).merge(BALL=>key.to_s).freeze)
    rescue StandardError
      pockets.replace(prior)
      return :delivery_failed
    end
    :ball_given
  end

  def self.run(global:,map:,event:,id:,player:,bag:,battle:,register:,recover:)
    return :wrong_owner unless map && map.map_id==MAP && F.owner?(map,event,id,NAME)
    return :ledge_required unless L.complete?(global)
    return :already_finished if finished?(global)
    return :busy if @inside
    key=KEYS[V.companion(global)]
    return :ball_unavailable unless key
    @inside=true
    begin
      rows=A.current_state(global)
      if rows[WIN]!=true
        outcome=battle.call
        return :state_changed unless A.current_state(global)==rows
        if outcome==2
          recover.call(player)
          return :retry
        end
        return :unfinished unless outcome==1
        money=player.money
        begin
          player.money=money+PAYOUT
          if player.money!=money+PAYOUT
            player.money=money
            return :cash_capacity
          end
          global.instance_variable_set(A::STORE,rows.merge(WIN=>true).freeze)
        rescue StandardError
          player.money=money
          return :payout_failed
        end
      end
      grant(global,bag,key,register)
    ensure
      @inside=false
    end
  end

  def self.native_battle
    return nil if BattleCreationHelperMethods.skip_battle?
    return nil unless GameData::TrainerType.exists?(TYPE) && GameData::Species.exists?(SPECIES) &&
                      GameData::Ability.exists?(ABILITY) &&
                      MOVES.all? { |m| GameData::Move.exists?(m) }
    party=[{species:SPECIES,level:LEVEL,ability:ABILITY,ability_index:0,moves:MOVES.dup,gender:0,no_tera:true}]
    spec=GameData::Trainer.new({id:[TYPE,"Arven",0],trainer_type:TYPE,real_name:"Arven",
                                version:0,items:[],pokemon:party})
    trainer=spec.to_trainer
    # Own this trainer instance only; do not borrow the global donor ability.
    opponent=trainer.party.first
    return nil unless trainer.party.length==1 && opponent.species==SPECIES && opponent.level==LEVEL
    opponent.ability=ABILITY
    return nil unless opponent.ability_id==ABILITY
    setBattleRule("single")
    setBattleRule("canLose")
    setBattleRule("cannotRun")
    setBattleRule("noPartner")
    setBattleRule("noMoney")
    setBattleRule("outcomeVar",0)
    TrainerBattle.start_core(trainer)
  end

  def self.on_interact(id,event)
    result=run(global:$PokemonGlobal,map:$game_map,event:event,id:id,player:$player,bag:$bag,
      battle:method(:native_battle),register:method(:register_native_ball),
      recover:->(player) { player.party.each(&:heal) })
    case result
    when :ball_given
      pbMessage("Arven: Se vai cuidar desse Pokémon, fique com a Poké Bola dele.")
    when :retry
      pbMessage("Arven: Recupere seu time e tente de novo quando estiver pronto.")
    when :bag_full
      pbMessage("Arven: Abra espaço na Bolsa. Guardei a Poké Bola do seu companheiro.")
    end
    result
  end
end
