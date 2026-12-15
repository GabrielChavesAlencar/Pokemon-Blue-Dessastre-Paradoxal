# Mesagoza staircase: Shroodle -> Tera Orb -> Yungoos -> academy admission.
module PaldeaOpeningTeamStar
  G=PaldeaOpeningMesagozaGate
  A=G::A
  F=G::F
  MAP=8002
  NPC=["Paldea: Team Star Shroodle [QA]","Paldea: Nemona offers the Tera Orb [QA]",
       "Paldea: Team Star Yungoos [QA]"].map(&:freeze).freeze
  STEP="mesagoza_team_star_phase".freeze
  ORB=:TERAORB
  TYPES={0=>:PALDEA_QA_STAR_F,2=>:PALDEA_QA_STAR_M}.freeze
  TEAM={
    0=>[:SHROODLE,8,:UNBURDEN,[:SCRATCH,:LEER].freeze,1,416].freeze,
    2=>[:YUNGOOS,9,:STAKEOUT,[:TACKLE,:LEER,:BITE].freeze,0,468].freeze
  }.freeze

  def self.finished?(global)
    G.ready?(global) && A.current_state(global)[STEP]==3
  end

  def self.block_player_tera?
    @active_fight==0
  end

  module NoEarlyOrb
    def pbCanTerastallize?(index,*args,**kw,&block)
      return false if index.even? && PaldeaOpeningTeamStar.block_player_tera?
      super
    end
  end

  def self.gift(global,rows,bag,player,available,charge)
    return :unavailable unless available.call(ORB)
    count=bag.quantity(ORB)
    return :bag_full if count==0 && !bag.can_add?(ORB,1)
    pockets=bag.pockets
    prior=Marshal.load(Marshal.dump(pockets))
    newly_received=count==0
    begin
      if newly_received
        unless bag.add_all(ORB,1) && bag.quantity(ORB)==1
          pockets.replace(prior)
          return :bag_full
        end
      end
      charge.call(player) if newly_received
      global.instance_variable_set(A::STORE,rows.merge(STEP=>2).freeze)
    rescue StandardError
      pockets.replace(prior)
      return :gift_failed
    end
    :orb_ready
  end

  def self.perform(global:,map:,event:,id:,phase:,player:,bag:,battle:,available:,charge:,heal:)
    return :wrong_owner unless map && map.map_id==MAP && phase.is_a?(Integer) && (0..2).cover?(phase) &&
                               F.owner?(map,event,id,NPC[phase])
    return :gate_required unless G.ready?(global)
    rows=A.current_state(global)
    current=rows.fetch(STEP,0)
    return :invalid_progress unless current.is_a?(Integer) && (0..3).cover?(current)
    return :already_finished if phase<current
    return :earlier_phase_required unless phase==current
    return :busy if @working
    @working=true
    begin
      return gift(global,rows,bag,player,available,charge) if phase==1
      data=TEAM.fetch(phase)
      return :orb_required if phase==2 && bag.quantity(ORB)==0
      result=battle.call(phase,data)
      return :state_changed unless A.current_state(global)==rows
      if result==2
        heal.call(player)
        return :retry
      end
      return :unfinished unless result==1
      money=player.money
      begin
        player.money=money+data[-1]
        global.instance_variable_set(A::STORE,rows.merge(STEP=>phase+1).freeze)
      rescue StandardError
        player.money=money
        return :payout_failed
      end
      :won
    ensure
      @working=false
    end
  end

  def self.native(phase,data)
    return nil if BattleCreationHelperMethods.skip_battle?
    type=TYPES.fetch(phase)
    return nil unless GameData::TrainerType.exists?(type)
    species,level,ability,moves,gender,_payment=data
    return nil unless GameData::Species.exists?(species) && GameData::Ability.exists?(ability) &&
                      moves.all? { |i| GameData::Move.exists?(i) }
    slot=GameData::Species.get(species).abilities.index(ability)||0
    party=[{species:species,level:level,ability:ability,ability_index:slot,moves:moves.dup,gender:gender,no_tera:true}]
    spec=GameData::Trainer.new({id:[type,"Recruta da Equipe Star",0],trainer_type:type,
              real_name:"Recruta da Equipe Star",version:0,items:[],pokemon:party})
    trainer=spec.to_trainer
    foe=trainer.party.first
    return nil unless trainer.party.length==1 && foe.species==species && foe.level==level
    foe.ability=ability
    return nil unless foe.ability_id==ability
    Battle.prepend(NoEarlyOrb) unless Battle.ancestors.include?(NoEarlyOrb)
    setBattleRule("single")
    setBattleRule("canLose")
    setBattleRule("cannotRun")
    setBattleRule("noPartner")
    setBattleRule("noMoney")
    setBattleRule("outcomeVar",0)
    begin
      @active_fight=phase
      TrainerBattle.start_core(trainer)
    ensure
      @active_fight=nil
    end
  end

  def self.on_interact(phase,id,event)
    result=perform(global:$PokemonGlobal,map:$game_map,event:event,id:id,phase:phase,player:$player,bag:$bag,
      battle:method(:native),heal:->(p) { p.heal_party },
      available:->(key) { item=GameData::Item.try_get(key);item && item.has_flag?("TeraOrb") },
      charge:->(p) { p.tera_charged=true })
    case result
    when :orb_ready
      pbMessage("Nemona: Este é seu Tera Orb. Experimente terastalizar na próxima batalha se quiser!")
    when :bag_full
      pbMessage("Nemona: Abra espaço na Bolsa. Vou guardar o Tera Orb para você.")
    when :retry
      pbMessage("Volte a falar com o recruta quando estiver pronto.")
    when :won
      pbMessage("Penny: Obrigada pela ajuda!") if phase==2
    end
    result
  end
end
